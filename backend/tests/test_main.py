import json
import logging

import pytest
from fastapi.testclient import TestClient

import main
import pipeline
from fake_ai import FALLBACK, GROQ, KEYS, MAIN, FakeAI, gemini_reply, status
from rate_limit import RateLimiter

EMAIL = "test.person@example.com"
PHONE = "98765 43210"
TEXT = (
    f"Hi, I need a modern website for my bakery. My budget is Rs 40,000. "
    f"You can reach me at {EMAIL} or on {PHONE}."
)

FIRST = {
    "project_type": "website",
    "points": [
        {"label": "Look", "category": "design", "quote": "a modern website"},
        {"label": "Money", "category": "budget", "quote": "Rs 40,000"},
        {"label": "Email", "category": "goal", "quote": "[EMAIL_1]"},
        {"label": "Phone", "category": "pages_features", "quote": "[PHONE_1]"},
    ],
}


def make_client(fake=None, **kwargs):
    fake = fake or FakeAI({MAIN: FIRST})
    app = main.create_app(
        allowed_origins=["http://localhost:5173"], ai_client=fake.client(),
        env=KEYS, **kwargs)
    return TestClient(app), fake


def post(client, text=TEXT, **kwargs):
    return client.post("/api/analyze", json={"text": text}, **kwargs)


def two_pass(first, retry):
    """A fake model that gives one answer, then another on the second pass."""
    def handler(request):
        system = json.loads(request.content)["systemInstruction"]["parts"][0]["text"]
        return gemini_reply(retry if "second pass" in system else first)
    return handler


def retry_calls(fake):
    return [r for r in fake.requests
            if "second pass" in json.loads(r.content)["systemInstruction"]["parts"][0]["text"]]


# ---- health ----

def test_health_returns_ok():
    client, _ = make_client()
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


# ---- full request ----

def test_full_request_returns_the_expected_shape():
    client, _ = make_client()
    response = post(client)
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {
        "project_type", "provider_used", "points", "dropped_count", "missing",
        "score", "brief", "checklist", "questions", "links", "text",
    }
    assert body["project_type"] == "website"
    assert body["provider_used"] == f"gemini/{MAIN}"
    assert body["dropped_count"] == 0
    assert set(body["score"]) == {"n", "m", "text", "colour"}
    assert body["score"]["m"] == 9
    assert set(body["text"]) == {"brief", "checklist", "questions"}
    assert all(set(p) == {"label", "category", "quote", "status"} for p in body["points"])
    assert len(body["brief"]) == 9


def test_private_details_never_reach_the_ai_but_are_restored_in_the_output():
    client, fake = make_client()
    body = post(client).json()

    assert fake.requests
    for request in fake.requests:
        sent = request.content.decode()
        assert EMAIL not in sent
        assert "98765" not in sent
        assert "43210" not in sent
        assert "[EMAIL_1]" in sent and "[PHONE_1]" in sent

    quotes = {p["quote"] for p in body["points"]}
    assert EMAIL in quotes and PHONE in quotes
    everything = json.dumps(body)
    assert "[EMAIL_1]" not in everything and "[PHONE_1]" not in everything
    assert EMAIL in body["text"]["brief"] and PHONE in body["text"]["brief"]
    assert EMAIL in body["text"]["checklist"]
    brief_goal = next(e for e in body["brief"] if e["key"] == "goal")
    assert EMAIL in brief_goal["text"] and EMAIL in brief_goal["quotes"]


# ---- the retry ----

BAD_FIRST = {
    "project_type": "website",
    "points": [
        {"label": "Look", "category": "design", "quote": "a modern website"},
        {"label": "Money", "category": "budget", "quote": "forty thousand rupees"},
    ],
}


def test_a_dropped_point_triggers_exactly_one_retry_call():
    retry = {"points": [{"label": "Money", "category": "budget", "quote": "Rs 40,000"}]}
    fake = FakeAI({MAIN: two_pass(BAD_FIRST, retry)})
    client, _ = make_client(fake)
    body = post(client).json()
    assert len(fake.requests) == 2
    assert len(retry_calls(fake)) == 1
    assert body["dropped_count"] == 0
    assert "Rs 40,000" in {p["quote"] for p in body["points"]}


