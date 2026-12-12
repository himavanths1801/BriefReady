import json

import httpx
import pytest

import providers
from fake_ai import (
    FALLBACK, GROQ, KEYS, MAIN, FakeAI, gemini_reply, groq_reply,
    not_json, status, timeout,
)

SCHEMA = {"type": "object", "properties": {"ok": {"type": "boolean"}},
          "required": ["ok"], "additionalProperties": False}


def validate(data):
    if not isinstance(data, dict) or not isinstance(data.get("ok"), bool):
        raise ValueError("bad shape")
    return data


OK = {"ok": True}


def call(fake, env=None):
    return providers.call_json(
        "SYSTEM TEXT", "USER TEXT", SCHEMA, validate,
        client=fake.client(), env=KEYS if env is None else env,
    )


def test_timeout_setting():
    assert providers.TIMEOUT_SECONDS == 15


def test_valid_main_response_is_returned_with_provider_used():
    fake = FakeAI({MAIN: OK})
    data, used = call(fake)
    assert data == OK
    assert used == f"gemini/{MAIN}"
    assert fake.models_called() == [MAIN]


def test_gemini_request_shape_and_key_only_in_header():
    fake = FakeAI({MAIN: OK})
    call(fake)
    request = fake.requests[0]
    assert request.headers["x-goog-api-key"] == KEYS["GEMINI_API_KEY"]
    assert KEYS["GEMINI_API_KEY"] not in str(request.url)
    body = fake.body()
    assert body["systemInstruction"]["parts"][0]["text"] == "SYSTEM TEXT"
    assert body["contents"][0]["parts"][0]["text"] == "USER TEXT"
    config = body["generationConfig"]
    assert config["responseMimeType"] == "application/json"
    assert config["responseSchema"]["type"] == "OBJECT"
    assert "additionalProperties" not in config["responseSchema"]
    assert config["responseSchema"]["properties"]["ok"]["type"] == "BOOLEAN"


@pytest.mark.parametrize("failure", [
    status(429), timeout, status(503), not_json, status(401), status(400),
], ids=["rate_limit", "timeout", "server_error", "invalid_json", "401", "400"])
def test_failure_on_main_moves_to_second_gemini_model(failure):
    fake = FakeAI({MAIN: failure, FALLBACK: OK})
    data, used = call(fake)
    assert used == f"gemini/{FALLBACK}"
    assert fake.models_called() == [MAIN, FALLBACK]


def test_both_gemini_models_failing_moves_to_groq_with_its_own_request_shape():
    fake = FakeAI({MAIN: status(429), FALLBACK: timeout, GROQ: OK})
    data, used = call(fake)
    assert used == f"groq/{GROQ}"
    request = fake.requests[-1]
    assert request.headers["authorization"] == f"Bearer {KEYS['GROQ_API_KEY']}"
    body = fake.body(-1)
    assert body["model"] == GROQ
    assert body["messages"][0] == {"role": "system", "content": "SYSTEM TEXT"}
    assert body["messages"][1] == {"role": "user", "content": "USER TEXT"}
    assert body["response_format"]["type"] == "json_schema"
    assert body["response_format"]["json_schema"]["schema"] == SCHEMA


def test_bad_shape_counts_as_failure():
    fake = FakeAI({MAIN: {"ok": "yes"}, FALLBACK: {"nothing": 1}, GROQ: OK})
    data, used = call(fake)
    assert used == f"groq/{GROQ}"


def test_answer_with_no_text_counts_as_failure():
    empty = lambda request: httpx.Response(200, json={"candidates": []})
    fake = FakeAI({MAIN: empty, FALLBACK: OK})
    assert call(fake)[1] == f"gemini/{FALLBACK}"


def test_missing_gemini_key_skips_both_gemini_models():
    fake = FakeAI({GROQ: OK})
    env = {"GROQ_API_KEY": KEYS["GROQ_API_KEY"]}
    data, used = call(fake, env)
    assert used == f"groq/{GROQ}"
    assert fake.models_called() == [GROQ]


def test_empty_key_counts_as_missing():
    fake = FakeAI({MAIN: OK})
    env = {"GEMINI_API_KEY": "  ", "GROQ_API_KEY": ""}
    with pytest.raises(providers.AllProvidersFailed):
        call(fake, env)
    assert fake.requests == []


def test_missing_groq_key_is_fine_when_gemini_works():
    fake = FakeAI({MAIN: OK})
    env = {"GEMINI_API_KEY": KEYS["GEMINI_API_KEY"]}
    assert call(fake, env)[1] == f"gemini/{MAIN}"


def test_all_failing_raises_clear_error_without_any_key():
    fake = FakeAI({MAIN: status(429), FALLBACK: timeout, GROQ: status(503)})
    with pytest.raises(providers.AllProvidersFailed) as caught:
        call(fake)
    error = caught.value
    assert "busy" in str(error)
    assert [r for _, r in error.failures] == ["rate_limit", "timeout", "server_error"]
    shown = str(error) + repr(error) + repr(error.failures)
    for key in KEYS.values():
        assert key not in shown
    assert "USER TEXT" not in shown


