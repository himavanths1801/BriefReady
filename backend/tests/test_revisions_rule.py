"""A Revisions point needs a count or limit in its quote to stay Confirmed."""

import pytest

from builders import build_questions
from commitment import NO_LIMIT, has_count_sign
from points import review, verify_points
from score import clarivue_score
from vague_words import find_vague_hits

QUESTION = "How many rounds of changes would you like included?"


def revisions(quote, project_type="website", text=None):
    kept, _ = verify_points(
        [{"label": "R", "category": "revisions", "quote": quote}], text or quote, project_type)
    return kept[0]["status"], kept[0].get("lowered")


@pytest.mark.parametrize("quote", [
    "until it feels right", "until I'm happy", "until satisfied", "as many as needed",
    "as needed", "whatever it takes", "until it looks good",
    "I'm happy to do revisions until it feels right",
    "revisions are fine", "a few rounds",
])
def test_open_ended_revisions_are_lowered(quote):
    assert revisions(quote) == ("unclear", NO_LIMIT)


@pytest.mark.parametrize("quote", [
    "two rounds of revisions", "up to 3 revisions", "unlimited revisions", "one round",
    "2 rounds", "a couple of rounds", "three revisions", "twice", "unlimited rounds",
    "up to three revisions until I'm happy",
])
def test_revisions_with_a_count_stay_confirmed(quote):
    assert revisions(quote) == ("confirmed", None)


def test_the_test_text_comes_out_unclear():
    text = "I'm happy to do revisions until it feels right."
    kept, _ = verify_points(
        [{"label": "R", "category": "revisions", "quote": "I'm happy to do revisions until it feels right"}],
        text, "website")
    assert kept[0]["status"] == "unclear" and kept[0]["lowered"] == NO_LIMIT


def test_unlimited_revisions_is_no_longer_flagged_as_a_vague_word():
    assert find_vague_hits("unlimited revisions", "website") == []
    assert [h["word"] for h in find_vague_hits("unlimited changes", "website")] == ["unlimited"]


@pytest.mark.parametrize("project_type", ["website", "mobile app", "design", "video", "writing", "other"])
def test_the_rule_applies_on_every_checklist_that_has_revisions(project_type):
    kept, _ = verify_points(
        [{"label": "R", "category": "revisions", "quote": "until I'm happy"}],
        "until I'm happy", project_type)
    if project_type == "other":
        assert kept == []             # the general list has no revisions decision
    else:
        assert kept[0]["lowered"] == NO_LIMIT


def test_the_rule_only_applies_to_the_revisions_decision():
    kept, _ = verify_points(
        [{"label": "G", "category": "goal", "quote": "a site that is as needed by customers"}],
        "a site that is as needed by customers", "website")
    assert kept[0]["status"] == "confirmed"


def test_the_question_is_the_usual_revisions_question_asked_once():
    text = "I'm happy to do revisions until it feels right."
    result = review([{"label": "R", "category": "revisions",
                      "quote": "I'm happy to do revisions until it feels right"}], text, "website")
    asked = [q for q in build_questions(result, "website") if q["key"] == "revisions"]
    assert [q["text"] for q in asked] == [QUESTION]
    assert asked[0]["kind"] == "unclear"


def test_the_lowered_point_does_not_count_in_the_score():
    text = "revisions until it feels right"
    result = review([{"label": "R", "category": "revisions", "quote": text}], text, "website")
    assert clarivue_score(result["kept"], "website")["n"] == 0


def test_a_count_sign_needs_whole_words():
    assert has_count_sign("someone") is False and has_count_sign("tone") is False
    assert has_count_sign("Two") is True


def test_until_it_looks_good_gets_the_revisions_question_and_the_design_question():
    text = "Revisions until it looks good."
    result = review([{"label": "R", "category": "revisions",
                      "quote": "Revisions until it looks good"}], text, "website")
    texts = [q["text"] for q in build_questions(result, "website")
             if q["key"] in ("revisions", "design")]
    assert QUESTION in texts and any("“looks good”" in t for t in texts) and len(texts) == 2