def test_a_point_that_still_fails_stays_dropped_and_there_is_no_second_retry():
    retry = {"points": [{"label": "Money", "category": "budget", "quote": "40 thousand"}]}
    fake = FakeAI({MAIN: two_pass(BAD_FIRST, retry)})
    client, _ = make_client(fake)
    body = post(client).json()
    assert len(fake.requests) == 2
    assert body["dropped_count"] == 1
    budget = next(e for e in body["brief"] if e["key"] == "budget")
    assert budget["text"] == "Budget: To be confirmed"


def test_no_retry_when_nothing_was_dropped():
    client, fake = make_client()
    post(client)
    assert len(fake.requests) == 1


def test_retry_is_skipped_when_the_first_ai_call_was_slow():
    retry = {"points": [{"label": "Money", "category": "budget", "quote": "Rs 40,000"}]}
    fake = FakeAI({MAIN: two_pass(BAD_FIRST, retry)})
    times = iter([0.0, 31.0])  # the first AI call "took" 31 seconds
    client, _ = make_client(fake, clock=lambda: next(times))
    body = post(client).json()
    assert len(fake.requests) == 1
    assert body["dropped_count"] == 1


def test_retry_still_happens_when_the_first_call_was_just_fast_enough():
    retry = {"points": [{"label": "Money", "category": "budget", "quote": "Rs 40,000"}]}
    fake = FakeAI({MAIN: two_pass(BAD_FIRST, retry)})
    times = iter([0.0, 30.0])
    client, _ = make_client(fake, clock=lambda: next(times))
    post(client)
    assert len(fake.requests) == 2


# ---- input errors ----

def error_of(response):
    body = response.json()
    assert set(body) == {"error", "message"}
    return body["error"]


@pytest.mark.parametrize("text", ["", "   \n\t "])
def test_empty_text_is_a_400(text):
    client, fake = make_client()
    response = post(client, text)
    assert response.status_code == 400
    assert error_of(response) == "empty_text"
    assert "paste" in response.json()["message"].lower()
    assert fake.requests == []


def test_text_over_the_limit_is_a_400():
    client, fake = make_client()
    response = post(client, "a" * (main.MAX_CHARS + 1))
    assert response.status_code == 400
    assert error_of(response) == "text_too_long"
    assert "6,000" in response.json()["message"]
    assert fake.requests == []


def test_text_exactly_at_the_limit_is_accepted():
    client, _ = make_client()
    assert post(client, "a" * main.MAX_CHARS).status_code == 200


def test_huge_body_is_refused_before_reading():
    client, fake = make_client()
    response = post(client, "a" * (main.MAX_BODY_BYTES + 10))
    assert response.status_code == 400
    assert error_of(response) == "text_too_long"


@pytest.mark.parametrize("payload", [
    {"nope": "SECRET-INPUT-1"}, {"text": 123, "x": "SECRET-INPUT-2"},
    ["SECRET-INPUT-3"], "SECRET-INPUT-4", None,
])
def test_wrong_shapes_are_a_400_that_does_not_echo_the_input(payload):
    client, _ = make_client()
    response = client.post("/api/analyze", json=payload)
    assert response.status_code == 400
    assert error_of(response) == "invalid_request"
    assert "SECRET-INPUT" not in response.text


def test_body_that_is_not_json_is_a_400():
    client, _ = make_client()
    response = client.post("/api/analyze", content=b"not json SECRET-INPUT",
                           headers={"content-type": "application/json"})
    assert response.status_code == 400
    assert error_of(response) == "invalid_request"
    assert "SECRET-INPUT" not in response.text


# ---- rate limits ----

def test_eleventh_request_in_a_minute_is_a_429():
    client, _ = make_client()
    for _ in range(10):
        assert post(client, "").status_code == 400
    response = post(client, "")
    assert response.status_code == 429
    assert error_of(response) == "rate_limited"
    assert response.json()["message"] == main.MESSAGES["rate_limited"]
    assert response.headers["retry-after"] == "60"


