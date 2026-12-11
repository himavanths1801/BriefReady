import pytest

from commitment import NO_AMOUNT, SOFT, SOFT_WORDS, lowering_reason, soft_words_in


# ---- soft words ----

@pytest.mark.parametrize("word", SOFT_WORDS)
def test_each_soft_word_is_found_in_any_case_and_inside_a_sentence(word):
    for form in (word, word.upper(), word.title(), word.swapcase()):
        assert soft_words_in(form) == [word]
        assert lowering_reason("pages_features", f"I want a blog, {form} with comments") == SOFT
        assert lowering_reason("pages_features", f"{form.capitalize()} a blog") == SOFT


def test_extra_spaces_and_line_breaks_inside_a_phrase_are_ignored():
    for quote in ("a blog if  possible", "a blog if\npossible", "a blog IF \r\n\t possible",
                  "a blog nice   to\nhave", "could\nadd a blog"):
        assert lowering_reason("pages_features", quote) == SOFT, quote


@pytest.mark.parametrize("quote", [
    "optionally a blog",          # not on the list
    "an optionally paid plan",
    "ideal for a bakery",         # "ideal" is not "ideally"
    "an ideal layout",
    "nice to haves",              # not the whole phrase
    "if it is possible",          # not the phrase
    "I could address it",         # "could add" is not "could address"
    "a blog, optionality",
    "a menu page and a contact form",
])
def test_near_misses_do_not_trigger(quote):
    assert soft_words_in(quote) == []
    assert lowering_reason("pages_features", quote) is None


# ---- budget amounts ----

@pytest.mark.parametrize("quote", [
    "Budget is around Rs 40,000", "40k", "about 40K", "30-50k", "Rs. 5000",
    "under $500", "INR 1.5 lakh", "budget 2 lakh", "around ₹30,000",
])
def test_a_budget_with_an_amount_is_not_lowered(quote):
    assert lowering_reason("budget", quote) is None


@pytest.mark.parametrize("quote", [
    "Budget is flexible", "not much money", "a small budget", "reasonable", "forty thousand",
])
def test_a_budget_without_an_amount_is_lowered(quote):
    assert lowering_reason("budget", quote) == NO_AMOUNT


def test_a_non_budget_point_with_a_number_is_unchanged():
    assert lowering_reason("pages_features", "five pages and a blog") is None
    assert lowering_reason("deadline", "by 15 January") is None
    assert lowering_reason("goal", "a site for 2 shops") is None


def test_a_non_budget_point_without_a_number_is_unchanged():
    assert lowering_reason("pages_features", "a menu page") is None
    assert lowering_reason("content", "I will send the photos") is None


def test_budget_without_an_amount_is_asked_for_the_amount_even_if_it_is_also_soft():
    assert lowering_reason("budget", "ideally a low budget") == NO_AMOUNT
    assert lowering_reason("budget", "ideally Rs 40,000") == SOFT


# ---- hyphens count like spaces in soft phrases ----

@pytest.mark.parametrize("quote", [
    "online ordering, nice-to-have", "Nice-To-Have: online ordering", "NICE-TO-HAVE",
    "a blog if-possible", "a nice - to - have blog",
])
def test_hyphens_count_like_spaces(quote):
    assert soft_words_in(quote) == (["if possible"] if "possible" in quote else ["nice to have"])
    assert lowering_reason("pages_features", quote) == SOFT


@pytest.mark.parametrize("quote", [
    "nice-to-haves", "a nicer-to-have blog", "nice-to-has", "ideal-ly", "non-optionally",
])
def test_a_hyphenated_near_miss_still_does_not_trigger(quote):
    assert soft_words_in(quote) == []
    assert lowering_reason("pages_features", quote) is None


def test_the_hyphen_rule_does_not_add_words_to_the_list():
    assert SOFT_WORDS == ["ideally", "if possible", "nice to have", "optional", "could add"]


# ---- soft wording just BEFORE the quote ----

from commitment import words_just_before


def reason(quote, before, category="pages_features"):
    return lowering_reason(category, quote, before)


def test_a_soft_word_just_before_the_quote_lowers_it():
    assert reason("online ordering", "Nice-to-have: ") == SOFT
    assert reason("a blog", "Ideally ") == SOFT
    assert reason("a blog", "I want a site. Ideally ") == SOFT


@pytest.mark.parametrize("before", [
    "Nice-to-have: ", "Nice-To-Have: ", "NICE-TO-HAVE - ", "nice to have: ", "NICE   TO\nHAVE: ",
    "IDEALLY ", "ideally ", "Ideally - ", "If-possible ", "if possible: ", "OPTIONAL: ", "Could add ",
])
def test_before_check_handles_hyphens_capitals_colon_and_dash(before):
    assert reason("online ordering", before) == SOFT


@pytest.mark.parametrize("before", [
    "Ideally, ", "Ideally. ", "Ideally; ", "Ideally! ", "Ideally? ",
    "Ideally, I want it. ", "if possible, then ",
])
def test_a_comma_full_stop_semicolon_or_mark_stops_the_look_back(before):
    assert reason("a blog", before) is None


def test_the_look_back_is_at_most_four_words():
    assert reason("a blog", "Ideally one two three ") == SOFT          # 4 words back
    assert reason("a blog", "Ideally one two three four ") is None     # soft word is 5 words back
    assert words_just_before("a b c d e f ") == "c d e f"


def test_a_near_miss_before_the_quote_does_not_trigger():
    for before in ("Optionally ", "Ideal ", "Nice-to-haves ", "Optionality ", "Ideal-ly "):
        assert reason("a blog", before) is None, before


def test_nothing_before_the_quote_changes_nothing():
    assert reason("a blog", "") is None
    assert reason("a blog", "I need ") is None


def test_budget_rule_still_comes_first_with_text_before():
    assert reason("flexible budget", "Ideally ", "budget") == NO_AMOUNT
    assert reason("Rs 40,000", "Ideally ", "budget") == SOFT
