from points import review
from replies import open_decisions, rebuild_earlier
from score import clarivue_score

REQUEST = "Build a modern website quickly"
REPLY = "5 pages: home, about, services, contact, blog. Need it by 15 Jan."


def p(label, category, quote, source=0):
    return {"label": label, "category": category, "quote": quote, "source": source}


def first_result():
    """What the first analysis would send back for REQUEST."""
    kept = review([], REQUEST, "website")["kept"]
    return [{**k, "source": 0} for k in kept]


def keys(points, status):
    return sorted(x["category"] for x in points if x["status"] == status)


def test_the_first_analysis_comes_back_the_same():
    carried = first_result()
    rebuilt, dropped = rebuild_earlier([REQUEST], carried, "website")
    assert dropped == 0
    assert rebuilt == carried


def test_a_point_with_no_source_belongs_to_the_first_request():
    carried = [{"label": "Look", "category": "design", "quote": "modern"}]
    rebuilt, _ = rebuild_earlier([REQUEST], carried, "website")
    assert [(x["category"], x["source"]) for x in rebuilt if x["quote"] == "modern"] == [("design", 0)]


def test_each_point_is_checked_against_its_own_source():
    texts = [REQUEST, REPLY]
    carried = first_result() + [p("Pages", "pages_features", "5 pages: home, about, services, contact, blog", 1)]
    rebuilt, dropped = rebuild_earlier(texts, carried, "website")
    assert dropped == 0
    pages = [x for x in rebuilt if x["category"] == "pages_features"]
    assert pages[0]["status"] == "confirmed" and pages[0]["source"] == 1


def test_a_quote_from_the_wrong_source_is_dropped():
    texts = [REQUEST, REPLY]
    # "5 pages" is in the reply (source 1), not in the request (source 0)
    carried = [p("Pages", "pages_features", "5 pages", 0)]
    rebuilt, dropped = rebuild_earlier(texts, carried, "website")
    assert [x for x in rebuilt if x["category"] == "pages_features"] == []
    assert dropped == 1


def test_an_edited_quote_is_dropped():
    carried = [p("Look", "design", "a contemporary website")]
    rebuilt, dropped = rebuild_earlier([REQUEST], carried, "website")
    assert dropped == 1
    assert [x["quote"] for x in rebuilt] == ["modern", "quickly"]  # only the vague-word points


def test_a_forged_status_is_ignored_and_worked_out_again():
    carried = [{**p("Look", "design", "modern"), "status": "confirmed"}]
    rebuilt, _ = rebuild_earlier([REQUEST], carried, "website")
    design = [x for x in rebuilt if x["category"] == "design"]
    assert design[0]["status"] == "unclear"  # "modern" is on the vague-word list


def test_a_forged_lowered_flag_is_ignored():
    carried = [{**p("Money", "budget", "Rs 40,000"), "lowered": "no_amount"}]
    text = "My budget is Rs 40,000"
    rebuilt, _ = rebuild_earlier([text], carried, "website")
    budget = [x for x in rebuilt if x["category"] == "budget"][0]
    assert budget["status"] == "confirmed" and "lowered" not in budget


def test_a_category_not_on_the_list_is_dropped():
    carried = [p("Look", "design", "modern"), p("Fake", "not_a_key", "modern")]
    rebuilt, dropped = rebuild_earlier([REQUEST], carried, "website")
    assert dropped == 1
    assert all(x["category"] != "not_a_key" for x in rebuilt)


def test_a_bad_source_or_a_bad_point_is_dropped():
    carried = [
        p("A", "design", "modern", source=3),       # no such source
        p("B", "design", "modern", source=-1),
        p("C", "design", "modern", source="0"),
        p("D", "design", "modern", source=True),
        "not a point",
        {"label": 1, "category": "design", "quote": "modern", "source": 0},
    ]
    rebuilt, dropped = rebuild_earlier([REQUEST], carried, "website")
    assert dropped == 6
    assert [x["quote"] for x in rebuilt] == ["modern", "quickly"]  # only the vague-word points


def test_the_vague_points_are_not_doubled():
    carried = first_result()
    once, _ = rebuild_earlier([REQUEST], carried, "website")
    again, _ = rebuild_earlier([REQUEST], once, "website")
    assert once == again


def test_points_come_in_source_order():
    texts = [REQUEST, REPLY]
    carried = [
        p("Pages", "pages_features", "5 pages", 1),
        p("Look", "design", "modern", 0),
    ]
    rebuilt, _ = rebuild_earlier(texts, carried, "website")
    assert [x["source"] for x in rebuilt] == sorted(x["source"] for x in rebuilt)


def test_open_decisions_are_the_ones_with_no_confirmed_point():
    rebuilt, _ = rebuild_earlier([REQUEST], first_result(), "website")
    names = [d["key"] for d in open_decisions(rebuilt, "website")]
    assert names == ["goal", "pages_features", "content", "design", "deadline",
                     "budget", "hosting_domain", "revisions", "done"]  # nothing is settled yet


def test_a_decision_with_a_confirmed_and_an_unclear_point_is_not_open():
    kept = [
        {"label": "a", "category": "deadline", "quote": "by 15 Jan", "status": "confirmed", "source": 1},
        {"label": "quickly", "category": "deadline", "quote": "quickly", "status": "unclear", "source": 0},
    ]
    assert "deadline" not in [d["key"] for d in open_decisions(kept, "website")]


def test_open_decisions_follow_the_score_rule():
    texts = [REQUEST, REPLY]
    carried = first_result() + [p("Pages", "pages_features", "5 pages: home, about, services, contact, blog", 1)]
    rebuilt, _ = rebuild_earlier(texts, carried, "website")
    n = clarivue_score(rebuilt, "website")["n"]
    assert 9 - len(open_decisions(rebuilt, "website")) == n


def test_the_general_list_is_used_for_an_unknown_type():
    rebuilt, _ = rebuild_earlier([REQUEST], [], "something odd")
    assert [d["key"] for d in open_decisions(rebuilt, "something odd")] == [
        "scope", "deadline", "budget", "content", "done"]


def test_a_vague_word_covered_by_an_earlier_source_is_not_added_when_rebuilding():
    # "quickly" (request) already covers a vague deadline word in the reply
    texts = [REQUEST, "Thanks, talk soon!"]
    carried = first_result()
    rebuilt, _ = rebuild_earlier(texts, carried, "website")
    assert [x["quote"] for x in rebuilt] == [x["quote"] for x in carried]


def test_rebuilding_is_stable_over_three_sources():
    texts = [REQUEST, "Thanks, talk soon!", "Need it by 15 Jan. Something modern."]
    carried = first_result()
    once, _ = rebuild_earlier(texts, carried, "website")
    again, _ = rebuild_earlier(texts, once, "website")
    assert once == again
