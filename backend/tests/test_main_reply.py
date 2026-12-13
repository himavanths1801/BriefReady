import json
import logging

from fastapi.testclient import TestClient

import main
from fake_ai import FALLBACK, GROQ, KEYS, MAIN, FakeAI, status
from rate_limit import RateLimiter

REQUEST = "Build a modern website quickly."
REPLY = "5 pages: home, about, services, contact, blog. Need it by 15 Jan."
ANSWERS = {"answers": [
    {"label": "Pages", "category": "pages_features", "quote": "5 pages: home, about, services, contact, blog"},
    {"label": "Date", "category": "deadline", "quote": "by 15 Jan"},
]}


def make_client(fake=None, **kwargs):
    fake = fake or FakeAI({MAIN: ANSWERS})
    app = main.create_app(
        allowed_origins=["http://localhost:5173"], ai_client=fake.client(),
        env=KEYS, **kwargs)
    return TestClient(app), fake


def body(texts=None, points=None, project_type="website"):
    return {
        "project_type": project_type,
        "texts": texts if texts is not None else [REQUEST, REPLY],
        "points": points if points is not None else [],
    }


def post(client, payload=None, **kwargs):
    return client.post("/api/reply", json=body() if payload is None else payload, **kwargs)


def error_of(response):
    data = response.json()
    assert set(data) == {"error", "message"}
    return data["error"]


# ---- a good reply ----

def test_a_good_reply_returns_the_same_shape_as_analyze():
    client, _ = make_client()
    response = post(client)
    assert response.status_code == 200
    data = response.json()
    assert set(data) == {"project_type", "provider_used", "points", "dropped_count",
                         "missing", "score", "brief", "checklist", "questions", "links", "text"}
    states = {b["key"]: b["state"] for b in data["brief"]}
    assert states["pages_features"] == "confirmed" and states["deadline"] == "confirmed"
    assert data["score"]["text"] == "2 of 9"


def test_the_points_from_the_page_are_checked_again():
    client, _ = make_client()
    forged = [{"label": "Fake", "category": "budget", "quote": "Rs 99,999", "source": 0}]
    data = post(client, body(points=forged)).json()
    assert {b["key"]: b["state"] for b in data["brief"]}["budget"] == "missing"
    assert data["dropped_count"] == 1


def test_a_reply_that_is_all_spaces_is_an_empty_reply():
    client, _ = make_client()
    response = post(client, body(texts=[REQUEST, "  \n "]))
    assert response.status_code == 400 and error_of(response) == "reply_empty"
    assert response.json()["message"] == main.MESSAGES["reply_empty"]


# ---- limits ----

def test_five_replies_are_allowed_and_six_are_not():
    client, _ = make_client()
    ok = body(texts=[REQUEST] + ["Reply."] * main.MAX_REPLIES)
    assert post(client, ok).status_code == 200
    too_many = body(texts=[REQUEST] + ["Reply."] * (main.MAX_REPLIES + 1))
    response = post(client, too_many)
    assert response.status_code == 400 and error_of(response) == "too_many_replies"


