"""Points: check the AI's points and work out each one's status.

The AI only proposes points: label, category, quote. Code decides what is
kept, what is Confirmed or Unclear, and what is Missing. The AI never
returns Missing.

Nothing here calls an AI or the network.
"""

import commitment
from checklists import category_keys, get_checklist
from quote_check import find_quote, find_quote_span
from vague_words import find_vague_hits, vague_lowers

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

    A Confirmed point is lowered to Unclear (and gets "lowered": the reason)
    if its quote has soft wording (or soft wording comes just before it), or
    it is a Budget point with no amount.
    See commitment.py. A point that is already Unclear is not touched.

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
        # A vague word lowers the point only if it belongs to the point's own
        # decision (see vague_lowers). Other vague words get their own points
        # in add_vague_points.
        lowers = vague_lowers(point["category"], passage, project_type)
        status = UNCLEAR if lowers else CONFIRMED
        kept_point = {
            "label": point["label"],
            "category": point["category"],
            "quote": passage,
            "status": status,
        }
        # Commitment level: a Confirmed point may be lowered, never raised.
        if status == CONFIRMED:
            start = find_quote_span(point["quote"], text)[0]
            reason = commitment.lowering_reason(
                point["category"], passage, commitment.look_back_text(text, start),
                commitment.in_soft_scope(text, start))
            if reason:
                kept_point["status"] = UNCLEAR
                kept_point["lowered"] = reason
        elif (point["category"] == commitment.REVISIONS_CATEGORY
              and not commitment.has_count_sign(passage)):
            # Already Unclear from a vague word of another decision ("until it
            # looks good"). Open-ended revisions still get the revisions question.
            kept_point["lowered"] = commitment.NO_LIMIT
        kept.append(kept_point)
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

    A hit is skipped only when an Unclear point in the same category
    already exists. That point already covers the hit (a kept quote that
    holds a vague word is always Unclear), so a second point would repeat it.

    A hit whose category differs from the point that holds its words gets
    its own point, so each vague idea has its own question. (For example,
    "look clean and be done quickly" filed under design: "clean" stays
    with design, and "quickly" becomes an Unclear Deadline point.) The
    point's quote is just the hit's words, found in the original text.

    Returns a new list. The kept points are not changed.
    """
    result = list(kept)
    for hit in find_vague_hits(text, project_type):
        # A point lowered for commitment does not cover a vague word: its
        # own words had none, so the hit still needs its own point.
        already = any(
            p["status"] == UNCLEAR and p["category"] == hit["category"]
            and "lowered" not in p
            for p in result
        )
        if already:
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
