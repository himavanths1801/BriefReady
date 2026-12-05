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
