import re

import pytest

from builders import build_brief, build_checklist, build_questions, to_text
from checklists import get_checklist
from points import review
from quote_check import find_quote

TEXT = "Build a modern website quickly"
WEBSITE_KEYS = [k for k, _ in get_checklist("website")]


def point(label, category, quote):
    return {"label": label, "category": category, "quote": quote}


def run(points, text, project_type):
    result = review(points, text, project_type)
    return (
        result,
        build_brief(result, project_type),
        build_checklist(result, project_type),
        build_questions(result, project_type),
    )


def test_modern_website_quickly_no_ai_points():
    _, brief, checklist, questions = run([], TEXT, "website")

    states = {e["key"]: e["state"] for e in brief}
    assert states["design"] == "unclear"
    assert states["deadline"] == "unclear"
    assert [k for k, s in states.items() if s == "missing"] == [
        "goal", "pages_features", "content", "budget",
        "hosting_domain", "revisions", "done",
    ]
    by_key = {e["key"]: e["text"] for e in brief}
    assert by_key["design"] == "Design direction: “modern” (To be confirmed)"
    assert by_key["deadline"] == "Deadline: “quickly” (To be confirmed)"
    assert by_key["budget"] == "Budget: To be confirmed"

    assert len(checklist) == 9
    assert all(line["text"].endswith("To be confirmed") for line in checklist)

    assert len(questions) == 9
    quoting = [q for q in questions if q["kind"] == "unclear"]
    assert {q["key"] for q in quoting} == {"design", "deadline"}
    assert "“modern”" in next(q["text"] for q in quoting if q["key"] == "design")
    assert "“quickly”" in next(q["text"] for q in quoting if q["key"] == "deadline")


def test_confirmed_point_in_brief_and_checklist_but_no_question():
    text = "I need five pages and a blog"
    _, brief, checklist, questions = run(
        [point("pages", "pages_features", "five pages and a blog")], text, "website")
    entry = next(e for e in brief if e["key"] == "pages_features")
    assert entry["state"] == "confirmed"
    assert entry["text"] == "Pages or features: “five pages and a blog”"
    line = next(c for c in checklist if c["key"] == "pages_features")
    assert line["text"] == "[ ] Pages or features: “five pages and a blog”"
    assert "pages_features" not in {q["key"] for q in questions}


def test_confirmed_plus_unclear_counts_as_confirmed_and_gets_no_question():
    text = "Five pages and a blog, in a modern style"
    result, brief, checklist, questions = run(
        [point("pages", "pages_features", "five pages and a blog"),
         point("pages2", "pages_features", "a modern style")],
        text, "website")
    statuses = {p["status"] for p in result["kept"] if p["category"] == "pages_features"}
    assert statuses == {"confirmed", "unclear"}
    entry = next(e for e in brief if e["key"] == "pages_features")
    assert entry["state"] == "confirmed"
    assert entry["quotes"] == ["Five pages and a blog"]
    assert "pages_features" not in {q["key"] for q in questions}
    lines = [c for c in checklist if c["key"] == "pages_features"]
    assert len(lines) == 1 and lines[0]["state"] == "confirmed"


def test_several_confirmed_points_each_get_a_checklist_line():
    text = "A shop page and a blog page"
    _, brief, checklist, _ = run(
        [point("a", "pages_features", "a shop page"),
         point("b", "pages_features", "a blog page")], text, "website")
    lines = [c for c in checklist if c["key"] == "pages_features"]
    assert [c["quote"] for c in lines] == ["A shop page", "a blog page"]
    entry = next(e for e in brief if e["key"] == "pages_features")
    assert entry["text"] == "Pages or features:\n  “A shop page”\n  “a blog page”"


def test_non_website_type_uses_five_item_list_in_all_outputs():
    _, brief, checklist, questions = run([], "Build a modern logo", "logo")
    keys = ["scope", "deadline", "budget", "content", "done"]
    assert [e["key"] for e in brief] == keys
    assert [c["key"] for c in checklist] == keys
    assert [q["key"] for q in questions] == keys
    scope = next(q for q in questions if q["key"] == "scope")
    assert scope["kind"] == "unclear"
    assert "“modern”" in scope["text"]


