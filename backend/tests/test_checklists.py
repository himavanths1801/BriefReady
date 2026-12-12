from checklists import (CHECKLISTS, DESIGN, GENERAL, MOBILE_APP, WEBSITE, category_keys,
                        get_checklist, list_name)


def test_website_has_nine_decisions_in_order():
    keys = [k for k, _ in get_checklist("website")]
    assert keys == [
        "goal", "pages_features", "content", "design", "deadline",
        "budget", "hosting_domain", "revisions", "done",
    ]


def test_general_has_five_decisions():
    keys = [k for k, _ in get_checklist("logo")]
    assert keys == ["scope", "deadline", "budget", "content", "done"]


def test_unlisted_and_unclear_types_use_general_list():
    for t in ("logo", "app", "unclear", "other", "", None, 42, ["design"], "websites"):
        assert get_checklist(t) is GENERAL


def test_website_is_not_case_sensitive():
    assert get_checklist("Website") is WEBSITE


def test_category_keys():
    assert "design" in category_keys("website")
    assert "design" not in category_keys("logo")
    assert "design" not in category_keys("other")
    assert "scope" in category_keys("logo")


def test_mobile_app_has_nine_decisions_in_order():
    assert [k for k, _ in get_checklist("mobile app")] == [
        "goal", "platforms", "screens_features", "design", "deadline",
        "budget", "store_accounts", "revisions", "done",
    ]
    assert get_checklist("mobile app") is MOBILE_APP


def test_design_has_eight_decisions_in_order():
    assert [k for k, _ in get_checklist("design")] == [
        "goal", "deliverables", "design", "brand_assets", "deadline",
        "budget", "revisions", "done",
    ]
    assert get_checklist("design") is DESIGN


def test_type_lookup_ignores_capitals_and_spaces():
    assert get_checklist(" Mobile App ") is MOBILE_APP
    assert get_checklist("DESIGN") is DESIGN
    assert list_name("  WEBSITE") == "website"
    assert list_name("Mobile  App") == "general"      # only the exact name counts


def test_only_the_listed_types_have_their_own_list():
    assert set(CHECKLISTS) == {"website", "mobile app", "design", "video", "writing"}
    assert list_name("other") == "general"
    assert list_name(None) == "general"


def test_a_logo_request_is_never_asked_about_pages():
    keys = category_keys("design")
    assert "pages_features" not in keys and "hosting_domain" not in keys


def test_keys_shared_across_lists_keep_the_same_meaning():
    for checklist in (MOBILE_APP, DESIGN):
        keys = {k for k, _ in checklist}
        assert {"goal", "design", "deadline", "budget", "revisions", "done"} <= keys
