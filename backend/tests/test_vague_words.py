from checklists import category_keys
from vague_words import VAGUE_WORDS, contains_vague_word, find_vague_hits


def test_list_is_about_forty_words_and_categories_are_website_keys():
    assert 35 <= len(VAGUE_WORDS) <= 55
    valid = category_keys("website")
    assert all(cat in valid for _, cat in VAGUE_WORDS)


def test_hits_return_exact_words_from_original_text():
    hits = find_vague_hits("Build a MODERN website QuIcKlY", "website")
    found = {(h["category"], h["quote"]) for h in hits}
    assert found == {("design", "MODERN"), ("deadline", "QuIcKlY")}


def test_vague_word_not_in_text_does_not_appear():
    hits = find_vague_hits("Build a website for my bakery", "website")
    assert hits == []


def test_word_inside_another_word_is_not_a_hit():
    # "fast" must not match inside "breakfast"
    assert find_vague_hits("A site for my breakfast cafe", "website") == []


def test_phrase_hit():
    hits = find_vague_hits("I need it as soon as possible, right away", "website")
    quotes = {h["quote"] for h in hits}
    assert "right away" in quotes


def test_default_category_off_the_list_falls_back_to_scope():
    hits = find_vague_hits("Build a modern logo", "logo")
    assert hits == [{"word": "modern", "category": "scope", "quote": "modern"}]


def test_default_category_on_the_list_is_kept_for_general_list():
    hits = find_vague_hits("Need a logo asap and cheap", "logo")
    cats = {h["word"]: h["category"] for h in hits}
    assert cats == {"asap": "deadline", "cheap": "budget"}


def test_contains_vague_word():
    assert contains_vague_word("a clean look")
    assert not contains_vague_word("five pages with a blog")


# ---- good, great and fresh are not vague words ----

def test_removed_words_are_not_in_the_list():
    words = {w for w, _ in VAGUE_WORDS}
    assert not words & {"good", "great", "fresh"}  # no standalone entry


def test_everyday_uses_of_removed_words_make_no_vague_point():
    from points import review
    for text in ("Good morning, I need a website", "Great to meet you", "fresh bread"):
        assert find_vague_hits(text, "website") == [], text
        result = review([], text, "website")
        assert result["kept"] == [], text


def test_high_quality_still_makes_a_done_point():
    from points import review
    result = review([], "I want high quality work", "website")
    assert [(p["category"], p["quote"], p["status"]) for p in result["kept"]] == [
        ("done", "high quality", "unclear"),
    ]


# ---- phrases that replace good and great ----

def test_look_good_makes_a_design_point_unclear():
    from points import review
    text = "It should look good"
    result = review([{"label": "Look", "category": "design", "quote": "It should look good"}],
                    text, "website")
    assert [(p["category"], p["quote"], p["status"]) for p in result["kept"]] == [
        ("design", "It should look good", "unclear"),
    ]


def test_the_new_phrases_are_found():
    expected = {
        "design": ["look good", "looks good", "look great", "looks great", "look nice",
                   "looks nice", "good looking", "good-looking", "great looking",
                   "great-looking"],
        "done": ["good quality", "great quality"],
    }
    for category, phrases in expected.items():
        for phrase in phrases:
            hits = find_vague_hits(f"I want it to be {phrase} please", "website")
            assert [(h["category"], h["quote"]) for h in hits] == [(category, phrase)], phrase


# ---- exception phrases: a list word is not vague inside them ----

def words(text, project_type="website"):
    return [h["word"] for h in find_vague_hits(text, project_type)]


def test_fast_loading_is_not_vague():
    for text in ("I need a fast-loading website.", "I need a fast loading website.",
                 "FAST-LOADING pages", "a  fast   loading  site"):
        assert words(text) == [], text
        assert not contains_vague_word(text)


def test_quick_check_ins_are_not_vague():
    for text in ("I want quick check-ins every week.", "I want a quick check-in.",
                 "quick check in weekly", "quick check ins weekly"):
        assert words(text) == [], text
        assert not contains_vague_word(text)