def test_unclear_question_quotes_the_vague_words_not_the_whole_quote():
    text = "I want a clean modern look for my cafe"
    result = {"kept": [{
        "label": "look", "category": "design",
        "quote": "a clean modern look for my cafe", "status": "unclear",
    }]}
    questions = build_questions(result, "website")
    design = next(q for q in questions if q["key"] == "design")
    assert "“clean”" in design["text"] and "“modern”" in design["text"]
    assert "cafe" not in design["text"]
    assert design["text"].startswith("What do you mean by “clean” and “modern”?")


def test_unclear_question_falls_back_to_whole_quote_when_no_vague_word():
    result = {"kept": [{
        "label": "x", "category": "design",
        "quote": "something with flair", "status": "unclear",
    }]}
    design = next(q for q in build_questions(result, "website") if q["key"] == "design")
    assert "“something with flair”" in design["text"]


def test_question_lists_only_the_words_of_its_own_decision():
    text = "I want it to look clean and be done quickly"
    pts = [point("x", "design", text)]
    _, _, _, questions = run(pts, text, "website")
    by_key = {q["key"]: q["text"] for q in questions}
    assert "“clean”" in by_key["design"] and "quickly" not in by_key["design"]
    assert "“quickly”" in by_key["deadline"] and "clean" not in by_key["deadline"]


def test_words_of_one_decision_stay_in_one_question():
    text = "I want a clean and modern look"
    _, _, _, questions = run([point("x", "design", text)], text, "website")
    design = next(q for q in questions if q["key"] == "design")
    assert design["text"].startswith("What do you mean by “clean” and “modern”?")


INPUTS = [
    ("I want it to look clean and be done quickly", "website",
     [point("x", "design", "I want it to look clean and be done quickly")]),
    (TEXT, "website", []),
    ("I need five pages and a blog, cheap and fast", "website",
     [point("p", "pages_features", "five pages and a blog")]),
    ("Need a clean, simple logo ASAP", "logo",
     [point("s", "scope", "a clean, simple logo")]),
    ("Build me an app.\nBudget is Rs 50,000. Affordable please.", "app",
     [point("b", "budget", "Budget is Rs 50,000")]),
]


@pytest.mark.parametrize("text,project_type,points", INPUTS)
def test_every_quote_shown_is_in_the_original_text(text, project_type, points):
    result, brief, checklist, questions = run(points, text, project_type)
    shown = re.findall(r"“([^”]*)”", to_all_text(brief, checklist, questions))
    assert shown
    for quote in shown:
        assert find_quote(quote, text) is not None, quote


def to_all_text(brief, checklist, questions):
    blocks = to_text(brief, checklist, questions)
    return "\n".join(blocks.values())


@pytest.mark.parametrize("text,project_type,points", INPUTS)
def test_output_follows_checklist_order(text, project_type, points):
    keys = [k for k, _ in get_checklist(project_type)]
    # shuffle the order of the kept points to be sure order comes from the list
    result = review(points, text, project_type)
    result["kept"] = list(reversed(result["kept"]))
    for built in (build_brief(result, project_type),
                  build_checklist(result, project_type),
                  build_questions(result, project_type)):
        positions = [keys.index(e["key"]) for e in built]
        assert positions == sorted(positions)


def test_to_text_returns_three_blocks_without_empty_lines():
    _, brief, checklist, questions = run([], TEXT, "website")
    blocks = to_text(brief, checklist, questions)
    assert list(blocks) == ["brief", "checklist", "questions"]
    for block in blocks.values():
        assert block.strip() == block
        assert "" not in block.split("\n")
    assert blocks["brief"].startswith("Draft brief\nGoal: To be confirmed")
    assert blocks["questions"].split("\n")[1].startswith("1. ")
    assert len(blocks["questions"].split("\n")) == 10  # heading + 9 questions


