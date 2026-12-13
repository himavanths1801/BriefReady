import json

import pytest

import pipeline
import providers
from fake_ai import FALLBACK, GROQ, KEYS, MAIN, FakeAI, gemini_reply

REQUEST = "Build a modern website quickly."
REPLY = "5 pages: home, about, services, contact, blog. Need it by 15 Jan. Something clean and nice."

ANSWERS = {"answers": [
    {"label": "Pages", "category": "pages_features", "quote": "5 pages: home, about, services, contact, blog"},
    {"label": "Date", "category": "deadline", "quote": "by 15 Jan"},
    {"label": "Look", "category": "design", "quote": "Something clean and nice"},
]}


def first_points(request=REQUEST, ai_points=()):
    """The points the first analysis sends back, made with a fake AI."""
    fake = FakeAI({MAIN: {"project_type": "website", "points": list(ai_points)}})
    result = pipeline.analyze(request, client=fake.client(), env=KEYS)
    return result


def run(answers, texts, carried, project_type="website", fake=None):
    fake = fake or FakeAI({MAIN: answers})
    result = pipeline.reply(project_type, texts, carried, client=fake.client(), env=KEYS)
    return result, fake


def states(result):
    return {b["key"]: b["state"] for b in result["brief"]}


def ai_bodies(fake):
    return [r.content.decode() for r in fake.requests]


def test_the_example_pages_and_deadline_become_confirmed():
    first = first_points()
    assert first["score"]["n"] == 0
    result, _ = run(ANSWERS, [REQUEST, REPLY], first["points"])
    s = states(result)
    assert s["pages_features"] == "confirmed" and s["deadline"] == "confirmed"
    assert s["design"] == "unclear"  # "clean and nice" is still vague
    assert result["score"]["n"] == 2 and result["score"]["m"] == 9


def test_every_point_says_which_text_it_came_from():
    first = first_points()
    result, _ = run(ANSWERS, [REQUEST, REPLY], first["points"])
    by_quote = {p["quote"]: p["source"] for p in result["points"]}
    assert by_quote["modern"] == 0 and by_quote["quickly"] == 0
    assert by_quote["5 pages: home, about, services, contact, blog"] == 1
    assert by_quote["by 15 Jan"] == 1
    assert by_quote["Something clean and nice"] == 1


def test_an_answered_decision_no_longer_produces_its_earlier_question():
    first = first_points()
    asked_before = {q["key"] for q in first["questions"]}
    assert {"deadline", "pages_features"} <= asked_before  # deadline: "quickly", pages: missing
    result, _ = run(ANSWERS, [REQUEST, REPLY], first["points"])
    asked_after = {q["key"] for q in result["questions"]}
    assert "deadline" not in asked_after and "pages_features" not in asked_after
    assert "design" in asked_after  # still vague, still asked
    assert not any("quickly" in q["text"] for q in result["questions"])


def test_the_ai_is_asked_once_and_only_about_open_decisions():
    text = "Build a modern website quickly for Rs 40,000."
    first = first_points(text, [{"label": "Money", "category": "budget", "quote": "Rs 40,000"}])
    fake = FakeAI({MAIN: {"answers": []}})
    run(None, [text, REPLY], first["points"], fake=fake)
    assert len(fake.requests) == 1
    system = fake.body()["systemInstruction"]["parts"][0]["text"]
    assert "budget (" not in system  # already confirmed
    assert "pages_features (" in system and "deadline (" in system


def test_an_answer_for_a_confirmed_decision_is_ignored_and_the_point_never_changes():
    text = "My budget is Rs 40,000 and I need a modern website."
    first = first_points(text, [{"label": "Money", "category": "budget", "quote": "Rs 40,000"}])
    assert states(first)["budget"] == "confirmed"
    reply_text = "Actually the budget is Rs 50,000. Need it by 15 Jan."
    answers = {"answers": [
        {"label": "Money", "category": "budget", "quote": "Rs 50,000"},
        {"label": "Date", "category": "deadline", "quote": "by 15 Jan"},
    ]}
    result, _ = run(answers, [text, reply_text], first["points"])
    budget = [p for p in result["points"] if p["category"] == "budget"]
    assert [(p["quote"], p["source"], p["status"]) for p in budget] == [("Rs 40,000", 0, "confirmed")]
    assert states(result)["deadline"] == "confirmed"


def test_the_confirmed_points_are_the_same_after_the_reply():
    text = "My budget is Rs 40,000 and I need a modern website."
    first = first_points(text, [{"label": "Money", "category": "budget", "quote": "Rs 40,000"}])
    result, _ = run({"answers": []}, [text, "ok thanks"], first["points"])
    confirmed = lambda r: [(p["category"], p["quote"]) for p in r["points"] if p["status"] == "confirmed"]
    assert confirmed(result) == confirmed(first)


