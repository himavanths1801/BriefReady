"""Commitment level: is a Confirmed point really a firm commitment?

Two plain checks, no AI. Each can only LOWER a point from Confirmed to
Unclear. They never raise a point and never touch one that is already
Unclear or Missing.

  1. Soft wording: the quote says "ideally", "if possible" and so on, so the
     client has not said it is required.
  2. A Budget point with no amount (no digit) is not a decided budget.

Matching uses the same quote check as everywhere (find_quote): capitals
and extra spaces or line breaks are ignored, and a word must be a whole
word, so "optionally" is not "optional".
"""

import re

from quote_check import find_quote

# ---------------------------------------------------------------------------
# SETTINGS I MAY WANT TO TWEAK
# ---------------------------------------------------------------------------
# A quote with one of these words or phrases is not a firm requirement.
SOFT_WORDS = ["ideally", "if possible", "nice to have", "optional", "could add"]

# The soft word can also come just BEFORE the quote ("Nice-to-have: online
# ordering"). Look back at most this many words from the quote's start...
LOOK_BACK_WORDS = 4
# ...and stop at any of these characters. A colon or a dash does not stop it.
LOOK_BACK_STOPS = ".,;!?"

# This category needs an amount (a digit) in its quote to count as decided.
AMOUNT_CATEGORY = "budget"

# A Deadline point needs a sign of a time in its quote to count as decided:
# a digit, or one of these words (whole words, capitals ignored). "timeline"
# alone is not one: the client may be asking me for a timeline.
DEADLINE_CATEGORY = "deadline"
TIME_WORDS = [
    "today", "tomorrow", "tonight", "week", "weeks", "month", "months",
    "day", "days", "hour", "hours",
    "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday",
    "january", "february", "march", "april", "june", "july", "august",
    "september", "october", "november", "december",
]
# A Revisions point needs a clear limit in its quote to count as decided: a
# digit or one of these count words (whole words, capitals ignored). An
# open-ended quote ("until it feels right", "until I'm happy", "as needed",
# "whatever it takes") has none, so it is lowered.
REVISIONS_CATEGORY = "revisions"
COUNT_WORDS = [
    "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",
    "once", "twice", "couple", "unlimited",
]

# Short forms are ordinary words too ("sat", "sun", "mar"), so they count only
# right after one of SHORT_FORM_LEADS ("by Fri", "next Mon"). Next to a number
# ("Jan 20", "Fri 5pm") they already count, because any digit counts.
# "may" is not in either list: "May 20" and "in May 2027" count through their
# digits, and "it may be ready" does not count.
SHORT_FORMS = [
    "jan", "feb", "mar", "apr", "jun", "jul", "aug", "sep", "sept", "oct", "nov", "dec",
    "mon", "tue", "tues", "wed", "thu", "thur", "thurs", "fri", "sat", "sun",
]
SHORT_FORM_LEADS = ["by", "on", "before", "until", "next"]

# Soft wording in a short heading line, or before a colon, also covers the
# bullet lines that follow it. A heading has at most this many words.
HEADING_MAX_WORDS = 8
# A bullet line starts with one of these, or with a number and . ) or ].
SENTENCE_END = re.compile(r"[.!?](?:\s|$)")
BULLET_START = re.compile(r"^\s*(?:\u2022\s*|[-*]\s+|\d+[.)\]]\s+)")
# ---------------------------------------------------------------------------

SOFT = "soft_wording"      # the reasons a point can be lowered
NO_AMOUNT = "no_amount"
NO_TIME = "no_time"
NO_LIMIT = "no_limit"


def soft_words_in(quote):
    """The soft words or phrases found in the quote, as listed above.

    A hyphen counts like a space here, so "nice-to-have" is "nice to have".
    This is only for the soft phrases. The quote check itself is unchanged.
    """
    spaced = quote.replace("-", " ")
    return [w for w in SOFT_WORDS if find_quote(w, spaced) is not None]


