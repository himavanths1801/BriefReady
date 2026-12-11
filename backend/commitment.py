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

from quote_check import find_quote

# ---------------------------------------------------------------------------
# SETTINGS I MAY WANT TO TWEAK
# ---------------------------------------------------------------------------
# A quote with one of these words or phrases is not a firm requirement.
SOFT_WORDS = ["ideally", "if possible", "nice to have", "optional", "could add"]

# This category needs an amount (a digit) in its quote to count as decided.
AMOUNT_CATEGORY = "budget"
# ---------------------------------------------------------------------------

SOFT = "soft_wording"      # the reasons a point can be lowered
NO_AMOUNT = "no_amount"


def soft_words_in(quote):
    """The soft words or phrases found in the quote, as listed above.

    A hyphen counts like a space here, so "nice-to-have" is "nice to have".
    This is only for the soft phrases. The quote check itself is unchanged.
    """
    spaced = quote.replace("-", " ")
    return [w for w in SOFT_WORDS if find_quote(w, spaced) is not None]


def lowering_reason(category, quote):
    """Why a Confirmed point should be lowered to Unclear, or None.

    A Budget point with no amount comes first, because asking "is it
    required?" would not give me the amount.
    """
    if category == AMOUNT_CATEGORY and not any(ch.isdigit() for ch in quote):
        return NO_AMOUNT
    if soft_words_in(quote):
        return SOFT
    return None
