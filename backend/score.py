"""Clarivue Score: how many decisions are Confirmed.

Counted by code, never by the AI. Only Confirmed points count. The same
request always gets the same score.
"""

from checklists import get_checklist

# ---------------------------------------------------------------------------
# SETTINGS I MAY WANT TO TWEAK
# ---------------------------------------------------------------------------
# Fractions of the list size.
#   below RED_BELOW             -> red
#   RED_BELOW up to GREEN_FROM  -> amber
#   GREEN_FROM or more          -> green
# 9 items: 0-3 red, 4-6 amber, 7-9 green.
# 5 items: 0-1 red, 2-3 amber, 4-5 green.
RED_BELOW = 0.40
GREEN_FROM = 0.75
# ---------------------------------------------------------------------------


def score_colour(n, m):
    """Return "red", "amber" or "green" for n confirmed out of m."""
    if m <= 0:
        return "red"
    fraction = n / m
    if fraction < RED_BELOW:
        return "red"
    if fraction < GREEN_FROM:
        return "amber"
    return "green"


def clarivue_score(points, project_type):
    """Return {"n", "m", "text", "colour"}.

    n is the number of decisions with at least one Confirmed point.
    m is the size of the list for this project type.
    """
    keys = {key for key, _ in get_checklist(project_type)}
    confirmed = {
        p["category"]
        for p in points
        if p.get("status") == "confirmed" and p.get("category") in keys
    }
    n = len(confirmed)
    m = len(keys)
    return {"n": n, "m": m, "text": f"{n} of {m}", "colour": score_colour(n, m)}