def test_no_keys_at_all_raises_without_any_request():
    fake = FakeAI()
    with pytest.raises(providers.AllProvidersFailed) as caught:
        call(fake, {})
    assert fake.requests == []
    assert {r for _, r in caught.value.failures} == {"no_key"}


def test_error_does_not_leak_key_when_a_server_echoes_it():
    echo = lambda request: httpx.Response(
        400, text=f"bad key {request.headers.get('x-goog-api-key')}")
    fake = FakeAI({MAIN: echo, FALLBACK: echo, GROQ: echo})
    with pytest.raises(providers.AllProvidersFailed) as caught:
        call(fake)
    shown = str(caught.value) + repr(caught.value.failures)
    for key in KEYS.values():
        assert key not in shown


def test_model_names_come_from_environment_variables():
    fake = FakeAI({"my-main": OK})
    env = dict(KEYS, GEMINI_MODEL_MAIN="my-main")
    assert call(fake, env)[1] == "gemini/my-main"
    fake = FakeAI({"g1": status(500), "g2": status(500), "my-groq": OK})
    env = dict(KEYS, GEMINI_MODEL_MAIN="g1", GEMINI_MODEL_FALLBACK="g2",
               GROQ_MODEL="my-groq")
    assert call(fake, env)[1] == "groq/my-groq"


def test_reply_parts_marked_as_thought_are_ignored():
    reply = lambda request: httpx.Response(200, json={"candidates": [{"content": {"parts": [
        {"text": "thinking out loud", "thought": True},
        {"text": json.dumps(OK)},
    ]}}]})
    fake = FakeAI({MAIN: reply})
    assert call(fake)[0] == OK


# ---- repeatability settings (temperature and seed) ----

def bodies_for_all_three(monkeypatch=None):
    """Make every provider be asked once: the first two fail, so Groq is reached."""
    fake = FakeAI({MAIN: status(500), FALLBACK: status(500), GROQ: OK})
    call(fake)
    assert fake.models_called() == [MAIN, FALLBACK, GROQ]
    return [fake.body(i) for i in range(3)]


def test_every_provider_gets_the_seed_and_temperature_from_the_settings_block():
    main, fallback, groq = bodies_for_all_three()
    for body in (main, fallback):                       # the two Gemini models
        config = body["generationConfig"]
        assert config["seed"] == providers.GEMINI_SEED
        assert ("temperature" in config) == (providers.GEMINI_TEMPERATURE is not None)
        if providers.GEMINI_TEMPERATURE is not None:
            assert config["temperature"] == providers.GEMINI_TEMPERATURE
    assert groq["seed"] == providers.GROQ_SEED
    assert groq["temperature"] == providers.GROQ_TEMPERATURE


def test_gemini_is_not_sent_a_temperature_because_google_advises_the_default():
    # If this ever changes on purpose, change the settings block and this test together.
    assert providers.GEMINI_TEMPERATURE is None
    main, fallback, _ = bodies_for_all_three()
    assert "temperature" not in main["generationConfig"]
    assert "temperature" not in fallback["generationConfig"]


def test_groq_gets_the_lowest_temperature():
    assert providers.GROQ_TEMPERATURE == 0
    assert bodies_for_all_three()[2]["temperature"] == 0


def test_changed_settings_reach_the_request_body(monkeypatch):
    monkeypatch.setattr(providers, "GEMINI_TEMPERATURE", 0.4)
    monkeypatch.setattr(providers, "GEMINI_SEED", 123)
    monkeypatch.setattr(providers, "GROQ_TEMPERATURE", 0.2)
    monkeypatch.setattr(providers, "GROQ_SEED", 456)
    main, fallback, groq = bodies_for_all_three()
    for body in (main, fallback):
        assert body["generationConfig"]["temperature"] == 0.4
        assert body["generationConfig"]["seed"] == 123
    assert groq["temperature"] == 0.2 and groq["seed"] == 456


def test_a_setting_of_none_is_left_out_of_the_body(monkeypatch):
    for name in ("GEMINI_TEMPERATURE", "GEMINI_SEED", "GROQ_TEMPERATURE", "GROQ_SEED"):
        monkeypatch.setattr(providers, name, None)
    main, _, groq = bodies_for_all_three()
    assert "temperature" not in main["generationConfig"] and "seed" not in main["generationConfig"]
    assert "temperature" not in groq and "seed" not in groq


def test_the_seed_is_the_same_on_every_call():
    fake = FakeAI({MAIN: OK})
    call(fake)
    call(fake)
    assert fake.body(0)["generationConfig"]["seed"] == fake.body(1)["generationConfig"]["seed"]
