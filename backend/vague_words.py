"""Vague words: find them in the pasted text.

A vague word is a word a client uses that can mean many things, like
"modern" or "quickly". Code finds them, not the AI. Each hit is found with
the same quote check as everything else, so it returns the exact words
from the original text.
"""

from checklists import category_keys
from quote_check import count_quote, find_quote

# ---------------------------------------------------------------------------
# SETTINGS I MAY WANT TO TWEAK
# ---------------------------------------------------------------------------
# English only. One word or phrase, and its default category key.
# Every category here is a key on the 9-item website list. The Mobile app
# and Design lists use the same keys where they have them (see
# CATEGORY_ALTERNATIVES below for the rest).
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
    ("engaging", "design"),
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

# Phrases in which a list word is NOT vague (a speed feature, a meeting
# style, code quality). A word is skipped only if EVERY place it occurs in
# the text is inside one of its phrases. One place outside, and it is vague.
# Same matching as the quote check, so a hyphen is not a space, and singular
# and plural need their own entries.
NOT_VAGUE_IN = {
    "fast": ["fast-loading", "fast loading"],
    "quick": ["quick check-in", "quick check-ins", "quick check in", "quick check ins"],
    "clean": ["clean code", "clean, well-commented code", "clean and well-commented code"],
}

# If a word's default category is not on the active checklist (for example
# "modern" is design, but the general list has no design), use this one.
FALLBACK_CATEGORY = "scope"

# Before that fallback, a word whose category is not on the active list tries
# these decisions, in this order. They only exist on the Mobile app, Design,
# Video and Writing lists, so the Website and General lists never use them.
# Style words ("modern", "professional") go to the style or tone decision.
CATEGORY_ALTERNATIVES = {
    "pages_features": ["screens_features", "design", "length_count", "content_type_length"],
    "content": ["brand_assets", "footage_script"],
    "design": ["style", "tone_audience"],
}
# ---------------------------------------------------------------------------


def _is_vague_in(word, text):
    """True if the word occurs in the text somewhere outside its exception phrases."""
    inside = sum(
        count_quote(phrase, text) * count_quote(word, phrase)
        for phrase in NOT_VAGUE_IN.get(word, [])
    )
    return count_quote(word, text) > inside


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
        if quote is None or not _is_vague_in(word, text):
            continue
        if category not in valid:
            for other in CATEGORY_ALTERNATIVES.get(category, []) + [FALLBACK_CATEGORY]:
                if other in valid:
                    category = other
                    break
            else:
                continue
        hits.append({"word": word, "category": category, "quote": quote})
    return hits


def contains_vague_word(quote):
    """True if the quote contains any word or phrase from the vague list."""
    return any(
        find_quote(word, quote) is not None and _is_vague_in(word, quote)
        for word, _ in VAGUE_WORDS
    )