def test_everything_confirmed_gives_no_questions():
    keys = [k for k, _ in get_checklist("logo")]
    text = "scope deadline in 3 days budget 500 content done"
    # a Budget point is only Confirmed if its quote has an amount, and a
    # Deadline point only if its quote has a sign of a time
    quotes = {"budget": "budget 500", "deadline": "deadline in 3 days"}
    points = [point(k, k, quotes.get(k, k)) for k in keys]
    result, brief, checklist, questions = run(points, text, "logo")
    assert result["missing"] == []
    assert questions == []
    blocks = to_text(brief, checklist, questions)
    assert blocks["questions"] == (
        "Questions for the client\nNo open questions. Everything is confirmed.")
    assert "" not in blocks["questions"].split("\n")


def test_builders_agree_with_missing_from_review():
    result, brief, _, _ = run([], TEXT, "website")
    missing = [e["key"] for e in brief if e["state"] == "missing"]
    assert missing == [m["key"] for m in result["missing"]]


# ---- commitment level questions ----

def kept(label, category, quote, status, lowered=None):
    p = {"label": label, "category": category, "quote": quote, "status": status}
    if lowered:
        p["lowered"] = lowered
    return p


def questions_for(points, project_type="website"):
    return build_questions({"kept": points}, project_type)


def test_soft_point_gets_the_required_or_nice_to_have_question():
    qs = questions_for([kept("Blog", "pages_features", "ideally a blog", "unclear", "soft_wording")])
    texts = [q["text"] for q in qs if q["key"] == "pages_features"]
    assert texts == ["You said “ideally a blog”. Is this required, or a nice-to-have?"]


def test_soft_point_is_asked_about_even_when_another_point_confirms_the_decision():
    qs = questions_for([
        kept("Pages", "pages_features", "a menu page", "confirmed"),
        kept("Blog", "pages_features", "ideally a blog", "unclear", "soft_wording"),
    ])
    assert [q["text"] for q in qs if q["key"] == "pages_features"] == [
        "You said “ideally a blog”. Is this required, or a nice-to-have?"]


def test_budget_without_an_amount_asks_for_the_amount():
    qs = questions_for([kept("Money", "budget", "My budget is flexible", "unclear", "no_amount")])
    assert [q["text"] for q in qs if q["key"] == "budget"] == [
        "You said “My budget is flexible”. What amount or range do you have in mind?"]


def test_no_amount_question_is_skipped_when_another_budget_point_has_an_amount():
    qs = questions_for([
        kept("Money", "budget", "Rs 40,000", "confirmed"),
        kept("Money 2", "budget", "flexible budget", "unclear", "no_amount"),
    ])
    assert [q for q in qs if q["key"] == "budget"] == []


def test_one_question_per_point_when_a_vague_point_and_a_soft_point_share_a_decision():
    qs = questions_for([
        kept("Look", "design", "a modern look", "unclear"),
        kept("Extra", "design", "ideally animations", "unclear", "soft_wording"),
    ])
    design = [q["text"] for q in qs if q["key"] == "design"]
    assert len(design) == 2
    assert design[0].startswith("What do you mean by “modern”?")
    assert design[1] == "You said “ideally animations”. Is this required, or a nice-to-have?"


def test_two_soft_points_in_one_decision_share_one_question():
    qs = questions_for([
        kept("A", "pages_features", "ideally a blog", "unclear", "soft_wording"),
        kept("B", "pages_features", "an optional shop", "unclear", "soft_wording"),
    ])
    assert [q["text"] for q in qs if q["key"] == "pages_features"] == [
        "You said “ideally a blog” and “an optional shop”. Is this required, or a nice-to-have?"]


def test_points_without_a_flag_give_the_same_questions_as_before():
    qs = questions_for([kept("Look", "design", "a clean modern look", "unclear")])
    assert [q["text"] for q in qs if q["key"] == "design"] == [
        "What do you mean by “clean” and “modern”? Could you share two examples you like?"]


# ---- a vague word is asked about once ----

from points import review as _review
from score import clarivue_score as _score


def _pt(label, category, quote):
    return {"label": label, "category": category, "quote": quote}


def _asked(text, project_type, points):
    result = _review(points, text, project_type)
    return result, build_questions(result, project_type)


def _about(questions, word):
    return [q for q in questions if f"“{word}”" in q["text"]]


LOGO = "I need a modern logo for my bakery. Three colours, by 20 January, budget Rs 5,000."
LOGO_POINTS = [_pt("Logo", "goal", "I need a modern logo for my bakery"),
               _pt("Colours", "brand_assets", "Three colours"),
               _pt("Date", "deadline", "by 20 January"),
               _pt("Money", "budget", "budget Rs 5,000")]


