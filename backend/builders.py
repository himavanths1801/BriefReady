"""Builders: turn a review() result into the brief, checklist and questions.

Everything shown comes from two places only: the verified quotes in the
review (Confirmed or Unclear) and the fixed wording in templates.py.
No AI wording, no network.

Each decision is in one of three states:
  confirmed  it has at least one Confirmed point
             (Unclear points on the same decision are ignored)
  unclear    it has Unclear points and no Confirmed point
  missing    it has no points
"""

import commitment
import templates as t
from checklists import get_checklist
from vague_words import find_vague_hits


def _decision_states(review_result, project_type):
    """One entry per decision, in checklist order."""
    kept = review_result.get("kept", [])
    states = []
    for key, name in get_checklist(project_type):
        mine = [p for p in kept if p.get("category") == key]
        confirmed = [p for p in mine if p.get("status") == "confirmed"]
        unclear = [p for p in mine if p.get("status") == "unclear"]
        if confirmed:
            state = "confirmed"
        elif unclear:
            state = "unclear"
        else:
            state = "missing"
        states.append({
            "key": key, "name": name, "state": state,
            "confirmed": confirmed, "unclear": unclear,
        })
    return states


def _vague_words_in(quote, project_type, category=None):
    """The vague words found in one quote, in the order they appear.

    Uses the vague-word helper, so the words are the exact ones in the quote.
    With a category, only the words that belong to that decision are
    returned, so one question does not mix two ideas. If none belong to it
    (the AI filed the point under another decision), all the words are
    returned instead.
    """
    hits = find_vague_hits(quote, project_type)
    if category is not None:
        mine = [h for h in hits if h["category"] == category]
        hits = mine or hits
    words = [h["quote"] for h in hits]
    return sorted(words, key=lambda w: quote.lower().find(w.lower()))


def _quote_words_for(state, project_type):
    """The words to quote in the question for an Unclear decision.

    The matched vague words of this decision from each point's quote. If
    none are found, the whole quote instead.
    """
    shown = []
    seen = set()
    for point in state["unclear"]:
        words = _vague_words_in(point["quote"], project_type, state["key"]) or [point["quote"]]
        for w in words:
            if w.lower() not in seen:
                seen.add(w.lower())
                shown.append(w)
    return shown


def build_brief(review_result, project_type):
    """One entry per decision: {key, name, state, quotes, text}."""
    brief = []
    for s in _decision_states(review_result, project_type):
        tbc = t.TO_BE_CONFIRMED
        if s["state"] == "confirmed":
            quotes = [p["quote"] for p in s["confirmed"]]
            if len(quotes) == 1:
                text = t.BRIEF_CONFIRMED.format(name=s["name"], quote=t.quoted(quotes[0]))
            else:
                lines = [t.BRIEF_CONFIRMED_MANY.format(name=s["name"])]
                lines += [t.BRIEF_QUOTE_LINE.format(quote=t.quoted(q)) for q in quotes]
                text = "\n".join(lines)
        elif s["state"] == "unclear":
            quotes = [p["quote"] for p in s["unclear"]]
            text = t.BRIEF_UNCLEAR.format(
                name=s["name"], quote=t.join_quotes(quotes), tbc=tbc)
        else:
            quotes = []
            text = t.BRIEF_MISSING.format(name=s["name"], tbc=tbc)
        brief.append({
            "key": s["key"], "name": s["name"], "state": s["state"],
            "quotes": quotes, "text": text,
        })
    return brief


def build_checklist(review_result, project_type):
    """Deliverables checklist: {key, name, state, quote, text} per line.

    A Confirmed point is one line with its quote. A decision that is not
    Confirmed is one "To be confirmed" line.
    """
    lines = []
    for s in _decision_states(review_result, project_type):
        if s["state"] == "confirmed":
            for p in s["confirmed"]:
                lines.append({
                    "key": s["key"], "name": s["name"], "state": "confirmed",
                    "quote": p["quote"],
                    "text": t.CHECKLIST_CONFIRMED.format(
                        name=s["name"], quote=t.quoted(p["quote"])),
                })
        else:
            lines.append({
                "key": s["key"], "name": s["name"], "state": "to_be_confirmed",
                "quote": None,
                "text": t.CHECKLIST_OPEN.format(name=s["name"], tbc=t.TO_BE_CONFIRMED),
            })
    return lines


def build_questions(review_result, project_type):
    """The questions for the client: {key, name, kind, text}.

    One per open decision. Confirmed decisions get none, except that a point
    lowered for soft wording is asked about on its own (see commitment.py).
    An empty list means nothing to ask.
    """
    questions = []

    def add(s, kind, text):
        questions.append({"key": s["key"], "name": s["name"], "kind": kind, "text": text})

    for s in _decision_states(review_result, project_type):
        # Points lowered for commitment get their own question, so each
        # point is asked about once. The rest follow the rules above.
        soft = [p for p in s["unclear"] if p.get("lowered") == commitment.SOFT]
        no_amount = [p for p in s["unclear"] if p.get("lowered") == commitment.NO_AMOUNT]
        plain = {**s, "unclear": [p for p in s["unclear"] if not p.get("lowered")]}

        if s["state"] == "unclear":
            if plain["unclear"]:
                words = _quote_words_for(plain, project_type)
                add(s, "unclear",
                    t.question_unclear(project_type, s["key"]).format(
                        quotes=t.join_quotes(words)))
            # An amount is only asked for if no other point settles the decision.
            if no_amount:
                add(s, "unclear", t.QUESTION_NO_AMOUNT.format(
                    quotes=t.join_quotes([p["quote"] for p in no_amount])))
        elif s["state"] == "missing":
            add(s, "missing", t.question_missing(project_type, s["key"]))
        # A soft point is still open, even when another point settles the decision.
        if soft:
            add(s, "unclear", t.QUESTION_SOFT.format(
                quotes=t.join_quotes([p["quote"] for p in soft])))
    return questions


def to_text(brief, checklist, questions):
    """Plain text for the Copy buttons. Returns three separate blocks.

    {"brief": str, "checklist": str, "questions": str}
    No blank lines inside a block.
    """
    brief_block = "\n".join([t.BRIEF_HEADING] + [e["text"] for e in brief])
    checklist_block = "\n".join(
        [t.CHECKLIST_HEADING] + [e["text"] for e in checklist])
    if questions:
        numbered = [f"{i}. {q['text']}" for i, q in enumerate(questions, start=1)]
    else:
        numbered = [t.NO_QUESTIONS]
    questions_block = "\n".join([t.QUESTIONS_HEADING] + numbered)
    return {
        "brief": brief_block,
        "checklist": checklist_block,
        "questions": questions_block,
    }
