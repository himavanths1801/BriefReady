from checklists import get_checklist
from score import clarivue_score, score_colour


def confirmed_for(project_type, count):
    keys = [k for k, _ in get_checklist(project_type)][:count]
    return [
        {"label": k, "category": k, "quote": "q", "status": "confirmed"}
        for k in keys
    ]


def test_nine_item_boundaries():
    colours = [score_colour(n, 9) for n in range(10)]
    assert colours == ["red"] * 4 + ["amber"] * 3 + ["green"] * 3


def test_five_item_boundaries():
    colours = [score_colour(n, 5) for n in range(6)]
    assert colours == ["red"] * 2 + ["amber"] * 2 + ["green"] * 2


def test_score_text_and_colour_for_website():
    result = clarivue_score(confirmed_for("website", 7), "website")
    assert result == {"n": 7, "m": 9, "text": "7 of 9", "colour": "green"}


def test_score_for_other_type_is_out_of_five():
    result = clarivue_score(confirmed_for("logo", 2), "logo")
    assert result == {"n": 2, "m": 5, "text": "2 of 5", "colour": "amber"}


def test_two_confirmed_points_in_one_decision_count_once():
    pts = confirmed_for("website", 1) * 2
    assert clarivue_score(pts, "website")["n"] == 1


def test_unclear_points_do_not_count():
    pts = [{"label": "x", "category": "design", "quote": "q", "status": "unclear"}]
    assert clarivue_score(pts, "website")["n"] == 0


def test_category_not_on_the_active_list_does_not_count():
    pts = [{"label": "x", "category": "design", "quote": "q", "status": "confirmed"}]
    assert clarivue_score(pts, "logo")["n"] == 0


def test_same_input_same_score():
    pts = confirmed_for("website", 4)
    assert clarivue_score(pts, "website") == clarivue_score(pts, "website")


# ---- Mobile app (9 items) and Design (8 items) ----

from checklists import DESIGN, MOBILE_APP


def first_confirmed(checklist, count):
    return [{"category": key, "status": "confirmed"} for key, _ in checklist[:count]]


def test_design_is_scored_out_of_eight():
    result = clarivue_score(first_confirmed(DESIGN, 3), "design")
    assert (result["n"], result["m"], result["text"]) == (3, 8, "3 of 8")


def test_mobile_app_is_scored_out_of_nine():
    result = clarivue_score(first_confirmed(MOBILE_APP, 5), "mobile app")
    assert (result["m"], result["text"]) == (9, "5 of 9")


def test_bands_for_eight_items():
    # 40% and 75% of 8: 0-3 red, 4-5 amber, 6-8 green
    colours = [clarivue_score(first_confirmed(DESIGN, n), "design")["colour"] for n in range(9)]
    assert colours == ["red"] * 4 + ["amber"] * 2 + ["green"] * 3


def test_bands_for_nine_items_on_the_mobile_list_match_website():
    colours = [clarivue_score(first_confirmed(MOBILE_APP, n), "mobile app")["colour"] for n in range(10)]
    assert colours == ["red"] * 4 + ["amber"] * 3 + ["green"] * 3


def test_a_category_from_another_list_does_not_count():
    # pages_features is a website decision, so it does nothing on a design request
    points = [{"category": "pages_features", "status": "confirmed"},
              {"category": "goal", "status": "confirmed"}]
    assert clarivue_score(points, "design")["n"] == 1
    assert clarivue_score(points, "website")["n"] == 2


def test_only_confirmed_points_count_on_the_new_lists():
    points = [{"category": "goal", "status": "unclear"}, {"category": "deadline", "status": "confirmed"}]
    assert clarivue_score(points, "design")["n"] == 1
