"""A Deadline point needs a sign of a time in its quote to stay Confirmed."""

import pytest

from builders import build_questions
from commitment import NO_TIME, has_time_sign
from points import review, verify_points
from score import clarivue_score


def deadline(quote, text=None, project_type="website"):
    text = text or f"Please send {quote} soon after."
    kept, _ = verify_points(
        [{"label": "When", "category": "deadline", "quote": quote}], text, project_type)
    return kept[0]["status"], kept[0].get("lowered")


@pytest.mark.parametrize("quote", ["timeline", "estimated timeline", "Timeline"])
def test_a_timeline_with_no_time_in_it_is_lowered(quote):
    assert deadline(quote) == ("unclear", NO_TIME)


@pytest.mark.parametrize("quote", [
    "within seven days", "by 20 January", "by Friday", "24 hours", "next week",
    "tomorrow", "today", "tonight", "in two months", "by March", "in 3 weeks",
    "two-week turnaround", "by 20 Jan", "by Fri", "May 20", "in May 2027", "Jan 20",
    "20 Jan", "Fri 5pm", "on Sat", "before Mon", "until Dec", "next Tue", "by SEPT",
    "Friday", "January", "in January",
])
def test_a_quote_with_a_time_stays_confirmed(quote):
    assert deadline(quote) == ("confirmed", None)


@pytest.mark.parametrize("quote", ["ASAP", "quick turnaround", "as soon as possible", "urgent"])
def test_vague_deadline_words_are_treated_as_before(quote):
    status, lowered = deadline(quote)
    assert status == "unclear" and lowered is None      # Unclear from the vague list, not lowered


@pytest.mark.parametrize("word", ["weekend", "daily", "monthly", "dayton", "mayor", "sundry"])
def test_only_whole_time_words_count(word):
    assert has_time_sign(word) is False


@pytest.mark.parametrize("project_type", ["website", "mobile app", "design", "video", "writing", "other"])
def test_the_rule_applies_on_every_checklist(project_type):
    assert deadline("timeline", project_type=project_type) == ("unclear", NO_TIME)
    assert deadline("by 20 January", project_type=project_type) == ("confirmed", None)


def test_the_rule_only_applies_to_the_deadline_decision():
    text = "I need a timeline page"
    kept, _ = verify_points(
        [{"label": "P", "category": "pages_features", "quote": "a timeline page"}], text, "website")
    assert (kept[0]["status"], "lowered" in kept[0]) == ("confirmed", False)


def test_the_lowered_deadline_does_not_count_in_the_score():
    text = "Please share your past work, estimated cost, and timeline"
    result = review([{"label": "When", "category": "deadline", "quote": "timeline"}], text, "website")
    score = clarivue_score(result["kept"], "website")
    assert score["n"] == 0
    assert "deadline" not in [m["key"] for m in result["missing"]]   # the decision is open, not missing


def test_the_lowered_deadline_gets_the_usual_deadline_question_once():
    text = "Please share your past work, estimated cost, and timeline"
    result = review([{"label": "When", "category": "deadline", "quote": "timeline"}], text, "website")
    questions = [q for q in build_questions(result, "website") if q["key"] == "deadline"]
    assert [q["text"] for q in questions] == [
        "What do you mean by “timeline”? Is there a date you need it by?"]


def test_a_lowered_deadline_and_a_vague_word_elsewhere_are_each_asked_once():
    text = "Share your timeline. I need it quickly."
    result = review([{"label": "When", "category": "deadline", "quote": "timeline"}], text, "website")
    questions = [q["text"] for q in build_questions(result, "website") if q["key"] == "deadline"]
    assert len(questions) == 2 and len(set(questions)) == 2
    assert any("“quickly”" in q for q in questions) and any("“timeline”" in q for q in questions)


def test_a_reply_answer_follows_the_same_rule():
    from replies import rebuild_earlier
    kept, _ = rebuild_earlier(
        ["Please share your timeline"],
        [{"label": "When", "category": "deadline", "quote": "timeline",
          "status": "confirmed", "source": 0}], "website")
    assert (kept[0]["status"], kept[0]["lowered"]) == ("unclear", NO_TIME)


@pytest.mark.parametrize("quote", [
    "it may be ready soon", "I sat down with the team", "the sun is out", "may", "May",
    "in may", "the mar was fixed", "wed like a site", "a fri", "oct",
])
def test_ordinary_words_are_not_a_sign_of_time(quote):
    assert has_time_sign(quote) is False


def test_it_may_be_ready_soon_is_not_confirmed():
    # "soon" is on the vague-word list, so it is Unclear from that rule
    assert deadline("it may be ready soon")[0] == "unclear"


def test_it_may_be_ready_is_lowered_for_having_no_time():
    assert deadline("it may be ready") == ("unclear", NO_TIME)
