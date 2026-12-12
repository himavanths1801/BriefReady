"""Privacy filter: hide private details before the AI call, restore them after.

hide(text)  -> (filtered_text, mapping)
restore(any_text, mapping) -> any_text with the real values put back

Each hidden item gets its own numbered placeholder, for example
[EMAIL_1], [PHONE_1], [PHONE_2], [CARD_1]. Numbering lets me put the right
original back even if the AI drops or reorders items. The same original
value always gets the same placeholder.

Names are NOT filtered. The page asks users to remove names first.
"""

import re

import links

# ---------------------------------------------------------------------------
# RULES AND PATTERNS (all in this block)
# Order of work: email, labelled account number, international phone (+),
# card, Indian phone, then any other bare number of 10 or more digits.
# A number with a currency next to it, with thousands separators, or inside a
# budget range, is a budget and stays visible. Checked for every number rule below.
# ---------------------------------------------------------------------------

# Rule: a budget range with no currency stays visible, for example
# 60000-70000, 60,000–70,000 or 60000 to 70000.
# It is two numbers of 3 to 7 digits joined by a dash, an en dash or the word "to".
# Without this, 60000-70000 would look like a phone number.
RANGE_MIN_DIGITS, RANGE_MAX_DIGITS = 3, 7
RANGE_DASHES = ["-", "–"]
RANGE_WORD = "to"
# A phone written in two halves with a dash (98765-43210) has the same shape as
# a range. So two 5-digit numbers joined by a dash, where the first starts with
# 6 to 9, only count as a budget range if BOTH end in 0 (60000-70000).
RANGE_PHONE_LOOKALIKE_NEEDS_ROUND_NUMBERS = True

# Rule: emails become [EMAIL_n]
EMAIL = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)+")

# Rule: budget words and symbols. A number next to one of these stays visible.
CURRENCY_SYMBOLS = ["₹", "$", "€", "£"]
CURRENCY_WORDS = ["rs", "inr", "rupees", "rupee", "lakhs", "lakh", "k",
                  "usd", "eur", "gbp", "dollars", "dollar", "euros", "euro"]

# Rule: 9 to 18 digits become [CARD_n] ONLY when one of these words is just
# before the number. A small filler such as "no.", "number" or ":" is allowed
# between the word and the number.
ACCOUNT_WORDS = ["account", "a/c", "acct"]
ACCOUNT_DIGITS_MIN, ACCOUNT_DIGITS_MAX = 9, 18

# What may separate digits inside one phone or card number:
# a space, a dash or an en dash.
SEP = r"[ \-–]"

# Rule: 13 to 19 digits become [CARD_n], alone or in groups of four.
CARD_DIGITS_MIN, CARD_DIGITS_MAX = 13, 19
CARD_ALONE = r"\d{13,19}"
CARD_GROUPS = rf"(?:\d{{4}}{SEP}){{3,4}}\d{{1,4}}"

# Rule: phones become [PHONE_n]
#   - 10 digits starting 6 to 9, optional +91 or 0 in front,
#     separators allowed between digits
#   - a number that starts with + and has 8 to 15 digits
PHONE_PLUS = rf"\+\d(?:{SEP}?\d){{7,14}}"
PHONE_INDIA = rf"(?:\+91{SEP}?|0{SEP}?)?[6-9](?:{SEP}?\d){{9}}"

# Rule: when in doubt, any other bare number of 10 or more digits is hidden.
# 10 to 12 digits become [PHONE_n], longer ones become [CARD_n].
BARE_LONG = r"\d{10,}"
BARE_AS_PHONE_MAX_DIGITS = 12
# ---------------------------------------------------------------------------

_SYMBOLS = "".join(re.escape(s) for s in CURRENCY_SYMBOLS)
_WORDS = "|".join(re.escape(w) for w in CURRENCY_WORDS)
_ACCOUNT = "|".join(re.escape(w) for w in ACCOUNT_WORDS)

# A currency symbol or word right before the number, e.g. "Rs 40000", "₹40,000"
_CURRENCY_BEFORE = re.compile(
    rf"(?:[{_SYMBOLS}]|(?<![A-Za-z])(?:{_WORDS})\.?)\s*$", re.IGNORECASE)
# A currency symbol or word right after the number, e.g. "30000 rupees", "40k"
_CURRENCY_AFTER = re.compile(
    rf"^\s*(?:[{_SYMBOLS}]|(?:{_WORDS})(?![A-Za-z]))", re.IGNORECASE)

# A number: with thousands separators (30,000 or 1,00,000) or plain digits.
_NUM = r"(?:\d{1,3}(?:,\d{2,3})+|\d+)"
_DASHES = "".join(re.escape(d) for d in RANGE_DASHES)
_BUDGET_RANGE = re.compile(
    rf"(?<!\d)(?<!\d,)(?P<a>{_NUM})"
    rf"(?:(?P<dash>\s*[{_DASHES}]\s*)|\s+{re.escape(RANGE_WORD)}\s+)"
    rf"(?P<b>{_NUM})(?!\d)(?!,\d)",
    re.IGNORECASE)
# a country code right before, like "+91 ", means this is a phone number
_PHONE_PREFIX_BEFORE = re.compile(r"\+\d{1,3}[ \-]?$")