def test_an_answer_with_a_key_not_on_the_list_is_dropped():
    first = first_points()
    answers = {"answers": [{"label": "x", "category": "not_a_key", "quote": "by 15 Jan"}]}
    result, _ = run(answers, [REQUEST, REPLY], first["points"])
    assert result["score"]["n"] == 0
    assert all(p["category"] != "not_a_key" for p in result["points"])


def test_an_answer_whose_quote_is_not_in_the_reply_is_dropped_after_one_retry():
    first = first_points()
    answers = {"answers": [{"label": "Date", "category": "deadline", "quote": "by the 20th"}]}

    def handler(request):
        system = json.loads(request.content)["systemInstruction"]["parts"][0]["text"]
        return gemini_reply({"points": []} if "second pass" in system else answers)

    result, fake = run(None, [REQUEST, REPLY], first["points"], fake=FakeAI({MAIN: handler}))
    assert states(result)["deadline"] == "unclear"
    assert len(fake.requests) == 2  # the reply call, then one retry
    assert result["dropped_count"] == 1


def test_a_retry_can_recover_an_answer():
    first = first_points()
    wrong = {"answers": [{"label": "Date", "category": "deadline", "quote": "by the 15th of Jan"}]}
    fixed = {"points": [{"label": "Date", "category": "deadline", "quote": "by 15 Jan"}]}

    def handler(request):
        system = json.loads(request.content)["systemInstruction"]["parts"][0]["text"]
        return gemini_reply(fixed if "second pass" in system else wrong)

    result, fake = run(None, [REQUEST, REPLY], first["points"], fake=FakeAI({MAIN: handler}))
    assert states(result)["deadline"] == "confirmed"
    assert len(fake.requests) == 2 and result["dropped_count"] == 0


def test_an_answer_that_quotes_the_earlier_text_is_dropped():
    first = first_points()
    answers = {"answers": [{"label": "Look", "category": "goal", "quote": "Build a modern website"}]}
    result, _ = run(answers, [REQUEST, REPLY], first["points"])
    assert states(result)["goal"] == "missing"


def test_a_reply_that_answers_nothing_changes_nothing():
    first = first_points()
    result, _ = run({"answers": []}, [REQUEST, "Thanks, talk soon."], first["points"])
    assert result["points"] == first["points"] or [
        (p["category"], p["quote"], p["status"]) for p in result["points"]] == [
        (p["category"], p["quote"], p["status"]) for p in first["points"]]
    assert result["score"]["n"] == first["score"]["n"]
    assert [q["key"] for q in result["questions"]] == [q["key"] for q in first["questions"]]


def test_an_email_in_the_reply_never_reaches_the_ai_and_is_restored_in_the_result():
    email = "test.person@example.com"
    reply_text = f"You can reach me at {email}. Need it by 15 Jan."
    first = first_points()
    answers = {"answers": [
        {"label": "Contact", "category": "goal", "quote": "reach me at [EMAIL_1]"},
        {"label": "Date", "category": "deadline", "quote": "by 15 Jan"},
    ]}
    result, fake = run(answers, [REQUEST, reply_text], first["points"])
    assert all(email not in body for body in ai_bodies(fake))
    assert any("[EMAIL_1]" in body for body in ai_bodies(fake))
    quotes = [p["quote"] for p in result["points"]]
    assert f"reach me at {email}" in quotes
    assert "[EMAIL_1]" not in json.dumps(result)


def test_two_replies_with_the_same_placeholder_are_restored_separately():
    first = first_points()
    r1 = "My number is 98765 43210. Need it by 15 Jan."
    a1 = {"answers": [{"label": "Phone", "category": "goal", "quote": "number is [PHONE_1]"}]}
    one, _ = run(a1, [REQUEST, r1], first["points"])
    r2 = "Or call 91234 56780. Five pages please."
    a2 = {"answers": [{"label": "Phone", "category": "content", "quote": "call [PHONE_1]"}]}
    two, _ = run(a2, [REQUEST, r1, r2], one["points"])
    quotes = {p["quote"]: p["source"] for p in two["points"]}
    assert quotes["number is 98765 43210"] == 1
    assert quotes["call 91234 56780"] == 2
    assert "[PHONE_1]" not in json.dumps(two)


def test_the_earlier_texts_never_reach_the_ai():
    marker = "UNIQUE-EARLIER-MARKER-789"
    request = f"{marker} Build a modern website quickly."
    first = first_points(request)
    result, fake = run({"answers": []}, [request, REPLY], first["points"])
    assert all(marker not in body for body in ai_bodies(fake))