def test_health_is_not_rate_limited():
    client, _ = make_client()
    for _ in range(80):
        assert client.get("/api/health").status_code == 200


def test_other_ips_are_not_affected_and_the_first_forwarded_value_is_used():
    client, _ = make_client()
    headers = {"X-Forwarded-For": "1.1.1.1, 10.0.0.9"}
    for _ in range(10):
        assert post(client, "", headers=headers).status_code == 400
    assert post(client, "", headers=headers).status_code == 429
    # same first value, different proxy after it: still the same caller
    assert post(client, "", headers={"X-Forwarded-For": "1.1.1.1, 10.0.0.77"}).status_code == 429
    # a different caller is fine
    assert post(client, "", headers={"X-Forwarded-For": "2.2.2.2"}).status_code == 400


def test_global_limit_gives_the_same_429():
    client, _ = make_client()
    for i in range(main.GLOBAL_RATE_LIMIT):
        response = post(client, "", headers={"X-Forwarded-For": f"10.1.0.{i}"})
        assert response.status_code == 400
    response = post(client, "", headers={"X-Forwarded-For": "10.2.0.1"})
    assert response.status_code == 429
    assert error_of(response) == "rate_limited"
    assert response.json()["message"] == main.MESSAGES["rate_limited"]


def test_requests_work_again_after_the_window():
    now = [1000.0]
    limiter = RateLimiter(10, 60, 60, clock=lambda: now[0])
    client, _ = make_client(limiter=limiter)
    for _ in range(10):
        post(client, "")
    assert post(client, "").status_code == 429
    now[0] += 61
    assert post(client, "").status_code == 400


# ---- AI trouble ----

def test_all_providers_failing_gives_the_friendly_503():
    fake = FakeAI({MAIN: status(429), FALLBACK: status(500), GROQ: status(503)})
    client, _ = make_client(fake)
    response = post(client)
    assert response.status_code == 503
    assert error_of(response) == "ai_busy"
    assert response.json()["message"] == (
        "The AI service is busy right now. Please try again in a minute.")
    for secret in (*KEYS.values(), EMAIL, "98765", "bakery"):
        assert secret not in response.text


def test_unexpected_error_gives_a_500_without_the_text(monkeypatch):
    def boom(text, **kwargs):
        raise RuntimeError(f"exploded while reading: {text}")
    monkeypatch.setattr(pipeline, "analyze", boom)
    client, _ = make_client()
    response = post(client, "SECRET-TEXT-XYZ")
    assert response.status_code == 500
    assert error_of(response) == "server_error"
    assert "SECRET-TEXT-XYZ" not in response.text
    assert "Traceback" not in response.text


# ---- privacy in logs ----

def test_pasted_text_never_appears_in_logs_or_output(caplog, capsys, monkeypatch):
    marker = "UNIQUE-MARKER-bakery-4471"
    text = f"{TEXT} {marker}"
    caplog.set_level(logging.DEBUG)

    # success
    client, _ = make_client(FakeAI({MAIN: FIRST}))
    post(client, text)
    # 400s
    post(client, "")
    client.post("/api/analyze", json={"text": 5, "other": marker})
    # 503
    busy = FakeAI({MAIN: status(500), FALLBACK: status(500), GROQ: status(500)})
    busy_client, _ = make_client(busy)
    post(busy_client, text)
    # 500, with an error message that holds the text
    def boom(t, **kwargs):
        raise RuntimeError(t)
    monkeypatch.setattr(pipeline, "analyze", boom)
    boom_client, _ = make_client()
    assert post(boom_client, text).status_code == 500

    out = capsys.readouterr()
    assert marker not in caplog.text
    assert marker not in out.out and marker not in out.err
    assert EMAIL not in caplog.text
    # the 500 was logged, but only by the kind of error
    assert "analyze failed: RuntimeError" in caplog.text


# ---- CORS ----

