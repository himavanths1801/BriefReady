"""Vague words: find them in the pasted text.

A vague word is a word a client uses that can mean many things, like
"modern" or "quickly". Code finds them, not the AI. Each hit is found with
the same quote check as everything else, so it returns the exact words
from the original text.
"""

from checklists import category_keys
from quote_check import find_quote

# ---------------------------------------------------------------------------
# SETTINGS I MAY WANT TO TWEAK
# ---------------------------------------------------------------------------
# English only. One word or phrase, and its default category key.
# Every category here is a key on the 9-item website list.
# A word only matches whole words, so I list each form I want
# ("quick" and "quickly" are two entries).
VAGUE_WORDS = [
    # design
    ("modern", "design"),
    ("clean", "design"),
    ("simple", "design"),
    ("sleek", "design"),
    ("minimal", "design"),
    ("minimalist", "design"),
    ("professional", "design"),
    ("attractive", "design"),
    ("beautiful", "design"),
    ("stylish", "design"),
    ("catchy", "design"),
    ("eye-catching", "design"),
    ("user-friendly", "design"),
    ("easy", "design"),
    ("look good", "design"),
    ("looks good", "design"),
    ("look great", "design"),
    ("looks great", "design"),
    ("look nice", "design"),
    ("looks nice", "design"),
    ("good looking", "design"),
    ("good-looking", "design"),
    ("great looking", "design"),
    ("great-looking", "design"),
    # deadline
    ("quickly", "deadline"),
    ("quick", "deadline"),
    ("fast", "deadline"),
    ("soon", "deadline"),
    ("asap", "deadline"),
    ("urgent", "deadline"),
    ("urgently", "deadline"),
    ("immediately", "deadline"),
    ("right away", "deadline"),
    # budget
    ("cheap", "budget"),
    ("cheaply", "budget"),
    ("affordable", "budget"),
    ("inexpensive", "budget"),
    ("low cost", "budget"),
    ("budget-friendly", "budget"),
    ("reasonable price", "budget"),
    # pages or features
    ("basic", "pages_features"),
    ("a few pages", "pages_features"),
    ("some pages", "pages_features"),
    ("etc", "pages_features"),
    ("and so on", "pages_features"),
    # content
    ("stuff", "content"),
    # what "done" means
    ("high quality", "done"),
    ("good quality", "done"),
    ("great quality", "done"),
    # revisions
    ("unlimited", "revisions"),
]

# If a word's default category is not on the active checklist (for example
# "modern" is design, but the general list has no design), use this one.
FALLBACK_CATEGORY = "scope"
# ---------------------------------------------------------------------------


def find_vague_hits(text, project_type):
    """Find vague words in the pasted text.

    Returns a list of {"word", "category", "quote"}. "quote" is the exact
    words from the original text. A word that is not in the text does not
    appear. Each word is reported once (its first place in the text).
    """
    valid = category_keys(project_type)
    hits = []
    for word, category in VAGUE_WORDS:
        quote = find_quote(word, text)
        if quote is None:
            continue
        if category not in valid:
            category = FALLBACK_CATEGORY
        if category not in valid:
            continue
        hits.append({"word": word, "category": category, "quote": quote})
    return hits


def contains_vague_word(quote):
    """True if the quote contains any word or phrase from the vague list."""
    return any(find_quote(word, quote) is not None for word, _ in VAGUE_WORDS)
