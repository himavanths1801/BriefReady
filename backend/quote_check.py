"""Quote check: is this quote really in the pasted text?

The AI is never trusted to quote correctly. This code checks every quote.

A quote passes only if it appears in the text after BOTH texts are tidied
in exactly the same small ways:
  1. extra spaces, tabs and line breaks become one single space
  2. capitals become lowercase
  3. curly quotes and apostrophes become straight ones
Nothing else is changed. No near matches, no fuzzy matching.
"""

# ---------------------------------------------------------------------------
# SETTINGS I MAY WANT TO TWEAK
# ---------------------------------------------------------------------------
# Curly quotes and apostrophes that count as the straight ones.
CURLY_TO_STRAIGHT = {
    "‘": "'",   # left single quote
    "’": "'",   # right single quote / apostrophe
    "“": '"',   # left double quote
    "”": '"',   # right double quote
}

# True: a quote must start and end at the edge of a word.
# This stops "site" from passing inside "website".
REQUIRE_WORD_EDGES = True
# ---------------------------------------------------------------------------


def _tidy(text):
    """Tidy a text. Return (tidy_text, positions).

    positions[i] is where tidy_text[i] came from in the original text.
    I need it to hand back the exact passage from the original.
    """
    chars = []
    positions = []
    in_space_run = False
    for i, ch in enumerate(text):
        if ch.isspace():
            if not in_space_run:
                chars.append(" ")
                positions.append(i)
                in_space_run = True
            continue
        in_space_run = False
        ch = CURLY_TO_STRAIGHT.get(ch, ch)
        for small in ch.lower():  # a few letters become two characters
            chars.append(small)
            positions.append(i)
    return "".join(chars), positions


def _at_word_edge(tidy_text, start, end):
    """True if the match does not begin or end in the middle of a word."""
    if tidy_text[start].isalnum() and start > 0 and tidy_text[start - 1].isalnum():
        return False
    if tidy_text[end - 1].isalnum() and end < len(tidy_text) and tidy_text[end].isalnum():
        return False
    return True


def find_quote_span(quote, text):
    """Where the quote is in `text`: (start, end) in the original text, or None.

    The same search as find_quote. If the quote is found more than once, the
    first place is returned.
    """
    if not isinstance(quote, str) or not isinstance(text, str):
        return None

    tidy_quote, _ = _tidy(quote)
    tidy_quote = tidy_quote.strip()
    if not tidy_quote:
        return None

    tidy_text, positions = _tidy(text)

    start = tidy_text.find(tidy_quote)
    while start != -1:
        end = start + len(tidy_quote)
        if not REQUIRE_WORD_EDGES or _at_word_edge(tidy_text, start, end):
            return positions[start], positions[end - 1] + 1
        start = tidy_text.find(tidy_quote, start + 1)
    return None


def find_quote(quote, text):
    """Return the exact passage of `text` that matches `quote`, or None.

    The returned passage is copied from the original text, with its own
    spacing and capitals. If the quote is found more than once, the first
    one is returned. If it is not found, or the quote is empty, None.
    """
    span = find_quote_span(quote, text)
    return None if span is None else text[span[0]:span[1]]


def count_quote(quote, text):
    """How many times the quote occurs in the text, under the same rules.

    Same tidying and word edges as find_quote. Matches do not overlap.
    A quote that is empty or not text counts as 0.
    """
    if not isinstance(quote, str) or not isinstance(text, str):
        return 0
    tidy_quote, _ = _tidy(quote)
    tidy_quote = tidy_quote.strip()
    if not tidy_quote:
        return 0
    tidy_text, _ = _tidy(text)
    count = 0
    start = tidy_text.find(tidy_quote)
    while start != -1:
        end = start + len(tidy_quote)
        if not REQUIRE_WORD_EDGES or _at_word_edge(tidy_text, start, end):
            count += 1
            start = tidy_text.find(tidy_quote, end)
        else:
            start = tidy_text.find(tidy_quote, start + 1)
    return count