def test_only_the_listed_origin_is_allowed():
    client, _ = make_client()
    ok = client.get("/api/health", headers={"Origin": "http://localhost:5173"})
    assert ok.headers["access-control-allow-origin"] == "http://localhost:5173"
    other = client.get("/api/health", headers={"Origin": "http://evil.example"})
    assert "access-control-allow-origin" not in other.headers


def test_preflight_for_the_listed_origin_only():
    client, _ = make_client()
    ask = {"Access-Control-Request-Method": "POST",
           "Access-Control-Request-Headers": "content-type"}
    ok = client.options("/api/analyze", headers={"Origin": "http://localhost:5173", **ask})
    assert ok.status_code == 200
    assert ok.headers["access-control-allow-origin"] == "http://localhost:5173"
    bad = client.options("/api/analyze", headers={"Origin": "http://evil.example", **ask})
    assert bad.status_code == 400
    assert "access-control-allow-origin" not in bad.headers


def test_allowed_origins_come_from_the_environment(monkeypatch):
    monkeypatch.delenv("ALLOWED_ORIGINS", raising=False)
    assert main.read_allowed_origins() == ["http://localhost:5173"]
    monkeypatch.setenv("ALLOWED_ORIGINS", "https://a.example, https://b.example ,")
    assert main.read_allowed_origins() == ["https://a.example", "https://b.example"]
    monkeypatch.setenv("ALLOWED_ORIGINS", "  ")
    assert main.read_allowed_origins() == ["http://localhost:5173"]

    monkeypatch.setenv("ALLOWED_ORIGINS", "https://a.example,https://b.example")
    app = main.create_app(ai_client=FakeAI().client(), env=KEYS)
    client = TestClient(app)
    for origin in ("https://a.example", "https://b.example"):
        response = client.get("/api/health", headers={"Origin": origin})
        assert response.headers["access-control-allow-origin"] == origin
    other = client.get("/api/health", headers={"Origin": "http://localhost:5173"})
    assert "access-control-allow-origin" not in other.headers


def test_settings_have_the_agreed_values():
    assert main.MAX_CHARS == 6000
    assert main.RATE_LIMIT_PER_IP == 10
    assert main.GLOBAL_RATE_LIMIT == 60
    assert main.RETRY_SKIP_AFTER_SECONDS == 30


# ---- trailing punctuation and the overlap rule, through the whole API ----

LIVE_TEXT = (
    "Hi, I need a modern website for my bakery. It should look good and be done "
    "quickly. Budget is around $500. Call me at 98765 43210 or email sam@example.com."
)
LIVE_ANSWER = {
    "project_type": "website",
    "points": [
        {"label": "Modern website needed", "category": "goal",
         "quote": "I need a modern website for my bakery."},
        {"label": "Look good style", "category": "design", "quote": "It should look good"},
        {"label": "Done quickly deadline", "category": "deadline",
         "quote": "and be done quickly."},
        {"label": "Budget around 500", "category": "budget", "quote": "Budget is around $500."},
    ],
}


def test_live_sample_through_the_api_gives_four_points_and_one_of_nine():
    client, fake = make_client(FakeAI({MAIN: LIVE_ANSWER}))
    body = post(client, LIVE_TEXT).json()

    assert len(fake.requests) == 1  # nothing was dropped, so no retry
    assert [(p["category"], p["status"]) for p in body["points"]] == [
        ("goal", "unclear"), ("design", "unclear"),
        ("deadline", "unclear"), ("budget", "confirmed"),
    ]
    assert [p["quote"] for p in body["points"]] == [
        "I need a modern website for my bakery",
        "It should look good",
        "and be done quickly",
        "Budget is around $500",
    ]
    assert not any(p["label"] == "good" for p in body["points"])
    assert body["dropped_count"] == 0
    assert body["score"]["text"] == "1 of 9"
    assert body["score"]["colour"] == "red"
    assert len(body["questions"]) == 8  # budget is the only confirmed decision


