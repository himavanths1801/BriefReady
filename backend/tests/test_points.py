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


# ---- commitment level: Confirmed points can be lowered, never raised ----

def test_soft_wording_lowers_a_confirmed_point_to_unclear():
    text = "I need a menu page and ideally a blog"
    kept, _ = verify_points([point("Blog", "pages_features", "ideally a blog")], text, "website")
    assert kept == [{"label": "Blog", "category": "pages_features",
                     "quote": "ideally a blog", "status": "unclear", "lowered": "soft_wording"}]


def test_budget_without_an_amount_is_lowered_and_with_an_amount_is_not():
    text = "My budget is flexible. Or maybe Rs 40,000."
    flexible, _ = verify_points([point("Money", "budget", "My budget is flexible")], text, "website")
    assert (flexible[0]["status"], flexible[0]["lowered"]) == ("unclear", "no_amount")
    amount, _ = verify_points([point("Money", "budget", "Rs 40,000")], text, "website")
    assert amount[0]["status"] == "confirmed" and "lowered" not in amount[0]


def test_a_number_in_a_non_budget_point_changes_nothing():
    text = "I need five pages and a blog"
    kept, _ = verify_points([point("Pages", "pages_features", "five pages and a blog")], text, "website")
    assert kept[0]["status"] == "confirmed" and "lowered" not in kept[0]


def test_a_point_already_unclear_is_not_touched_and_gets_no_flag():
    text = "Ideally a modern site"
    result = review([point("Look", "design", "Ideally a modern site")], text, "website")
    assert [(p["category"], p["status"], "lowered" in p) for p in result["kept"]] == [
        ("design", "unclear", False)]            # one point, from the vague word, no second one


def test_a_missing_decision_stays_missing():
    result = review([point("Blog", "pages_features", "ideally a blog")], "ideally a blog", "website")
    assert "budget" in {m["key"] for m in result["missing"]}
    assert "pages_features" not in {m["key"] for m in result["missing"]}   # Unclear, not Missing


def test_lowering_is_the_same_when_review_checks_the_points_again():
    text = "I need a menu page and ideally a blog"
    pts = [point("Blog", "pages_features", "ideally a blog")]
    once, _ = verify_points(pts, text, "website")
    again = review(once, text, "website")["kept"]
    assert [(p["status"], p["lowered"]) for p in again] == [("unclear", "soft_wording")]


def test_a_lowered_point_does_not_hide_a_vague_word_in_the_same_decision():
    # "basic" belongs to pages_features, outside the lowered quote
    text = "A basic site. Ideally a blog."
    result = review([point("Blog", "pages_features", "Ideally a blog")], text, "website")
    assert sorted(p["quote"] for p in result["kept"]) == ["Ideally a blog", "basic"]


def test_the_score_drops_after_a_point_is_lowered():
    text = "My budget is flexible. I need five pages."
    pts = [point("Money", "budget", "My budget is flexible"),
           point("Pages", "pages_features", "five pages")]
    before = clarivue_score([{**p, "status": "confirmed"} for p in pts], "website")
    after = clarivue_score(review(pts, text, "website")["kept"], "website")
    assert (before["n"], after["n"]) == (2, 1)
    assert after["text"] == "1 of 9"


def test_nice_to_have_with_hyphens_lowers_a_point():
    text = "Nice-to-have: online ordering. Must have a menu page."
    kept, _ = verify_points([point("Orders", "pages_features", "Nice-to-have: online ordering")], text, "website")
    assert (kept[0]["status"], kept[0]["lowered"]) == ("unclear", "soft_wording")


# ---- soft wording just before the quote ----

def lowered(text, quote, category="pages_features"):
    kept, _ = verify_points([point("P", category, quote)], text, "website")
    return kept[0]["status"], kept[0].get("lowered")


def test_nice_to_have_before_a_short_quote_lowers_the_point():
    text = "Nice-to-have: online ordering. Must have a menu page and contact form."
    assert lowered(text, "online ordering") == ("unclear", "soft_wording")
    assert lowered(text, "Must have a menu page and contact form") == ("confirmed", None)


def test_a_comma_between_the_soft_word_and_the_quote_stops_it():
    assert lowered("Ideally, a blog", "a blog") == ("confirmed", None)


def test_a_soft_word_five_words_before_does_not_lower_it():
    text = "Ideally one two three four blog"
    assert lowered(text, "blog") == ("confirmed", None)
    assert lowered("Ideally one two three blog", "blog") == ("unclear", "soft_wording")


def test_hyphen_and_capital_variants_before_the_quote():
    for text in ("NICE-TO-HAVE: online ordering", "nice to have - online ordering",
                 "IF-POSSIBLE online ordering"):
        assert lowered(text, "online ordering") == ("unclear", "soft_wording"), text


def test_before_check_looks_at_the_first_place_the_quote_occurs():
    text = "A blog is a must. Ideally a blog."
    # the quote "a blog" first occurs at the start, with nothing soft before it
    assert lowered(text, "A blog") == ("confirmed", None)


def test_ideally_a_blog_and_5_pages_lowers_both_points():
    # Known limit: the soft word is within 4 words of "5 pages" too, so a
    # separate "5 pages" point is lowered as well.
    text = "Ideally a blog and 5 pages, by 15 Jan. Must have a contact form."
    pts = [point("Blog", "pages_features", "a blog"),
           point("Pages", "pages_features", "5 pages"),
           point("Form", "pages_features", "Must have a contact form")]
    kept, _ = verify_points(pts, text, "website")
    assert [(p["label"], p["status"]) for p in kept] == [
        ("Blog", "unclear"), ("Pages", "unclear"), ("Form", "confirmed")]


def test_ideally_a_blog_and_5_pages_in_one_quote_is_lowered_once():
    text = "Ideally a blog and 5 pages"
    result = review([point("Both", "pages_features", "a blog and 5 pages")], text, "website")
    assert [(p["status"], p["lowered"]) for p in result["kept"]] == [("unclear", "soft_wording")]
