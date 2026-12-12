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


# ---- wording per project type ----

from checklists import CHECKLISTS, DESIGN, GENERAL, MOBILE_APP, VIDEO, WEBSITE, WRITING
from templates import question_missing, question_unclear

ALL_LISTS = {"website": WEBSITE, "mobile app": MOBILE_APP, "design": DESIGN,
             "video": VIDEO, "writing": WRITING, "other": GENERAL}


def test_every_decision_of_every_list_has_both_questions():
    for project_type, checklist in ALL_LISTS.items():
        for key, _ in checklist:
            assert question_missing(project_type, key).strip(), (project_type, key)
            assert "{quotes}" in question_unclear(project_type, key), (project_type, key)


def test_type_wording_only_covers_keys_on_that_types_list():
    from templates import QUESTION_MISSING_BY_TYPE, QUESTION_UNCLEAR_BY_TYPE
    for table in (QUESTION_MISSING_BY_TYPE, QUESTION_UNCLEAR_BY_TYPE):
        assert set(table) <= set(CHECKLISTS) - {"website"}
        for project_type, wording in table.items():
            assert set(wording) <= {k for k, _ in ALL_LISTS[project_type]}


def test_new_keys_are_asked_with_their_own_wording():
    # a decision that is on no shared list has no shared wording
    for project_type, key in (("mobile app", "platforms"), ("mobile app", "screens_features"),
                              ("mobile app", "store_accounts"), ("design", "deliverables"),
                              ("design", "brand_assets")):
        assert key not in QUESTION_MISSING and key not in QUESTION_UNCLEAR
        assert question_missing(project_type, key)


def test_website_and_general_wording_is_exactly_the_shared_wording():
    for project_type in ("website", "other", None, "logo", "Website"):
        for key, _ in (WEBSITE if str(project_type).lower() == "website" else GENERAL):
            assert question_missing(project_type, key) == QUESTION_MISSING[key]
            assert question_unclear(project_type, key) == QUESTION_UNCLEAR[key]


def test_mobile_and_design_questions_never_talk_about_websites_or_pages():
    for project_type in ("mobile app", "design"):
        for key, _ in ALL_LISTS[project_type]:
            for text in (question_missing(project_type, key), question_unclear(project_type, key)):
                low = text.lower()
                assert "website" not in low and "sites" not in low, (project_type, key, text)
                assert "pages" not in low and "hosting" not in low and "domain" not in low, text


def test_a_logo_is_asked_about_files_not_pages():
    assert "PNG" in question_missing("design", "deliverables")
    assert "iPhone" in question_missing("mobile app", "platforms")