def test_clean_code_is_not_vague():
    for text in ("Clean, well-commented code.", "Write clean code.",
                 "clean and well-commented code please"):
        assert words(text, "other") == [], text
        assert not contains_vague_word(text)


def test_the_same_words_elsewhere_stay_vague():
    assert words("I need my website done fast.") == ["fast"]
    assert words("Quick turnaround please.") == ["quick"]
    assert words("Make it clean and modern.") == ["modern", "clean"]
    assert words("I want a quick call.") == ["quick"]
    assert words("ASAP") == ["asap"]
    assert words("as soon as possible") == ["soon"]
    assert contains_vague_word("Make it clean and modern.")


def test_one_place_outside_an_exception_phrase_keeps_the_word_vague():
    assert words("I need a fast-loading site done fast.") == ["fast"]
    assert words("Quick check-ins, and a quick turnaround.") == ["quick"]
    assert words("Clean code, with a clean design.") == ["clean"]
    assert contains_vague_word("I need a fast-loading site done fast.")


def test_an_exception_only_removes_its_own_word():
    assert words("A fast-loading, modern site.") == ["modern"]


def test_a_near_miss_of_the_phrase_is_not_an_exception():
    assert words("a fast-loadings page") == ["fast"]   # "fast-loadings" is not the phrase


# ---- Mobile app and Design lists ----

from points import review
from builders import build_questions


def hit_categories(text, project_type):
    return {h["word"]: h["category"] for h in find_vague_hits(text, project_type)}


def test_a_style_word_goes_to_the_style_decision_on_design_and_mobile_lists():
    assert hit_categories("a modern logo", "design") == {"modern": "design"}
    assert hit_categories("a modern app", "mobile app") == {"modern": "design"}


def test_style_words_still_fall_back_to_scope_on_the_general_list():
    assert hit_categories("a modern logo", "other") == {"modern": "scope"}
    assert hit_categories("a modern logo", None) == {"modern": "scope"}


def test_a_pages_word_follows_the_new_lists():
    assert hit_categories("a basic app", "mobile app") == {"basic": "screens_features"}
    assert hit_categories("a basic logo", "design") == {"basic": "design"}
    assert hit_categories("a basic site", "website") == {"basic": "pages_features"}
    assert hit_categories("a basic thing", "other") == {"basic": "scope"}


def test_a_content_word_goes_to_brand_assets_on_the_design_list_only():
    assert hit_categories("some stuff", "design") == {"stuff": "brand_assets"}
    assert hit_categories("some stuff", "mobile app") == {}       # no decision for it
    assert hit_categories("some stuff", "website") == {"stuff": "content"}
    assert hit_categories("some stuff", "other") == {"stuff": "content"}


def test_deadline_budget_done_and_revisions_words_work_on_the_lists_that_have_them():
    text = "done quickly, cheap, high quality, unlimited changes"
    for project_type in ("website", "mobile app", "design"):
        assert hit_categories(text, project_type) == {
            "quickly": "deadline", "cheap": "budget",
            "high quality": "done", "unlimited": "revisions"}, project_type
    # General has no revisions decision, so that word goes to scope, as before
    assert hit_categories(text, "other") == {
        "quickly": "deadline", "cheap": "budget", "high quality": "done", "unlimited": "scope"}


def test_website_and_general_hits_are_the_same_as_before():
    text = "A basic modern site, done quickly, cheap, with some stuff, high quality, unlimited."
    assert sorted(hit_categories(text, "website").items()) == sorted({
        "basic": "pages_features", "modern": "design", "quickly": "deadline", "cheap": "budget",
        "stuff": "content", "high quality": "done", "unlimited": "revisions"}.items())
    assert set(hit_categories(text, "other").values()) <= {"scope", "deadline", "budget", "content", "done"}


def test_a_modern_logo_gets_the_modern_question_even_when_the_logo_is_confirmed():
    text = "I need a modern logo for my bakery."
    point = {"label": "Logo", "category": "goal", "quote": "logo for my bakery"}
    result = review([point], text, "design")
    questions = {q["key"]: q["text"] for q in build_questions(result, "design")}
    assert questions["design"] == "What do you mean by “modern”? Could you share two designs you like?"
    assert "pages_features" not in questions and "hosting_domain" not in questions