def test_a_second_reply_keeps_the_first_replys_answers():
    first = first_points()
    one, _ = run(ANSWERS, [REQUEST, REPLY], first["points"])
    reply2 = "Hosting is on our side. Two rounds of changes."
    answers2 = {"answers": [
        {"label": "Hosting", "category": "hosting_domain", "quote": "Hosting is on our side"},
        {"label": "Rounds", "category": "revisions", "quote": "Two rounds of changes"},
    ]}
    two, fake = run(answers2, [REQUEST, REPLY, reply2], one["points"])
    s = states(two)
    assert s["pages_features"] == "confirmed" and s["deadline"] == "confirmed"
    assert s["hosting_domain"] == "confirmed" and s["revisions"] == "confirmed"
    assert two["score"]["n"] == 4
    system = fake.body()["systemInstruction"]["parts"][0]["text"]
    assert "pages_features (" not in system and "deadline (" not in system  # no longer open
    sources = {p["quote"]: p["source"] for p in two["points"]}
    assert sources["by 15 Jan"] == 1 and sources["Hosting is on our side"] == 2


def test_the_score_never_goes_down_after_a_reply():
    first = first_points()
    result, _ = run({"answers": []}, [REQUEST, "ok"], first["points"])
    assert result["score"]["n"] >= first["score"]["n"]


def test_a_forged_earlier_point_is_dropped_and_counted():
    first = first_points()
    forged = first["points"] + [
        {"label": "Fake", "category": "budget", "quote": "Rs 99,999", "status": "confirmed", "source": 0}]
    result, _ = run({"answers": []}, [REQUEST, "ok"], forged)
    assert states(result)["budget"] == "missing"
    assert result["dropped_count"] == 1


def test_when_nothing_is_open_the_ai_is_not_called():
    text = "Build a website for Rs 40,000 in 3 weeks, with two revisions."
    # settle all nine decisions by hand with quotes that really are in the text
    # (a Deadline quote needs a sign of a time, a Revisions quote a count)
    keys = ["goal", "pages_features", "content", "design", "deadline", "budget",
            "hosting_domain", "revisions", "done"]
    ai = [{"label": k, "category": k,
           "quote": {"budget": "Rs 40,000", "deadline": "in 3 weeks", "revisions": "two revisions"}.get(k, "Build a website")}
          for k in keys]
    full = first_points(text, ai)
    assert full["score"]["n"] == 9
    result, fake = run(None, [text, "thanks"], full["points"], fake=FakeAI({}))
    assert fake.requests == [] and result["provider_used"] is None
    assert result["score"]["n"] == 9


def test_soft_wording_before_the_quote_keeps_the_decision_open():
    first = first_points()
    reply_text = "Ideally by 15 Jan."
    answers = {"answers": [{"label": "Date", "category": "deadline", "quote": "by 15 Jan"}]}
    result, _ = run(answers, [REQUEST, reply_text], first["points"])
    deadline = [p for p in result["points"] if p["quote"] == "by 15 Jan"][0]
    assert deadline["status"] == "unclear" and deadline["lowered"] == "soft_wording"
    assert states(result)["deadline"] == "unclear"
    assert any("nice-to-have" in q["text"] for q in result["questions"])


def test_a_vague_word_already_covered_is_not_added_again():
    first = first_points()
    result, _ = run({"answers": []}, [REQUEST, "Something modern please."], first["points"])
    design = [p for p in result["points"] if p["category"] == "design" and p["status"] == "unclear"]
    assert len(design) == 1


def test_an_unknown_project_type_uses_the_general_list():
    text = "Need something done soon."
    first = first_points(text)
    result, fake = run({"answers": []}, [text, "ok"], first["points"], project_type="weird")
    assert result["project_type"] == "other" and result["score"]["m"] == 5


def test_all_providers_failing_raises():
    first = first_points()
    from fake_ai import status
    fake = FakeAI({MAIN: status(500), FALLBACK: status(500), GROQ: status(500)})
    with pytest.raises(providers.AllProvidersFailed):
        pipeline.reply("website", [REQUEST, REPLY], first["points"],
                       client=fake.client(), env=KEYS)


def test_the_response_has_the_same_keys_as_analyze():
    first = first_points()
    result, _ = run(ANSWERS, [REQUEST, REPLY], first["points"])
    assert set(result) == set(first)


def test_an_answered_reply_is_stable_when_the_next_reply_comes():
    # the points after reply 1 must not change when reply 2 is added
    first = first_points()
    r1_text = "Thanks for the questions, talk soon!"
    one, _ = run({"answers": []}, [REQUEST, r1_text], first["points"])
    two, _ = run({"answers": []}, [REQUEST, r1_text, "ok"], one["points"])
    key = lambda r: [(p["category"], p["quote"], p["status"], p["source"]) for p in r["points"]]
    assert key(two) == key(one)
    assert [q["text"] for q in two["questions"]] == [q["text"] for q in one["questions"]]
