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


# ---- overlap rule: skipped only when the same category is already Unclear ----

def test_vague_word_in_a_kept_quote_of_the_same_category_makes_no_second_point():
    text = "It should look clean"
    result = review([point("Look", "design", "It should look clean")], text, "website")
    assert [(p["category"], p["quote"], p["status"]) for p in result["kept"]] == [
        ("design", "It should look clean", "unclear"),
    ]


def test_vague_word_of_another_category_in_a_kept_quote_gets_its_own_point():
    text = "It should look high quality"
    result = review([point("Look", "design", "It should look high quality")], text, "website")
    assert [(p["category"], p["quote"], p["status"]) for p in result["kept"]] == [
        ("design", "It should look high quality", "unclear"),
        ("done", "high quality", "unclear"),
    ]
    assert "done" not in {m["key"] for m in result["missing"]}


def test_other_category_hit_applies_to_confirmed_points_too():
    text = "Keep it simple and affordable"
    result = review([point("Money", "budget", "simple and affordable")], text, "website")
    # "affordable" (budget) is covered; "simple" (design) is a different idea
    assert [(p["category"], p["quote"]) for p in result["kept"]] == [
        ("budget", "simple and affordable"),
        ("design", "simple"),
    ]


def test_vague_word_that_no_quote_covers_still_makes_an_unclear_point():
    text = "I need a bakery site, cheap"
    result = review([point("Goal", "goal", "a bakery site")], text, "website")
    by_category = {p["category"]: p for p in result["kept"]}
    assert by_category["goal"]["status"] == "confirmed"
    assert by_category["budget"] == {
        "label": "cheap", "category": "budget", "quote": "cheap", "status": "unclear",
    }


# ---- trailing punctuation ----

def quote_of(text, quote, category="goal"):
    kept, dropped = verify_points([point("x", category, quote)], text, "website")
    return kept, dropped


def test_trailing_full_stop_is_not_shown():
    kept, _ = quote_of("Budget is around $500. Call me.", "Budget is around $500.", "budget")
    assert kept[0]["quote"] == "Budget is around $500"


def test_inner_full_stop_is_kept():
    kept, _ = quote_of("Use Version 2.0 of the site. Thanks", "Version 2.0 of the site.")
    assert kept[0]["quote"] == "Version 2.0 of the site"


def test_every_trailing_trim_character_is_cut():
    kept, _ = quote_of("Is it ready?!;:, ... ok", "Is it ready?!;:, ...")
    assert kept[0]["quote"] == "Is it ready"


def test_leading_punctuation_is_kept():
    kept, _ = quote_of("Want (maybe) five pages. Ok", "(maybe) five pages.")
    assert kept[0]["quote"] == "(maybe) five pages"


def test_trimmed_quote_still_matches_the_pasted_text():
    from quote_check import find_quote
    text = "Hi. It should look good and be done quickly. Bye"
    kept, _ = quote_of(text, "and be done quickly.", "deadline")
    assert find_quote(kept[0]["quote"], text) == kept[0]["quote"]


def test_quote_that_is_only_punctuation_is_dropped_safely():
    kept, dropped = quote_of("Wait... ok then", "...")
    assert kept == []
    assert dropped[0]["reason"] == "quote too short"


def test_length_check_runs_on_the_quote_as_found_so_ok_with_a_stop_stays_valid():
    kept, dropped = quote_of("Say OK. Then go", "OK.")
    assert dropped == []
    assert kept[0]["quote"] == "OK"
    # a quote that is already too short before trimming is still dropped
    kept, dropped = quote_of("Say OK. Then go", "OK")
    assert kept == [] and dropped[0]["reason"] == "quote too short"


def test_placeholder_at_the_end_is_not_cut():
    kept, _ = quote_of("Email me at [EMAIL_1]. Thanks", "Email me at [EMAIL_1].")
    assert kept[0]["quote"] == "Email me at [EMAIL_1]"
    kept, _ = quote_of("Call [PHONE_1]", "Call [PHONE_1]")
    assert kept[0]["quote"] == "Call [PHONE_1]"


# ---- the live sample, with the filter already applied ----

LIVE_FILTERED = (
    "Hi, I need a modern website for my bakery. It should look good and be done "
    "quickly. Budget is around $500. Call me at [PHONE_1] or email [EMAIL_1]."
)
LIVE_POINTS = [
    point("Modern website needed", "goal", "I need a modern website for my bakery."),
    point("Look good style", "design", "It should look good"),
    point("Done quickly deadline", "deadline", "and be done quickly."),
    point("Budget around 500", "budget", "Budget is around $500."),
]


def test_live_sample_gives_four_points_and_one_of_nine():
    result = review(LIVE_POINTS, LIVE_FILTERED, "website")
    assert result["dropped"] == []
    assert [(p["category"], p["quote"], p["status"]) for p in result["kept"]] == [
        ("goal", "I need a modern website for my bakery", "unclear"),
        ("design", "It should look good", "unclear"),
        ("deadline", "and be done quickly", "unclear"),
        ("budget", "Budget is around $500", "confirmed"),
    ]
    assert "good" not in [p["label"] for p in result["kept"]]
    score = clarivue_score(result["kept"], "website")
    assert (score["text"], score["colour"]) == ("1 of 9", "red")


# ---- exception phrases in the whole pipeline of rules (no AI) ----

def test_fast_loading_point_is_confirmed_and_deadline_stays_missing():
    text = "I need a fast-loading website for my bakery"
    result = review([point("Speed", "pages_features", "a fast-loading website")], text, "website")
    assert [(p["category"], p["status"]) for p in result["kept"]] == [("pages_features", "confirmed")]
    assert "deadline" in {m["key"] for m in result["missing"]}


def test_quick_check_ins_do_not_make_a_deadline_point():
    text = "I want quick check-ins every week"
    result = review([], text, "website")
    assert result["kept"] == []
    assert "deadline" in {m["key"] for m in result["missing"]}


def test_clean_well_commented_code_is_confirmed_on_the_general_list():
    text = "I need clean, well-commented code"
    result = review([point("Code", "scope", "clean, well-commented code")], text, "other")
    assert [(p["category"], p["status"]) for p in result["kept"]] == [("scope", "confirmed")]


def test_done_fast_and_clean_modern_stay_unclear():
    result = review([], "I need my website done fast", "website")
    assert [(p["category"], p["status"]) for p in result["kept"]] == [("deadline", "unclear")]
    result = review([], "Make it clean and modern", "website")
    assert by_category(result["kept"], "unclear") == {"design"}


def test_fast_loading_site_done_fast_still_flags_fast():
    text = "I need a fast-loading site done fast"
    result = review([point("Speed", "pages_features", "a fast-loading site")], text, "website")
    assert {p["category"]: p["status"] for p in result["kept"]} == {
        "pages_features": "confirmed", "deadline": "unclear"}
    assert "deadline" not in {m["key"] for m in result["missing"]}
