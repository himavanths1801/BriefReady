from checklists import GENERAL, WEBSITE
from templates import (
    QUESTION_MISSING,
    QUESTION_UNCLEAR,
    join_quotes,
    quoted,
)

ALL_KEYS = {k for k, _ in WEBSITE} | {k for k, _ in GENERAL}


def test_every_decision_key_has_both_templates():
    assert set(QUESTION_MISSING) == ALL_KEYS
    assert set(QUESTION_UNCLEAR) == ALL_KEYS


def test_unclear_templates_have_the_quotes_slot():
    for text in QUESTION_UNCLEAR.values():
        assert "{quotes}" in text


def test_quoted_uses_curly_marks():
    assert quoted("modern") == "“modern”"


def test_join_quotes():
    assert join_quotes(["a"]) == "“a”"
    assert join_quotes(["a", "b"]) == "“a” and “b”"
    assert join_quotes(["a", "b", "c"]) == "“a”, “b” and “c”"
