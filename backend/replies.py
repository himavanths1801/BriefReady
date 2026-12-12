"""Briefback, part 1: rebuild the earlier points from their own source texts.

The server keeps nothing between requests. For a reply, the page sends back
the earlier texts and the earlier points. This code does not trust those
points. Each one is checked again, by code, against the text it came from:
source 0 is the first request, source 1 is the first reply, and so on.
Status, Commitment level and vague-word points are worked out again by the
same code as for the first request. A point that fails is dropped. No AI.

Nothing here calls an AI or the network.
"""

import points as points_module
from checklists import get_checklist

SOURCE = "source"


def _split_by_source(carried, source_count):
    """Group the carried points by source. Return (groups, bad).

    groups[i] holds {label, category, quote} for source i, in order.
    bad counts points that cannot be used: not an object, or a source that
    is not a whole number inside the range. A point with no source belongs
    to source 0 (the first request).
    """
    groups = [[] for _ in range(source_count)]
    bad = 0
    for item in carried:
        if not isinstance(item, dict):
            bad += 1
            continue
        source = item.get(SOURCE, 0)
        if isinstance(source, bool) or not isinstance(source, int) or not 0 <= source < source_count:
            bad += 1
            continue
        groups[source].append({
            "label": item.get("label"),
            "category": item.get("category"),
            "quote": item.get("quote"),
        })
    return groups, bad


def rebuild_earlier(texts, carried, project_type):
    """Check the earlier points again. Return (kept, dropped_count).

    texts: the earlier raw texts, the first request first.
    carried: the earlier points the page sent back.
    Each kept point is {label, category, quote, status, source}, plus
    "lowered" where Commitment level applies. They come in source order.
    """
    groups, dropped = _split_by_source(carried, len(texts))
    rebuilt = []
    for source, (text, group) in enumerate(zip(texts, groups)):
        kept, bad = points_module.verify_points(group, text, project_type)
        dropped += len(bad)
        # A vague word is covered by an Unclear point of the same category
        # from ANY earlier source, as it was when the reply was first added.
        # Without this, a word skipped then would come back at every rebuild.
        before = rebuilt + kept
        with_vague = points_module.add_vague_points(before, text, project_type)
        for point in kept + with_vague[len(before):]:
            rebuilt.append({**point, SOURCE: source})
    return rebuilt, dropped


def open_decisions(kept, project_type):
    """The decisions with no Confirmed point: [{key, name}], in checklist order.

    A decision is open when it is Unclear or Missing. This is the same rule
    the score uses to count a decision as settled.
    """
    settled = {p["category"] for p in kept if p.get("status") == points_module.CONFIRMED}
    return [
        {"key": key, "name": name}
        for key, name in get_checklist(project_type)
        if key not in settled
    ]