def test_trimmed_quote_with_a_placeholder_is_restored_without_the_full_stop():
    text = "Email me at test.person@example.com. Thanks for your help"
    answer = {"project_type": "website", "points": [
        {"label": "Contact", "category": "goal", "quote": "Email me at [EMAIL_1]."},
    ]}
    client, fake = make_client(FakeAI({MAIN: answer}))
    body = post(client, text).json()
    assert body["points"][0]["quote"] == "Email me at test.person@example.com"
    assert "example.com." not in body["text"]["brief"]
    assert "test.person@example.com" in body["text"]["brief"]
    assert "test.person@example.com" not in fake.requests[0].content.decode()


def test_trailing_slash_on_an_origin_is_removed(monkeypatch):
    # Without and with the slash give the same answer.
    assert main.read_allowed_origins("https://app.vercel.app") == ["https://app.vercel.app"]
    assert main.read_allowed_origins("https://app.vercel.app/") == ["https://app.vercel.app"]
    # Two origins separated by a comma, one with a slash and spaces around.
    assert main.read_allowed_origins(
        "http://localhost:5173, https://app.vercel.app/ "
    ) == ["http://localhost:5173", "https://app.vercel.app"]
    # A lone slash is not an origin, so the default is used.
    assert main.read_allowed_origins("/") == ["http://localhost:5173"]

    # The browser sends no slash, so it must match when the setting had one.
    monkeypatch.setenv("ALLOWED_ORIGINS", "https://app.vercel.app/")
    client = TestClient(main.create_app(ai_client=FakeAI().client(), env=KEYS))
    response = client.get("/api/health", headers={"Origin": "https://app.vercel.app"})
    assert response.headers["access-control-allow-origin"] == "https://app.vercel.app"


# ---- one question per vague idea (Step 8a-fix) ----

BAKERY = (
    "Hi, I run a small bakery in Pune and need a modern website. "
    "It should have a menu page, an about page and a contact form. "
    "Budget is around Rs 40,000. I want it to look clean and be done quickly. "
    "You can reach me at priya@example.com or 98765 43210."
)
BAKERY_AI = {
    "project_type": "website",
    "points": [
        {"label": "Goal", "category": "goal", "quote": "need a modern website"},
        {"label": "Pages", "category": "pages_features",
         "quote": "It should have a menu page, an about page and a contact form"},
        {"label": "Budget", "category": "budget", "quote": "Budget is around Rs 40,000"},
        {"label": "Clean design quickly", "category": "design",
         "quote": "I want it to look clean and be done quickly"},
    ],
}


def bakery_result():
    client, _ = make_client(FakeAI({MAIN: BAKERY_AI}))
    response = post(client, BAKERY)
    assert response.status_code == 200
    return response.json()


def test_two_vague_ideas_in_one_quote_get_separate_questions():
    data = bakery_result()
    lines = [l for l in data["text"]["questions"].splitlines() if l[:1].isdigit()]
    design = [l for l in lines if "two examples" in l]
    deadline = [l for l in lines if "date you need it by" in l]
    assert len(design) == 1 and "“clean”" in design[0] and "quickly" not in design[0]
    assert len(deadline) == 1 and "“quickly”" in deadline[0] and "clean" not in deadline[0]


def test_deadline_is_unclear_not_missing_and_score_is_unchanged():
    data = bakery_result()
    assert "deadline" not in [m["key"] for m in data["missing"]]
    assert len(data["missing"]) == 4
    assert data["score"]["text"] == "2 of 9"
    deadline = [p for p in data["points"] if p["category"] == "deadline"]
    assert [(p["status"], p["quote"]) for p in deadline] == [("unclear", "quickly")]


def test_brief_and_checklist_still_build_for_the_split_points():
    data = bakery_result()
    text = data["text"]
    assert "Deadline: “quickly” (To be confirmed)" in text["brief"]
    assert "Design direction: “I want it to look clean and be done quickly”" in text["brief"]
    assert "Deadline: To be confirmed" in text["checklist"]
    assert "Budget: “Budget is around Rs 40,000”" in text["checklist"]


# ---- exception phrases, end to end (experiment) ----

