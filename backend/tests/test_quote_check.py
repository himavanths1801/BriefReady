from quote_check import find_quote, find_quote_span

TEXT = "Need a modern website for my bakery.\nPlease keep it SIMPLE and   clean."


def test_exact_quote_passes_and_returns_passage():
    assert find_quote("my bakery", TEXT) == "my bakery"


def test_different_capitals_pass_and_return_original_casing():
    assert find_quote("keep it simple", TEXT) == "keep it SIMPLE"


def test_extra_spaces_pass():
    assert find_quote("simple and clean", TEXT) == "SIMPLE and   clean"
    assert find_quote("a   modern   website", TEXT) == "a modern website"


def test_line_break_passes():
    assert find_quote("my bakery. Please keep", TEXT) == "my bakery.\nPlease keep"
    assert find_quote("bakery. please", TEXT) == "bakery.\nPlease"


def test_curly_quote_in_quote_matches_straight_in_text():
    assert find_quote("it’s fine", "Yes, it's fine by me") == "it's fine"
    assert find_quote("the “modern” look", 'I want the "modern" look') == 'the "modern" look'


def test_straight_quote_in_quote_matches_curly_in_text():
    assert find_quote("it's fine", "Yes, it’s fine by me") == "it’s fine"
    assert find_quote('"modern"', "I want “modern” now") == "“modern”"


def test_reworded_quote_fails():
    assert find_quote("I need a contemporary website", TEXT) is None
    assert find_quote("modern site", TEXT) is None


def test_extra_word_in_quote_fails():
    # the text has "modern website", the quote adds a word that is not there
    assert find_quote("a very modern website", TEXT) is None


def test_partial_word_match_fails():
    assert find_quote("site", TEXT) is None          # inside "website"
    assert find_quote("moder", TEXT) is None         # cut off
    assert find_quote("web", TEXT) is None


def test_near_match_fails():
    assert find_quote("modern webiste", TEXT) is None   # typo
    assert find_quote("modern, website", TEXT) is None  # extra comma
    assert find_quote("bakery please", TEXT) is None    # the full stop is missing


def test_empty_or_blank_quote_fails():
    assert find_quote("", TEXT) is None
    assert find_quote("   \n ", TEXT) is None


def test_not_a_string_fails():
    assert find_quote(None, TEXT) is None
    assert find_quote("bakery", None) is None


def test_quote_with_leading_and_trailing_spaces_still_passes():
    assert find_quote("  my bakery \n", TEXT) == "my bakery"


def test_first_match_is_returned_when_quote_repeats():
    text = "Fast, please. Really FAST."
    assert find_quote("fast", text) == "Fast"


def test_match_skips_mid_word_hit_and_finds_real_word_later():
    text = "websites are fine, I want a site"
    assert find_quote("site", text) == "site"


def test_placeholders_in_text_can_be_quoted():
    assert find_quote("mail me at [EMAIL_1]", "Please mail me at [EMAIL_1] soon") == "mail me at [EMAIL_1]"


def test_count_quote_counts_whole_word_matches_only():
    from quote_check import count_quote
    assert count_quote("fast", "Fast and  FAST, but not breakfast") == 2
    assert count_quote("fast", "a fast-loading site") == 1
    assert count_quote("site", "a website") == 0
    assert count_quote("", "anything") == 0
    assert count_quote(None, "anything") == 0
    assert count_quote("aa", "aa aa aa") == 3


def test_find_quote_span_gives_the_place_in_the_original_text():
    start, end = find_quote_span("keep it simple", TEXT)
    assert TEXT[start:end] == "keep it SIMPLE"
    assert find_quote_span("no such thing", TEXT) is None
    assert find_quote_span("", TEXT) is None


def test_find_quote_span_agrees_with_find_quote():
    for quote in ("my bakery", "SIMPLE and clean", "bake", "modern website"):
        span = find_quote_span(quote, TEXT)
        passage = find_quote(quote, TEXT)
        assert (span is None) == (passage is None)
        if span:
            assert TEXT[span[0]:span[1]] == passage