def test_a_text_over_the_size_limit_is_refused():
    client, _ = make_client()
    long = "a " * (main.MAX_CHARS // 2 + 1)
    response = post(client, body(texts=[REQUEST, long]))
    assert response.status_code == 400 and error_of(response) == "text_too_long"
    # the earlier texts count too
    response = post(client, body(texts=[long, REPLY]))
    assert error_of(response) == "text_too_long"


def test_the_total_size_cap_is_enforced():
    client, _ = make_client()
    chunk = "b" * main.MAX_CHARS
    n = main.MAX_TOTAL_CHARS // main.MAX_CHARS + 1   # each text is allowed, the sum is not
    response = post(client, body(texts=[chunk] * (n + 1)))
    assert response.status_code == 400 and error_of(response) == "total_too_long"


def test_a_huge_body_is_refused_before_it_is_read():
    client, fake = make_client()
    huge = "x" * (main.MAX_REPLY_BODY_BYTES + 10)
    response = client.post("/api/reply", content=huge,
                           headers={"Content-Type": "application/json"})
    assert response.status_code == 400 and error_of(response) == "total_too_long"
    assert fake.requests == []


def test_too_many_carried_points_are_refused():
    client, _ = make_client()
    points = [{"label": "a", "category": "design", "quote": "modern", "source": 0}] * (main.MAX_CARRIED_POINTS + 1)
    response = post(client, body(points=points))
    assert response.status_code == 400 and error_of(response) == "invalid_request"


# ---- bad bodies: friendly message, nothing repeated back ----

def test_bad_bodies_get_invalid_request_and_never_repeat_the_text():
    client, fake = make_client()
    secret = "SECRET-TEXT-123"
    bad = [
        {"texts": [secret, secret], "points": []},                          # no project_type
        {"project_type": 5, "texts": [secret, secret], "points": []},
        {"project_type": "website", "texts": secret, "points": []},          # not a list
        {"project_type": "website", "texts": [secret], "points": []},        # no reply
        {"project_type": "website", "texts": [secret, 5], "points": []},
        {"project_type": "website", "texts": [secret, secret]},              # no points
        {"project_type": "website", "texts": [secret, secret], "points": "x"},
        {"project_type": "website", "texts": ["  ", secret], "points": []},  # empty request
        [secret],
    ]
    for payload in bad:
        response = post(client, payload)
        assert response.status_code == 400, payload
        assert error_of(response) == "invalid_request"
        assert secret not in response.text
    assert fake.requests == []


def test_a_body_that_is_not_json_is_refused():
    client, _ = make_client()
    response = client.post("/api/reply", content="not json",
                           headers={"Content-Type": "application/json"})
    assert response.status_code == 400 and error_of(response) == "invalid_request"


# ---- rate limit: the same limiter as /api/analyze ----

def test_replies_and_analyses_share_one_rate_limit():
    client, _ = make_client()
    for i in range(5):
        assert client.post("/api/analyze", json={"text": ""}).status_code == 400
        assert post(client, body(texts=[REQUEST, ""])).status_code == 400
    # ten requests in all, from both endpoints: the eleventh is refused on either
    response = post(client)
    assert response.status_code == 429 and error_of(response) == "rate_limited"
    assert response.headers["retry-after"] == "60"
    assert client.post("/api/analyze", json={"text": "hi"}).status_code == 429


def test_the_limit_is_per_ip_and_works_again_after_the_window():
    now = [1000.0]
    limiter = RateLimiter(10, 60, 60, clock=lambda: now[0])
    client, _ = make_client(limiter=limiter)
    for _ in range(10):
        post(client, body(texts=[REQUEST, ""]))
    assert post(client).status_code == 429
    assert post(client, headers={"X-Forwarded-For": "2.2.2.2"}).status_code == 200
    now[0] += 61
    assert post(client).status_code == 200


# ---- AI trouble ----

def test_every_provider_failing_gives_the_friendly_busy_message():
    fake = FakeAI({MAIN: status(500), FALLBACK: status(500), GROQ: status(500)})
    client, _ = make_client(fake)
    response = post(client)
    assert response.status_code == 503 and error_of(response) == "ai_busy"
    assert response.json()["message"] == main.MESSAGES["ai_busy"]


def test_an_unexpected_error_is_a_500_and_the_log_has_no_text(caplog, monkeypatch):
    import pipeline

    def boom(*args, **kwargs):
        raise RuntimeError("SECRET-TEXT-IN-ERROR")

    monkeypatch.setattr(pipeline, "reply", boom)
    client, _ = make_client()
    with caplog.at_level(logging.DEBUG):
        response = post(client)
    assert response.status_code == 500 and error_of(response) == "server_error"
    assert "SECRET-TEXT-IN-ERROR" not in response.text
    assert "SECRET-TEXT-IN-ERROR" not in caplog.text
    assert REPLY not in caplog.text


def test_the_reply_text_is_not_logged(caplog):
    client, _ = make_client()
    with caplog.at_level(logging.DEBUG):
        post(client)
    assert REPLY not in caplog.text and REQUEST not in caplog.text


# ---- the page can call it ----

def test_cors_allows_the_page_origin_for_the_reply_endpoint():
    client, _ = make_client()
    response = client.options(
        "/api/reply",
        headers={"Origin": "http://localhost:5173",
                 "Access-Control-Request-Method": "POST",
                 "Access-Control-Request-Headers": "content-type"})
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_analyze_still_works_the_same():
    fake = FakeAI({MAIN: {"project_type": "website", "points": []}})
    client, _ = make_client(fake)
    response = client.post("/api/analyze", json={"text": REQUEST})
    assert response.status_code == 200
    assert response.json()["score"]["text"] == "0 of 9"


def test_a_lone_surrogate_in_a_reply_is_not_a_server_error():
    client, _ = make_client()
    raw = (b'{"project_type": "website", "points": [], "texts": '
           b'["Build a modern website quickly.", "Need it by 15 Jan \\ud83d please"]}')
    response = client.post("/api/reply", content=raw, headers={"content-type": "application/json"})
    assert response.status_code == 200
    assert "error" not in response.json()