def test_fast_loading_keeps_deadline_missing_end_to_end():
    ai = {"project_type": "website", "points": [
        {"label": "Speed", "category": "pages_features", "quote": "a fast-loading website"}]}
    client, _ = make_client(FakeAI({MAIN: ai}))
    data = post(client, "I need a fast-loading website for my bakery.").json()
    assert [(p["category"], p["status"]) for p in data["points"]] == [("pages_features", "confirmed")]
    assert "deadline" in [m["key"] for m in data["missing"]]
    assert "Deadline: To be confirmed" in data["text"]["checklist"]
    assert "fast" not in data["text"]["questions"]


def test_done_fast_still_gives_a_deadline_question_end_to_end():
    ai = {"project_type": "website", "points": []}
    client, _ = make_client(FakeAI({MAIN: ai}))
    data = post(client, "I need my website done fast.").json()
    assert [(p["category"], p["status"], p["quote"]) for p in data["points"]] == [
        ("deadline", "unclear", "fast")]
    assert "“fast”" in data["text"]["questions"]


# ---- commitment level, end to end (fake AI) ----

COMMIT_TEXT = ("I need a menu page and an about page. Ideally a blog too. "
               "My budget is flexible. Deadline is 15 January.")
COMMIT_AI = {"project_type": "website", "points": [
    {"label": "Pages", "category": "pages_features", "quote": "a menu page and an about page"},
    {"label": "Blog", "category": "pages_features", "quote": "Ideally a blog too"},
    {"label": "Money", "category": "budget", "quote": "My budget is flexible"},
    {"label": "Date", "category": "deadline", "quote": "Deadline is 15 January"},
]}


def test_commitment_checks_lower_points_and_the_score_end_to_end():
    client, _ = make_client(FakeAI({MAIN: COMMIT_AI}))
    data = post(client, COMMIT_TEXT).json()
    status = {p["label"]: p["status"] for p in data["points"]}
    assert status == {"Pages": "confirmed", "Blog": "unclear", "Money": "unclear", "Date": "confirmed"}
    assert data["score"]["text"] == "2 of 9"             # pages and deadline; budget is not decided
    questions = data["text"]["questions"]
    assert "You said “Ideally a blog too”. Is this required, or a nice-to-have?" in questions
    assert "You said “My budget is flexible”. What amount or range do you have in mind?" in questions
    assert "Budget: “My budget is flexible” (To be confirmed)" in data["text"]["brief"]
    assert "[ ] Budget: To be confirmed" in data["text"]["checklist"]


def test_a_budget_with_an_amount_stays_confirmed_end_to_end():
    ai = {"project_type": "website", "points": [
        {"label": "Money", "category": "budget", "quote": "Budget is around Rs 40,000"}]}
    client, _ = make_client(FakeAI({MAIN: ai}))
    data = post(client, "Budget is around Rs 40,000.").json()
    assert [(p["status"]) for p in data["points"]] == ["confirmed"]
    assert data["score"]["text"] == "1 of 9"


# ---- project types end to end (fake AI) ----

def analyse(ai_answer, text):
    client, _ = make_client(FakeAI({MAIN: ai_answer}))
    response = post(client, text)
    assert response.status_code == 200
    return response.json()


LOGO_TEXT = "I need a modern logo for my bakery. Three colours, by 20 January, budget Rs 5,000."
LOGO_AI = {"project_type": "design", "points": [
    {"label": "Logo", "category": "goal", "quote": "logo for my bakery"},
    {"label": "Colours", "category": "brand_assets", "quote": "Three colours"},
    {"label": "Date", "category": "deadline", "quote": "by 20 January"},
    {"label": "Money", "category": "budget", "quote": "budget Rs 5,000"},
]}


def test_a_logo_request_uses_the_design_list_and_is_scored_out_of_eight():
    data = analyse(LOGO_AI, LOGO_TEXT)
    assert data["project_type"] == "design"
    assert data["score"]["m"] == 8
    assert data["score"]["text"] == "4 of 8"
    assert data["score"]["colour"] == "amber"
    assert [m["key"] for m in data["missing"]] == ["deliverables", "revisions", "done"]
    status = {p["category"]: p["status"] for p in data["points"]}
    assert status == {"goal": "confirmed", "brand_assets": "confirmed", "deadline": "confirmed",
                      "budget": "confirmed", "design": "unclear"}     # "modern" from the vague list