_ACCOUNT_NUMBER = re.compile(
    rf"(?<![A-Za-z])(?:{_ACCOUNT})(?![A-Za-z])\.?\s*"
    rf"(?:(?:no|num|number)\b\.?|#)?\s*[:\-]?\s*"
    rf"(?P<num>(?<!\d)\d(?:{SEP}?\d){{{ACCOUNT_DIGITS_MIN - 1},{ACCOUNT_DIGITS_MAX - 1}}}(?!\d))",
    re.IGNORECASE)

_CARD = re.compile(rf"(?<!\d)(?:{CARD_GROUPS}|{CARD_ALONE})(?!\d)")
_PHONE_PLUS = re.compile(rf"(?<![\d+])(?:{PHONE_PLUS})(?!\d)")
_PHONE_INDIA = re.compile(rf"(?<![\d+])(?:{PHONE_INDIA})(?!\d)")
_BARE_LONG = re.compile(rf"(?<!\d)(?:{BARE_LONG})(?!\d)")

_PLACEHOLDER = re.compile(r"\[(?:EMAIL|PHONE|CARD)_\d+\]")


def _digit_count(s):
    return sum(ch.isdigit() for ch in s)


def _find_budget_ranges(text):
    """Return (start, end) of every budget range, so those stay visible."""
    ranges = []
    for m in _BUDGET_RANGE.finditer(text):
        a = m.group("a").replace(",", "")
        b = m.group("b").replace(",", "")
        if not all(RANGE_MIN_DIGITS <= len(n) <= RANGE_MAX_DIGITS for n in (a, b)):
            continue
        if _PHONE_PREFIX_BEFORE.search(text[:m.start()]):
            continue
        looks_like_phone = (m.group("dash") is not None and len(a) == 5
                            and len(b) == 5 and a[0] in "6789")
        if (RANGE_PHONE_LOOKALIKE_NEEDS_ROUND_NUMBERS and looks_like_phone
                and not (a.endswith("0") and b.endswith("0"))):
            continue
        ranges.append((m.start(), m.end()))
    return ranges


def _looks_like_budget(text, start, end):
    """True if the number at text[start:end] is a budget, so it stays visible."""
    if _CURRENCY_BEFORE.search(text[:start]) or _CURRENCY_AFTER.search(text[end:]):
        return True
    # thousands separators: a comma touching a digit, e.g. 30,000 or 1,00,000
    if start >= 2 and text[start - 1] == "," and text[start - 2].isdigit():
        return True
    if end + 1 < len(text) and text[end] == "," and text[end + 1].isdigit():
        return True
    return False


def _find_hidden_spans(text):
    """Return a list of (start, end, kind) for everything to hide."""
    spans = []
    ranges = _find_budget_ranges(text)
    # Digits inside a link are part of the link, not a phone or card number.
    # Emails are still hidden everywhere.
    link_spans = links.find_link_spans(text)

    def free(start, end):
        return all(end <= s or start >= e for s, e, _ in spans)

    def add(start, end, kind, check_budget=True, respect_ranges=False):
        if not free(start, end):
            return
        if kind != "EMAIL" and any(start < l_end and end > l_start
                                   for l_start, l_end in link_spans):
            return
        if check_budget:
            if _looks_like_budget(text, start, end):
                return
            # Ranges only protect the loose rules (Indian phone, bare number).
            # Cards and + numbers have clear digit counts, so a card written as
            # 4111-1111-1111-1111 is never mistaken for a range.
            if respect_ranges and any(start < r_end and end > r_start
                                      for r_start, r_end in ranges):
                return
        spans.append((start, end, kind))

    for m in EMAIL.finditer(text):
        add(m.start(), m.end(), "EMAIL", check_budget=False)

    for m in _ACCOUNT_NUMBER.finditer(text):
        n = _digit_count(m.group("num"))
        if ACCOUNT_DIGITS_MIN <= n <= ACCOUNT_DIGITS_MAX:
            add(m.start("num"), m.end("num"), "CARD")

    # A number that starts with + is a phone, so this runs before the card rule.
    for m in _PHONE_PLUS.finditer(text):
        add(m.start(), m.end(), "PHONE")

    for m in _CARD.finditer(text):
        if CARD_DIGITS_MIN <= _digit_count(m.group()) <= CARD_DIGITS_MAX:
            add(m.start(), m.end(), "CARD")

    for m in _PHONE_INDIA.finditer(text):
        add(m.start(), m.end(), "PHONE", respect_ranges=True)

    for m in _BARE_LONG.finditer(text):
        small = len(m.group()) <= BARE_AS_PHONE_MAX_DIGITS
        add(m.start(), m.end(), "PHONE" if small else "CARD", respect_ranges=True)

    return sorted(spans)


def hide(text):
    """Hide private details. Return (filtered_text, mapping).

    mapping looks like {"[PHONE_1]": "9876543210", ...}.
    """
    spans = _find_hidden_spans(text)

    mapping = {}
    placeholder_for = {}  # (kind, original) -> placeholder, so repeats match
    counters = {}
    pieces = []
    last = 0
    for start, end, kind in spans:
        original = text[start:end]
        key = (kind, original)
        if key not in placeholder_for:
            counters[kind] = counters.get(kind, 0) + 1
            placeholder = f"[{kind}_{counters[kind]}]"
            placeholder_for[key] = placeholder
            mapping[placeholder] = original
        pieces.append(text[last:start])
        pieces.append(placeholder_for[key])
        last = end
    pieces.append(text[last:])
    return "".join(pieces), mapping


def restore(text, mapping):
    """Put the real values back into any string that has placeholders."""
    return _PLACEHOLDER.sub(lambda m: mapping.get(m.group(), m.group()), text)
