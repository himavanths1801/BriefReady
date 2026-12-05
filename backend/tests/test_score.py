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
