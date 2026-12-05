from checklists import GENERAL, WEBSITE, category_keys, get_checklist


def test_website_has_nine_decisions_in_order():
    keys = [k for k, _ in get_checklist("website")]
    assert keys == [
        "goal", "pages_features", "content", "design", "deadline",
        "budget", "hosting_domain", "revisions", "done",
    ]


def test_general_has_five_decisions():
    keys = [k for k, _ in get_checklist("logo")]
    assert keys == ["scope", "deadline", "budget", "content", "done"]


def test_non_website_and_unclear_types_use_general_list():
    for t in ("logo", "app", "unclear", "", None, 42):
        assert get_checklist(t) is GENERAL


def test_website_is_not_case_sensitive():
    assert get_checklist("Website") is WEBSITE


def test_category_keys():
    assert "design" in category_keys("website")
    assert "design" not in category_keys("logo")
    assert "scope" in category_keys("logo")