def test_a_logo_request_is_never_asked_about_pages_or_hosting():
    data = analyse(LOGO_AI, LOGO_TEXT)
    questions = data["text"]["questions"]
    assert "What do you mean by “modern”? Could you share two designs you like?" in questions
    assert "Which files do you need, such as PNG, SVG or PDF, and in which sizes?" in questions
    for word in ("pages", "website", "hosting", "domain"):
        assert word not in questions.lower(), word
        assert word not in data["text"]["brief"].lower().replace("brand assets", ""), word
        assert word not in data["text"]["checklist"].lower(), word
    assert "Brand assets provided" in data["text"]["checklist"]


APP_TEXT = "Build me a mobile app for booking salon appointments, iPhone and Android, by March."
APP_AI = {"project_type": "mobile app", "points": [
    {"label": "Booking app", "category": "goal", "quote": "a mobile app for booking salon appointments"},
    {"label": "Platforms", "category": "platforms", "quote": "iPhone and Android"},
    {"label": "Date", "category": "deadline", "quote": "by March"},
]}


def test_a_mobile_app_request_uses_the_app_list_and_is_scored_out_of_nine():
    data = analyse(APP_AI, APP_TEXT)
    assert data["project_type"] == "mobile app"
    assert data["score"]["text"] == "3 of 9"
    assert [m["key"] for m in data["missing"]] == [
        "screens_features", "design", "budget", "store_accounts", "revisions", "done"]
    questions = data["text"]["questions"]
    assert "Do you already have App Store or Google Play accounts, or would you like me to help set them up?" in questions
    for word in ("pages", "website", "hosting", "domain"):
        assert word not in questions.lower(), word


def test_points_from_the_wrong_lists_keys_are_dropped():
    ai = {"project_type": "design", "points": [
        {"label": "Pages", "category": "pages_features", "quote": "logo for my bakery"},
        {"label": "Logo", "category": "goal", "quote": "logo for my bakery"},
    ]}
    data = analyse(ai, LOGO_TEXT)
    assert [p["category"] for p in data["points"] if p["status"] == "confirmed"] == ["goal"]
    assert data["dropped_count"] == 1


@pytest.mark.parametrize("answered,expected", [
    ("banana", "other"), ("", "other"), ("Mobile App", "mobile app"), (" DESIGN ", "design"),
    ("Website", "website"), ("landing page", "other"),
    (" Video ", "video"), ("WRITING", "writing"), ("podcast", "other"),
])
def test_only_the_listed_types_are_accepted(answered, expected):
    data = analyse({"project_type": answered, "points": []}, "Need something done soon.")
    assert data["project_type"] == expected
    assert data["score"]["m"] == {"other": 5, "mobile app": 9, "design": 8, "website": 9,
                                     "video": 9, "writing": 9}[expected]


def test_an_unknown_type_uses_the_general_list_and_its_wording():
    ai = {"project_type": "banana", "points": [
        {"label": "Date", "category": "deadline", "quote": "by March"}]}
    data = analyse(ai, "Need something done by March.")
    assert data["project_type"] == "other"
    assert [m["key"] for m in data["missing"]] == ["scope", "budget", "content", "done"]
    assert "What exactly would you like me to make?" in data["text"]["questions"]


def test_website_results_do_not_change():
    data = analyse(COMMIT_AI, COMMIT_TEXT)
    assert data["project_type"] == "website" and data["score"]["m"] == 9
    assert "Which pages or features do you need?" not in data["text"]["questions"]   # already confirmed
    assert "Do you already have hosting and a domain name" in data["text"]["questions"]


# ---- a broken paste: a lone surrogate (half an emoji) ----

SURROGATE_BODY = b'{"text": "I need a modern website for my bakery \\ud83d please"}'


