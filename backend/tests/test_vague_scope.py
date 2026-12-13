"""A vague word lowers a point only when it belongs to that point's own decision."""

import pytest

from builders import build_questions
from points import review, verify_points
from score import clarivue_score
from vague_words import find_vague_hits, has_real_content


def pt(category, quote, label="P"):
    return {"label": label, "category": category, "quote": quote}


def status(category, quote, project_type="website", text=None):
    kept, _ = verify_points([pt(category, quote)], text or quote, project_type)
    return kept[0]["status"], kept[0].get("lowered")


PAGES = "Create a modern homepage and up to four interior pages that I can easily expand later"
CMS = "Implement a user-friendly content management system (WordPress, Webflow, or a comparable platform)"
GOAL = "build a clean, responsive website that represents my business professionally from day one"
CATALOG = "Secure product catalog with search, filters, and SKU management"


# ---- a word from another decision no longer lowers the point ----

@pytest.mark.parametrize("category, quote", [
    ("pages_features", PAGES),
    ("goal", GOAL),
    ("content", CMS),
    ("pages_features", CATALOG),
])
def test_a_point_with_real_content_stays_confirmed(category, quote):
    assert status(category, quote) == ("confirmed", None)


def test_the_vague_word_is_raised_as_its_own_unclear_point_with_its_own_question():
    text = f"{PAGES}. {CMS}. {GOAL}."
    result = review([pt("pages_features", PAGES), pt("content", CMS), pt("goal", GOAL)],
                    text, "website")
    by = {(p["category"], p["quote"]): p["status"] for p in result["kept"]}
    assert by[("pages_features", PAGES)] == "confirmed"
    assert by[("content", CMS)] == "confirmed"
    assert by[("goal", GOAL)] == "confirmed"
    design = [p for p in result["kept"] if p["category"] == "design"]
    assert design and all(p["status"] == "unclear" for p in design)
    questions = [q for q in build_questions(result, "website") if q["key"] == "design"]
    assert len(questions) == 1 and questions[0]["kind"] == "unclear"
    assert "modern" in questions[0]["text"]   # one Unclear design point, for the first word


def test_ask_once_still_holds_the_word_is_asked_under_its_home_decision_only():
    result = review([pt("pages_features", PAGES)], PAGES, "website")
    asked = [q for q in build_questions(result, "website") if "modern" in q["text"]]
    assert [q["key"] for q in asked] == ["design"]


def test_the_score_counts_the_confirmed_point_and_not_the_vague_one():
    result = review([pt("pages_features", PAGES), pt("goal", GOAL)], f"{PAGES}. {GOAL}.", "website")
    score = clarivue_score(result["kept"], "website")
    assert score["n"] == 2            # pages and goal are Confirmed; design is Unclear


# ---- a word from the point's own decision still lowers it ----

def test_done_fast_as_a_done_point_is_lowered_by_the_guard():
    assert status("done", "done fast") == ("unclear", None)


def test_quickly_in_a_deadline_point_is_lowered():
    assert status("deadline", "I need it quickly") == ("unclear", None)


def test_simple_alone_as_a_goal_is_lowered_by_the_guard():
    assert status("goal", "simple") == ("unclear", None)


def test_as_soon_as_possible_as_a_deadline_is_lowered():
    assert status("deadline", "as soon as possible") == ("unclear", None)


def test_attractive_and_modern_as_a_design_direction_is_lowered():
    assert status("design", "attractive and modern") == ("unclear", None)


def test_a_design_point_that_is_only_clean_modern_is_lowered():
    assert status("design", "clean, modern") == ("unclear", None)


def test_a_design_point_with_a_design_word_and_lots_of_content_is_still_lowered():
    quote = "a modern layout with a hero image, a pricing table and a footer"
    assert status("design", quote) == ("unclear", None)


@pytest.mark.parametrize("quote", ["make it nice", "a good website"])
def test_words_that_are_not_on_the_list_are_not_lowered_by_this_rule(quote):
    # "nice" and "good" are not vague-list words (good was removed on purpose),
    # so these stay Confirmed, as before this change.
    assert status("goal", quote) == ("confirmed", None)


# ---- the guard ----

def test_a_digit_counts_as_content():
    assert status("pages_features", "5 modern pages") == ("confirmed", None)


def test_two_content_words_are_not_enough():
    assert status("pages_features", "modern homepage design") == ("unclear", None)


def test_stop_words_do_not_count_as_content():
    assert has_real_content("the and of a modern to for", find_vague_hits("modern", "website")) is False


# ---- the other lowering rules are unchanged ----

def test_soft_wording_and_the_deadline_rule_still_lower_points():
    assert status("pages_features", "ideally a blog with comments and a shop") == (
        "unclear", "soft_wording")
    assert status("deadline", "timeline") == ("unclear", "no_time")
    assert status("budget", "my budget is flexible") == ("unclear", "no_amount")


# ---- exception phrases ----

@pytest.mark.parametrize("text", [
    "ensure the site loads quickly",
    "make sure pages load quickly",
    "the site loads fast",
    "fast on desktop and mobile",
    "quick flashes of stats",
    "as soon as we start",
    "as soon as we begin",
])
def test_the_new_exception_phrases_are_not_flagged(text):
    assert find_vague_hits(text, "website") == []


@pytest.mark.parametrize("text, word", [
    ("I need it done fast", "fast"),
    ("I need it as soon as possible", "soon"),
    ("respond quickly please", "quickly"),
    ("the site loads quickly but I want it done quickly", "quickly"),
    ("a quick turnaround", "quick"),
])
def test_other_uses_of_the_same_words_are_still_flagged(text, word):
    assert word in [h["word"] for h in find_vague_hits(text, "website")]
