"""Link flag: find links in the client's request. Plain code, no AI.

find_link_spans(text) -> [(start, end), ...]   every link, for the privacy filter
find_links(text)      -> [link, ...]           the links to flag (max MAX_LINKS)

BriefReady cannot read what is behind a link. The flag only tells the
freelancer to ask the client for those details. It never changes a point,
a status or the score.
"""

import re

# ---------------------------------------------------------------------------
# SETTINGS (tweak here)
# ---------------------------------------------------------------------------
# How many different links are flagged. Extra links are ignored.
MAX_LINKS = 3
# Punctuation that is cut off the end of a link, for example the full stop in
# "see https://example.com/page." or the bracket in "(https://example.com)".
TRAILING_PUNCTUATION = ".,);!?:]\"'"
# ---------------------------------------------------------------------------

# A link starts with http://, https:// or www. and runs to the next space.
# "http" on its own, or "awww.x", is not a link.
_LINK = re.compile(r"(?<![A-Za-z0-9])(?:https?://|www\.)\S+", re.IGNORECASE)


def find_link_spans(text):
    """Return (start, end) of every link, with trailing punctuation cut off."""
    spans = []
    for m in _LINK.finditer(text):
        end = m.start() + len(m.group().rstrip(TRAILING_PUNCTUATION))
        link = text[m.start():end]
        # "http://" or "www." with nothing after it is not a link
        if re.fullmatch(r"(?:https?://|www\.)", link, re.IGNORECASE):
            continue
        spans.append((m.start(), end))
    return spans


def find_links(text):
    """Return the links to flag: no repeats, in order, at most MAX_LINKS."""
    found = []
    for start, end in find_link_spans(text):
        link = text[start:end]
        if link not in found:
            found.append(link)
    return found[:MAX_LINKS]
