"""Points: check the AI's points and work out each one's status.

The AI only proposes points: label, category, quote. Code decides what is
kept, what is Confirmed or Unclear, and what is Missing. The AI never
returns Missing.

Nothing here calls an AI or the network.
"""

from checklists import category_keys, get_checklist
from quote_check import find_quote
from vague_words import contains_vague_word, find_vague_hits

# ---------------------------------------------------------------------------
# SETTINGS I MAY WANT TO TWEAK
# ---------------------------------------------------------------------------
# A quote shorter than this many characters is dropped.
MIN_QUOTE_CHARS = 3

# These characters are cut off the END of a verified quote before it is shown.
# Leading and inner punctuation stay as they are.
TRAILING_TRIM = ".,;:!? \t\r\n"
# ---------------------------------------------------------------------------

CONFIRMED = "confirmed"
UNCLEAR = "unclear"


def verify_points(points, text, project_type):
    """Check each AI point. Return (kept, dropped).

    A point is kept only if:
      - it has a label, category and quote, all text
      - its category is on the checklist for this project type
      - its quote is long enough (MIN_QUOTE_CHARS)
      - its quote passes the quote check against `text`

    A kept point is {"label", "category", "quote", "status"}. The quote is
    the exact passage from the original text, with trailing punctuation
    cut off (TRAILING_TRIM). The status is Confirmed, unless the quote
    contains a vague-list word, then it is Unclear.

    A dropped point is {"point": <the original>, "reason": <why>}.
    """
    valid = category_keys(project_type)
    kept = []
    dropped = []

    for point in points:
        reason, passage = _check_point(point, text, valid)
        if reason:
            dropped.append({"point": point, "reason": reason})
            continue
        status = UNCLEAR if contains_vague_word(passage) else CONFIRMED
        kept.append({
            "label": point["label"],
            "category": point["category"],
            "quote": passage,
            "status": status,
        })
    return kept, dropped


def _check_point(point, text, valid):
    """Return (reason, passage).

    If the point must be dropped, reason says why and passage is None.
    If it is fine, reason is None and passage is the exact original text,
    without trailing punctuation.
    """
    if not isinstance(point, dict):
        return "bad point", None
    for field in ("label", "category", "quote"):
        if not isinstance(point.get(field), str):
            return "bad point", None
    if point["category"] not in valid:
        return "category not in checklist", None
    if len(point["quote"].strip()) < MIN_QUOTE_CHARS:
        return "quote too short", None
    passage = find_quote(point["quote"], text)
    if passage is None:
        return "quote not found", None
    # The trimmed text is the start of a passage that really is in the text,
    # so it still matches. Placeholders like [EMAIL_1] end in "]", so they
    # are never cut. The length check above ran on the quote as found.
    passage = passage.rstrip(TRAILING_TRIM)
    if not passage:
        return "quote too short", None  # it was only punctuation
    return None, passage


def add_vague_points(kept, text, project_type):
    """Add an Unclear point for each vague-word hit.

    A hit is skipped in two cases:
      - an Unclear point in the same category already exists
      - the hit's words lie inside the quote of a point that is already
        kept, in any category. That point already covers the sentence, and
        a second point for the same words would only repeat it. (For
        example, the point "Keep it cheap and simple" already covers the
        vague word "cheap".)

    Returns a new list. The kept points are not changed.
    """
    result = list(kept)
    for hit in find_vague_hits(text, project_type):
        already = any(
            p["status"] == UNCLEAR and p["category"] == hit["category"]
            for p in result
        )
        # Same quote check as everywhere else, run inside the kept quote.
        inside_a_quote = any(
            find_quote(hit["quote"], p["quote"]) is not None for p in result
        )
        if already or inside_a_quote:
            continue
        result.append({
            "label": hit["word"],
            "category": hit["category"],
            "quote": hit["quote"],
            "status": UNCLEAR,
        })
    return result


def find_missing(points, project_type):
    """Return the decisions with no Confirmed or Unclear point.

    Each one is {"key", "name"}, in checklist order. Missing is a list of
    decisions, not points, because there is no quote for it.
    """
    covered = {p["category"] for p in points}
    return [
        {"key": key, "name": name}
        for key, name in get_checklist(project_type)
        if key not in covered
    ]


def review(points, text, project_type):
    """Run all the steps. Return {"kept", "dropped", "missing"}.

    "kept" includes the Unclear points added from vague-word hits.
    """
    kept, dropped = verify_points(points, text, project_type)
    kept = add_vague_points(kept, text, project_type)
    missing = find_missing(kept, project_type)
    return {"kept": kept, "dropped": dropped, "missing": missing}