def words_just_before(before_text):
    """The last few words before a quote, as one string, for the soft check.

    `before_text` is the text in front of the quote. Only the part after the
    last . , ; ! or ? counts, and only its last LOOK_BACK_WORDS words. A
    hyphen splits words, like a space.
    """
    segment = before_text
    for stop in LOOK_BACK_STOPS:
        segment = segment.rsplit(stop, 1)[-1]
    words = segment.replace("-", " ").split()
    return " ".join(words[-LOOK_BACK_WORDS:])


def has_time_sign(quote):
    """True if the quote has a digit, one of TIME_WORDS, or a short form after a lead word."""
    if any(ch.isdigit() for ch in quote):
        return True
    words = re.findall(r"[a-z]+", quote.lower())
    if any(word in TIME_WORDS for word in words):
        return True
    return any(word in SHORT_FORMS and before in SHORT_FORM_LEADS
               for before, word in zip(words, words[1:]))


def has_count_sign(quote):
    """True if the quote has a digit or one of COUNT_WORDS."""
    if any(ch.isdigit() for ch in quote):
        return True
    return any(word in COUNT_WORDS for word in re.findall(r"[a-z]+", quote.lower()))


def _is_bullet(line):
    return BULLET_START.match(line) is not None


def _soft_before_colon(line):
    """True if the part of the line before its first colon has a soft phrase."""
    return ":" in line and bool(soft_words_in(line.split(":", 1)[0]))


def look_back_text(text, start):
    """The text in front of the quote that the 4-word look-back may read.

    A blank line ends it, and so does the start of the quote's own line when
    that line is a bullet, so a soft word in one bullet or paragraph does not
    reach the next one. Anything else is as before.
    """
    before = text[:start]
    line_start = before.rfind("\n") + 1
    line_end = text.find("\n", start)
    line = text[line_start:] if line_end == -1 else text[line_start:line_end]
    if _is_bullet(line):
        return before[line_start:]
    return re.split(r"\n[ \t]*\n", before)[-1]


def in_soft_scope(text, start):
    """True if the quote that starts at `start` in `text` sits under soft wording.

    Two cases, both limited to what is right there:
      - the quote is after a colon, and the part of its line before that
        colon is soft ("Nice-to-have (tell me what you can add): a blog");
      - the quote is on a bullet line, and the bullets above it, up to the
        first line that is not a bullet, end at a soft heading (a short line
        with no bullet, at most HEADING_MAX_WORDS words) or at a line whose
        part before a colon is soft. A blank line or a non-bullet line ends
        it. A soft phrase in one bullet covers only that bullet.
    """
    lines = text.split("\n")
    offset = 0
    index = 0
    for index, line in enumerate(lines):
        if start <= offset + len(line):
            break
        offset += len(line) + 1
    line = lines[index]
    column = start - offset

    if ":" in line and column > line.index(":") and _soft_before_colon(line):
        # the cover ends at the end of a sentence, like the look-back
        between = line[line.index(":") + 1:column]
        if not SENTENCE_END.search(between):
            return True
    if not _is_bullet(line):
        return False
    above = index - 1
    while above >= 0 and _is_bullet(lines[above]):
        above -= 1
    if above < 0 or not lines[above].strip():
        return False
    head = lines[above]
    if _soft_before_colon(head):
        return True
    return len(head.split()) <= HEADING_MAX_WORDS and bool(soft_words_in(head))


def lowering_reason(category, quote, before_text="", in_soft_heading=False):
    """Why a Confirmed point should be lowered to Unclear, or None.

    A Budget point with no amount comes first, because asking "is it
    required?" would not give me the amount. A Deadline point with no sign
    of a time comes next, and then a Revisions point with no count, for the
    same reason. Soft wording counts if it is
    in the quote, just before it (see words_just_before), or in a heading or
    before a colon that covers it (in_soft_heading, see in_soft_scope).
    """
    if category == AMOUNT_CATEGORY and not any(ch.isdigit() for ch in quote):
        return NO_AMOUNT
    if category == DEADLINE_CATEGORY and not has_time_sign(quote):
        return NO_TIME
    if category == REVISIONS_CATEGORY and not has_count_sign(quote):
        return NO_LIMIT
    if (soft_words_in(quote) or soft_words_in(words_just_before(before_text))
            or in_soft_heading):
        return SOFT
    return None
