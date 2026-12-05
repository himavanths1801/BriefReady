from points import (
    MIN_QUOTE_CHARS,
    add_vague_points,
    find_missing,
    review,
    verify_points,
)
from score import clarivue_score

TEXT = "Build a modern website quickly"


def point(label, category, quote):
    return {"label": label, "category": category, "quote": quote}


def by_category(kept, status):
    return {p["category"] for p in kept if p["status"] == status}


def test_no_ai_points_gives_two_unclear_seven_missing_score_zero_red():
    result = review([], TEXT, "website")
    assert by_category(result["kept"], "unclear") == {"design", "deadline"}
    quotes = {p["category"]: p["quote"] for p in result["kept"]}
    assert quotes == {"design": "modern", "deadline": "quickly"}
    assert len(result["missing"]) == 7
    missing_keys = {m["key"] for m in result["missing"]}
    assert missing_keys == {
        "goal", "pages_features", "content", "budget",
        "hosting_domain", "revisions", "done",
    }
    score = clarivue_score(result["kept"], "website")
    assert (score["n"], score["m"], score["text"], score["colour"]) == (
        0, 9, "0 of 9", "red",
    )


def test_reworded_quote_is_dropped():
    kept, dropped = verify_points(
        [point("site", "pages_features", "Build a contemporary website")],
        TEXT, "website",
    )
    assert kept == []
    assert dropped[0]["reason"] == "quote not found"


def test_category_outside_the_list_is_dropped():
    kept, dropped = verify_points(
        [point("x", "colour_scheme", "Build a")], TEXT, "website",
    )
    assert kept == []
    assert dropped[0]["reason"] == "category not in checklist"


def test_category_from_website_list_is_dropped_for_other_type():
    kept, dropped = verify_points(
        [point("x", "design", "Build a modern logo")], "Build a modern logo", "logo",
    )
    assert kept == []
    assert dropped[0]["reason"] == "category not in checklist"


def test_short_quote_is_dropped():
    assert MIN_QUOTE_CHARS == 3
    kept, dropped = verify_points(
        [point("x", "scope", "Bu")], "Bu is here", "logo",
    )
    assert kept == []
    assert dropped[0]["reason"] == "quote too short"


def test_quote_at_minimum_length_is_kept():
    kept, dropped = verify_points(
        [point("x", "scope", "Bui")], "Bui is here", "logo",
    )
    assert len(kept) == 1 and dropped == []


def test_bad_points_are_dropped():
    kept, dropped = verify_points(
        [{"label": "x"}, "text", point("x", None, "Build")], TEXT, "website",
    )
    assert kept == []
    assert [d["reason"] for d in dropped] == ["bad point"] * 3


def test_kept_point_returns_exact_original_passage():
    kept, _ = verify_points(
        [point("site", "pages_features", "BUILD A")], TEXT, "website",
    )
    assert kept[0]["quote"] == "Build a"
    assert kept[0]["status"] == "confirmed"


def test_confirmed_point_with_vague_word_becomes_unclear():
    kept, dropped = verify_points(
        [point("look", "design", "a modern website")], TEXT, "website",
    )
    assert dropped == []
    assert kept[0]["status"] == "unclear"


def test_unclear_only_decision_is_not_missing_and_does_not_score():
    result = review([], TEXT, "website")
    missing_keys = {m["key"] for m in result["missing"]}
    assert "design" not in missing_keys
    assert "deadline" not in missing_keys
    assert clarivue_score(result["kept"], "website")["n"] == 0


def test_vague_hit_skipped_when_unclear_point_already_in_category():
    kept, _ = verify_points(
        [point("look", "design", "a modern website")], TEXT, "website",
    )
    after = add_vague_points(kept, TEXT, "website")
    design = [p for p in after if p["category"] == "design"]
    assert len(design) == 1
    assert len([p for p in after if p["category"] == "deadline"]) == 1


def test_confirmed_points_do_not_cover_vague_hit():
    text = "Five pages and a blog, in a modern style"
    kept, _ = verify_points(
        [point("pages", "pages_features", "Five pages and a blog")], text, "website",
    )
    after = add_vague_points(kept, text, "website")
    assert by_category(after, "confirmed") == {"pages_features"}
    assert by_category(after, "unclear") == {"design"}


def test_find_missing_with_confirmed_covers_decision():
    kept = [{"label": "x", "category": "scope", "quote": "q", "status": "confirmed"}]
    keys = [m["key"] for m in find_missing(kept, "logo")]
    assert keys == ["deadline", "budget", "content", "done"]


def test_non_website_type_uses_five_item_list():
    result = review([], "Need a logo", "logo")
    assert [m["key"] for m in result["missing"]] == [
        "scope", "deadline", "budget", "content", "done",
    ]
    assert clarivue_score(result["kept"], "logo")["m"] == 5


def test_modern_logo_gives_unclear_scope_hit():
    result = review([], "Build a modern logo", "logo")
    assert [(p["category"], p["quote"], p["status"]) for p in result["kept"]] == [
        ("scope", "modern", "unclear"),
    ]
    assert "scope" not in {m["key"] for m in result["missing"]}