def test_modern_in_a_logo_goal_quote_is_asked_once_by_the_design_decision():
    result, questions = _asked(LOGO, "design", LOGO_POINTS)
    asked = _about(questions, "modern")
    assert [q["key"] for q in asked] == ["design"]
    assert asked[0]["text"] == "What do you mean by “modern”? Could you share two designs you like?"


def test_removing_the_duplicate_does_not_change_points_or_score():
    result, _ = _asked(LOGO, "design", LOGO_POINTS)
    assert [(p["category"], p["status"]) for p in result["kept"]] == [
        ("goal", "unclear"), ("brand_assets", "confirmed"), ("deadline", "confirmed"),
        ("budget", "confirmed"), ("design", "unclear")]
    assert _score(result["kept"], "design")["text"] == "3 of 8"
    brief = {e["key"]: e["text"] for e in build_brief(result, "design")}
    # the brief is built a different way and keeps showing the goal quote
    assert brief["goal"] == "Goal or use: “I need a modern logo for my bakery” (To be confirmed)"


def test_modern_in_a_website_goal_quote_is_asked_once():
    text = "I need a modern website for my bakery."
    result, questions = _asked(text, "website", [_pt("Goal", "goal", "I need a modern website for my bakery")])
    assert [q["key"] for q in _about(questions, "modern")] == ["design"]
    assert [(p["category"], p["status"]) for p in result["kept"]] == [
        ("goal", "unclear"), ("design", "unclear")]
    assert _score(result["kept"], "website")["text"] == "0 of 9"


def test_the_same_word_in_two_unrelated_places_is_asked_once():
    text = "I want a modern logo and a modern business card."
    result, questions = _asked(text, "design", [_pt("Logo", "goal", "a modern logo"),
                                                _pt("Card", "deliverables", "a modern business card")])
    assert [q["key"] for q in _about(questions, "modern")] == ["design"]
    assert [p["status"] for p in result["kept"]] == ["unclear", "unclear", "unclear"]


def test_a_word_is_still_asked_by_a_decision_when_its_own_decision_asks_nothing():
    # "Three colours" confirms the style decision, so the goal keeps the question
    text = "I need a modern logo. Three colours."
    result, questions = _asked(text, "design", [_pt("Logo", "goal", "I need a modern logo"),
                                                _pt("Colours", "design", "Three colours")])
    assert [q["key"] for q in _about(questions, "modern")] == ["goal"]


def test_a_word_is_matched_ignoring_capitals():
    text = "Modern logo please. I like a modern look."
    result, questions = _asked(text, "design", [_pt("Logo", "goal", "Modern logo please"),
                                                _pt("Look", "deliverables", "a modern look")])
    assert len([q for q in questions if "odern" in q["text"]]) == 1


def test_different_words_in_different_decisions_are_each_still_asked():
    text = "Build a modern website quickly. Budget around Rs 40,000."
    _, questions = _asked(text, "website", [_pt("Look", "design", "Build a modern website quickly"),
                                            _pt("Money", "budget", "Budget around Rs 40,000"),
                                            _pt("Soon", "deadline", "quickly")])
    assert [q["text"] for q in questions if q["kind"] == "unclear"] == [
        "What do you mean by “modern”? Could you share two examples you like?",
        "What do you mean by “quickly”? Is there a date you need it by?"]


def test_two_words_in_one_quote_stay_together_when_not_duplicated():
    text = "A clean modern look."
    _, questions = _asked(text, "website", [_pt("Look", "design", "A clean modern look")])
    assert [q["text"] for q in questions if q["key"] == "design"] == [
        "What do you mean by “clean” and “modern”? Could you share two examples you like?"]


def test_soft_wording_questions_are_not_affected():
    text = "Ideally a blog. Something modern."
    result, questions = _asked(text, "website", [_pt("Blog", "pages_features", "Ideally a blog")])
    texts = [q["text"] for q in questions]
    assert "You said “Ideally a blog”. Is this required, or a nice-to-have?" in texts
    assert len(_about(questions, "modern")) == 1