def test_a_lone_surrogate_in_the_text_is_not_a_server_error():
    client, fake = make_client()
    response = client.post("/api/analyze", content=SURROGATE_BODY,
                           headers={"content-type": "application/json"})
    assert response.status_code == 200
    assert "error" not in response.json()
    sent = fake.requests[0].content.decode("utf-8")      # it could be encoded
    assert "�" in sent or "\\ufffd" in sent


def test_clean_text_only_changes_lone_surrogates():
    assert main.clean_text("a \ud83d b") == "a � b"
    assert main.clean_text("emoji 😀 and हिन्दी") == "emoji 😀 and हिन्दी"
    assert main.clean_text("") == ""


# ---- no AI key on the server ----

NO_KEY_MESSAGE = ("No AI key is set on the server. Add GEMINI_API_KEY or GROQ_API_KEY "
                  "to backend/.env and restart.")


def client_with_env(env):
    fake = FakeAI({MAIN: FIRST})
    app = main.create_app(allowed_origins=["http://localhost:5173"],
                          ai_client=fake.client(), env=env)
    return TestClient(app), fake


@pytest.mark.parametrize("env", [{}, {"GEMINI_API_KEY": "", "GROQ_API_KEY": "  "}])
def test_no_keys_gives_a_specific_error_not_busy(env):
    client, fake = client_with_env(env)
    response = post(client)
    assert response.status_code == 503
    assert response.json() == {"error": "no_ai_key", "message": NO_KEY_MESSAGE}
    assert fake.requests == []          # no AI call was tried


def test_no_keys_reply_gives_the_same_error():
    client, _ = client_with_env({})
    response = client.post("/api/reply", json={
        "project_type": "website", "texts": ["Build a website.", "By 15 Jan."], "points": []})
    assert response.status_code == 503
    assert response.json()["error"] == "no_ai_key"


def test_no_keys_still_gives_the_normal_errors_for_bad_requests():
    client, _ = client_with_env({})
    assert post(client, text="  ").json()["error"] == "empty_text"
    assert post(client, text="x" * 6001).json()["error"] == "text_too_long"


@pytest.mark.parametrize("env", [
    {"GEMINI_API_KEY": "gem-SECRET-key-111"},
    {"GROQ_API_KEY": "groq-SECRET-key-222"},
    KEYS,
])
def test_one_or_two_keys_work_as_before(env):
    client, fake = client_with_env(env)
    response = post(client)
    assert response.status_code != 503 or response.json()["error"] != "no_ai_key"
    assert "no_ai_key" not in response.text
    assert len(fake.requests) >= 1      # the AI was tried


def test_only_groq_key_skips_gemini_and_still_answers():
    fake = FakeAI({GROQ: FIRST})
    app = main.create_app(allowed_origins=["http://localhost:5173"], ai_client=fake.client(),
                          env={"GROQ_API_KEY": "groq-SECRET-key-222"})
    response = post(TestClient(app))
    assert response.status_code == 200
    assert response.json()["provider_used"].startswith("groq")


def test_the_no_key_message_never_holds_a_key_or_a_value():
    client, _ = client_with_env({"GEMINI_API_KEY": "", "GROQ_API_KEY": ""})
    body = post(client, text="secret client text 98765 43210").text
    assert "98765" not in body and "secret client text" not in body
    assert set(client_with_env({})[0].post("/api/analyze", json={"text": "hi"}).json()) == {"error", "message"}


def test_startup_line_says_which_keys_are_set_and_never_shows_a_key():
    assert main.startup_line({}) == (
        "AI keys: GEMINI_API_KEY not set, GROQ_API_KEY not set. "
        "Analysis will fail until one is set in backend/.env.")
    assert main.startup_line({"GEMINI_API_KEY": "gem-SECRET-key-111"}) == (
        "AI keys: GEMINI_API_KEY set, GROQ_API_KEY not set.")
    line = main.startup_line(KEYS)
    assert line == "AI keys: GEMINI_API_KEY set, GROQ_API_KEY set."
    assert "SECRET" not in line


def test_key_status_is_only_true_or_false():
    assert main.providers.key_status({"GEMINI_API_KEY": "x", "GROQ_API_KEY": ""}) == (True, False)
    assert main.providers.has_any_key({}) is False
