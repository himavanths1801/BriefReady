# Video and Writing lists. Fake AI only, no live calls. Everything is made up.
import pytest

import ai_read
import builders
import pipeline
import points as points_module
import score as score_module
import vague_words
from checklists import (CHECKLISTS, DESIGN, GENERAL, MOBILE_APP, VIDEO, WEBSITE, WRITING,
                        category_keys, get_checklist, list_name)
from fake_ai import KEYS, MAIN, FakeAI
from templates import question_missing, question_unclear

VIDEO_KEYS = ["goal", "length_count", "footage_script", "style", "platform_format",
              "deadline", "budget", "revisions", "done"]
WRITING_KEYS = ["goal", "content_type_length", "topic_sources", "tone_audience",
                "deadline", "budget", "revisions", "done", "content"]


def analyze(text, project_type, ai_points=()):
    fake = FakeAI({MAIN: {"project_type": project_type, "points": list(ai_points)}})
    return pipeline.analyze(text, client=fake.client(), env=KEYS), fake


def states(result):
    return {b["key"]: b["state"] for b in result["brief"]}


def ai_point(category, quote, label="Point"):
    return {"label": label, "category": category, "quote": quote}


# ---- the lists -------------------------------------------------------------

def test_video_and_writing_have_nine_decisions_in_order():
    assert [k for k, _ in get_checklist("video")] == VIDEO_KEYS
    assert [k for k, _ in get_checklist("writing")] == WRITING_KEYS
    assert get_checklist("video") is VIDEO and get_checklist("writing") is WRITING


def test_type_names_ignore_capitals_and_spaces():
    assert get_checklist(" Video ") is VIDEO and get_checklist("WRITING") is WRITING
    assert list_name(" Video") == "video" and list_name("Writing ") == "writing"


def test_the_old_lists_are_exactly_as_they_were():
    # If anyone edits an old list, this test fails on purpose.
    assert WEBSITE == [
        ("goal", "Goal"), ("pages_features", "Pages or features"),
        ("content", "Content provider"), ("design", "Design direction"),
        ("deadline", "Deadline"), ("budget", "Budget"),
        ("hosting_domain", "Hosting and domain"), ("revisions", "Revisions"),
        ("done", "What \"done\" means")]
    assert MOBILE_APP == [
        ("goal", "Goal"), ("platforms", "Platforms"),
        ("screens_features", "Screens or features"), ("design", "Design direction"),
        ("deadline", "Deadline"), ("budget", "Budget"),
        ("store_accounts", "Store publishing and accounts"), ("revisions", "Revisions"),
        ("done", "What \"done\" means")]
    assert DESIGN == [
        ("goal", "Goal or use"), ("deliverables", "Deliverables and file formats"),
        ("design", "Style direction"), ("brand_assets", "Brand assets provided"),
        ("deadline", "Deadline"), ("budget", "Budget"), ("revisions", "Revisions"),
        ("done", "What \"done\" means")]
    assert GENERAL == [
        ("scope", "Scope"), ("deadline", "Deadline"), ("budget", "Budget"),
        ("content", "Content"), ("done", "What \"done\" means")]
    assert (len(WEBSITE), len(MOBILE_APP), len(DESIGN), len(GENERAL)) == (9, 9, 8, 5)


@pytest.mark.parametrize("project_type", ["banana", "other", "", None, 42, "marketing", "audio", "videos"])
def test_unknown_other_and_empty_types_still_use_the_general_list(project_type):
    assert get_checklist(project_type) is GENERAL
    assert len(get_checklist(project_type)) == 5


def test_only_five_types_have_their_own_list():
    assert set(CHECKLISTS) == {"website", "mobile app", "design", "video", "writing"}


@pytest.mark.parametrize("project_type", ["video", "writing"])
def test_the_shared_keys_are_the_ones_the_code_looks_for(project_type):
    keys = category_keys(project_type)
    # deadline, budget, revisions, done and goal are the keys the vague words,
    # the budget amount check and the other lists already use
    assert {"goal", "deadline", "budget", "revisions", "done"} <= keys
    assert {c for _, c in vague_words.VAGUE_WORDS if c in keys} >= {"deadline", "budget", "done"}


# ---- the AI is told about the new types -------------------------------------

def test_the_ai_may_name_video_and_writing():
    assert "video" in ai_read.PROJECT_TYPES and "writing" in ai_read.PROJECT_TYPES


def test_the_prompt_lists_the_new_types_rules_and_keys():
    fake = FakeAI({MAIN: {"project_type": "video", "points": []}})
    ai_read.read_request("Make a reel.", client=fake.client(), env=KEYS)
    system = fake.body()["systemInstruction"]["parts"][0]["text"]
    for word in ("video", "writing", "reels", "motion graphics", "video ads", "blog posts",
                 "copywriting", "ebooks", "proofreading", "translation",
                 "Website copy that comes with a website build"):
        assert word in system
    assert 'If project_type is "video", the keys are:' in system
    assert 'If project_type is "writing", the keys are:' in system
    for key in VIDEO_KEYS + WRITING_KEYS:
        assert key in system


def test_every_new_key_has_a_help_line_for_the_ai():
    for _, checklist in ((None, VIDEO), (None, WRITING)):
        for key, _ in checklist:
            assert ai_read.CATEGORY_HELP[key]


def test_an_unknown_type_from_the_ai_is_still_other():
    fake = FakeAI({MAIN: {"project_type": "audio", "points": []}})
    assert ai_read.read_request("Make a podcast.", client=fake.client(), env=KEYS)["project_type"] == "other"


def test_the_reply_prompt_lists_the_open_video_decisions_only():
    fake = FakeAI({MAIN: {"answers": []}})
    open_list = [{"key": "footage_script", "name": "Footage, script and music"},
                 {"key": "platform_format", "name": "Platform and format"}]
    ai_read.read_reply("I have the footage.", open_list, client=fake.client(), env=KEYS)
    system = fake.body()["systemInstruction"]["parts"][0]["text"]
    assert "footage_script (who provides the footage, script or music)" in system
    assert "platform_format" in system and "length_count" not in system


# ---- scoring ------------------------------------------------------------------

def test_a_video_request_fills_video_decisions_and_scores_out_of_nine():
    text = "I need a 60 second reel for my shop launch. Deadline is 20 Jan."
    result, _ = analyze(text, "video", [
        ai_point("goal", "my shop launch"),
        ai_point("length_count", "60 second reel"),
        ai_point("deadline", "Deadline is 20 Jan"),
    ])
    assert result["project_type"] == "video"
    assert [b["key"] for b in result["brief"]] == VIDEO_KEYS
    assert result["score"] == {"n": 3, "m": 9, "text": "3 of 9", "colour": "red"}
    assert states(result)["length_count"] == "confirmed"


def test_a_writing_request_fills_writing_decisions_and_scores_out_of_nine():
    text = "Write three blog posts of 800 words for our bakery. Needed by 5 Feb."
    result, _ = analyze(text, "writing", [
        ai_point("content_type_length", "three blog posts of 800 words"),
        ai_point("deadline", "by 5 Feb"),
    ])
    assert [b["key"] for b in result["brief"]] == WRITING_KEYS
    assert result["score"]["m"] == 9 and result["score"]["n"] == 2
    assert states(result)["content_type_length"] == "confirmed"


def test_a_video_request_is_no_longer_scored_on_the_general_list():
    # Before this change a video request came back as "other" and was scored out of 5.
    # That is gone on purpose: the AI may now say "video", and then the list has 9.
    text = "Edit my reel soon."
    as_video, _ = analyze(text, "video")
    as_other, _ = analyze(text, "other")
    assert as_video["score"]["m"] == 9 and as_other["score"]["m"] == 5
    assert "scope" not in states(as_video) and "length_count" in states(as_video)


def test_a_point_with_a_key_from_another_list_is_dropped():
    result, _ = analyze("Write a blog post for me.", "writing",
                        [ai_point("pages_features", "a blog post")])
    assert all(p["category"] != "pages_features" for p in result["points"])


@pytest.mark.parametrize("n,colour", [(0, "red"), (3, "red"), (4, "amber"), (6, "amber"), (7, "green"), (9, "green")])
def test_video_and_writing_use_the_nine_decision_bands(n, colour):
    for project_type, keys in (("video", VIDEO_KEYS), ("writing", WRITING_KEYS)):
        confirmed = [{"category": k, "status": "confirmed"} for k in keys[:n]]
        out = score_module.clarivue_score(confirmed, project_type)
        assert (out["n"], out["m"], out["colour"]) == (n, 9, colour)


# ---- style words ------------------------------------------------------------------

@pytest.mark.parametrize("word", ["modern", "engaging", "professional"])
def test_style_words_on_a_video_request_get_a_style_question(word):
    result, _ = analyze(f"Make a {word} video.", "video")
    unclear = [p for p in result["points"] if p["status"] == "unclear"]
    assert [(p["category"], p["quote"].lower()) for p in unclear] == [("style", word)]
    assert f"What do you mean by “{word}”? Could you share two videos you like?" in \
        [q["text"] for q in result["questions"]]


@pytest.mark.parametrize("word", ["modern", "engaging", "professional"])
def test_style_words_on_a_writing_request_get_a_tone_question(word):
    result, _ = analyze(f"Write a {word} article.", "writing")
    unclear = [p for p in result["points"] if p["status"] == "unclear"]
    assert [(p["category"], p["quote"].lower()) for p in unclear] == [("tone_audience", word)]
    assert f"What do you mean by “{word}”? Could you share two pieces of writing you like?" in \
        [q["text"] for q in result["questions"]]


@pytest.mark.parametrize("word", ["modern", "engaging", "professional"])
def test_style_words_on_general_still_get_no_style_decision(word):
    # The known limit stays: the general list has no style decision. The word
    # falls back to the scope decision, as it did before this change.
    result, _ = analyze(f"I need something {word}.", "other")
    unclear = [p for p in result["points"] if p["status"] == "unclear"]
    assert [p["category"] for p in unclear] == ["scope"]
    assert not any(q["key"] in ("style", "tone_audience", "design") for q in result["questions"])


def test_style_words_in_an_ai_point_are_filed_by_the_ai_category():
    result, _ = analyze("Make a modern video.", "video", [ai_point("style", "modern")])
    assert states(result)["style"] == "unclear"
    assert [p["category"] for p in result["points"]] == ["style"]


def test_a_style_word_is_asked_about_once_on_video():
    result, _ = analyze("A modern video, make it modern.", "video")
    assert sum("modern" in q["text"] for q in result["questions"]) == 1


# ---- questions ------------------------------------------------------------------------

@pytest.mark.parametrize("project_type,checklist", [("video", VIDEO), ("writing", WRITING)])
def test_every_new_decision_has_a_question_and_none_talk_about_pages_or_websites(project_type, checklist):
    for key, _ in checklist:
        missing = question_missing(project_type, key)
        unclear = question_unclear(project_type, key)
        assert "?" in missing and unclear.endswith("?")
        assert "{quotes}" in unclear and "{quotes}" not in missing
        for text in (missing, unclear):
            assert "page" not in text.lower() and "website" not in text.lower(), (key, text)


def test_missing_questions_for_the_new_decisions_have_their_own_wording():
    assert question_missing("video", "footage_script") == "Who will provide the footage, script and music?"
    assert question_missing("video", "platform_format").startswith("Where will you publish it")
    assert question_missing("writing", "topic_sources").startswith("What is the topic?")
    assert question_missing("writing", "content").startswith("What will you give me to work from")
    assert "video" in question_missing("video", "goal") and "video" in question_missing("video", "done")
    assert "writing" in question_missing("writing", "goal")


def test_a_video_request_with_nothing_asks_nine_questions_in_list_order():
    result, _ = analyze("Make me a video.", "video")
    assert [q["key"] for q in result["questions"]] == VIDEO_KEYS
    assert all(q["kind"] == "missing" for q in result["questions"])


def test_the_shared_questions_are_unchanged_for_the_old_types():
    assert question_missing("website", "goal") == "What do you want this website to achieve?"
    assert question_missing("other", "scope") == "What exactly would you like me to make?"


# ---- commitment level -----------------------------------------------------------------------

def review(points, text, project_type):
    return points_module.review(points, text, project_type)


def test_soft_wording_lowers_a_video_point():
    text = "Ideally a 60 second reel."
    result = review([ai_point("length_count", "Ideally a 60 second reel")], text, "video")
    assert [(p["category"], p["status"]) for p in result["kept"]] == [("length_count", "unclear")]
    assert result["kept"][0]["lowered"] == "soft_wording"
    questions = builders.build_questions(result, "video")
    assert [q["text"] for q in questions if q["key"] == "length_count"] == [
        "You said “Ideally a 60 second reel”. Is this required, or a nice-to-have?"]


def test_soft_wording_lowers_a_writing_point():
    text = "The article, if possible, should cover sources."
    result = review([ai_point("topic_sources", "if possible, should cover sources")], text, "writing")
    assert result["kept"][0]["status"] == "unclear" and result["kept"][0]["lowered"] == "soft_wording"


@pytest.mark.parametrize("project_type", ["video", "writing"])
def test_a_budget_with_no_amount_is_lowered_on_the_new_types(project_type):
    text = "My budget is flexible."
    result = review([ai_point("budget", "My budget is flexible")], text, project_type)
    assert result["kept"][0]["status"] == "unclear" and result["kept"][0]["lowered"] == "no_amount"
    questions = builders.build_questions(result, project_type)
    assert "You said “My budget is flexible”. What amount or range do you have in mind?" in \
        [q["text"] for q in questions]


@pytest.mark.parametrize("project_type", ["video", "writing"])
def test_a_budget_with_an_amount_is_confirmed_on_the_new_types(project_type):
    text = "Budget is Rs 40,000."
    result = review([ai_point("budget", "Budget is Rs 40,000")], text, project_type)
    assert result["kept"][0]["status"] == "confirmed"


# ---- Briefback ----------------------------------------------------------------------------------

def reply(project_type, texts, carried, answers):
    fake = FakeAI({MAIN: {"answers": answers}})
    result = pipeline.reply(project_type, texts, carried, client=fake.client(), env=KEYS)
    return result, fake


def test_a_reply_answers_the_footage_decision_on_a_video_request():
    request = "I need a 60 second reel for my shop launch."
    first, _ = analyze(request, "video", [ai_point("length_count", "60 second reel")])
    text = "I will send the footage and the script. Music is up to you."
    result, fake = reply("video", [request, text], first["points"],
                         [ai_point("footage_script", "I will send the footage and the script")])
    assert states(result)["footage_script"] == "confirmed"
    new = [p for p in result["points"] if p["category"] == "footage_script"]
    assert new[0]["quote"] == "I will send the footage and the script" and new[0]["source"] == 1
    assert "footage_script (" in fake.body()["systemInstruction"]["parts"][0]["text"]
    assert result["score"]["m"] == 9 and result["score"]["n"] == 2


def test_a_reply_answers_the_sources_decision_on_a_writing_request():
    request = "Write three blog posts for our bakery."
    first, _ = analyze(request, "writing", [ai_point("content_type_length", "three blog posts")])
    text = "We will give you the recipes and the sales numbers to use."
    result, _ = reply("writing", [request, text], first["points"],
                      [ai_point("topic_sources", "give you the recipes and the sales numbers")])
    assert states(result)["topic_sources"] == "confirmed"
    assert result["score"]["m"] == 9 and result["score"]["n"] == 2


def test_a_reply_that_makes_up_a_quote_changes_nothing_on_the_new_types():
    request = "Make me a reel."
    first, _ = analyze(request, "video")
    result, _ = reply("video", [request, "Thanks, talk soon."], first["points"],
                      [ai_point("footage_script", "we have all the footage ready")])
    assert states(result)["footage_script"] == "missing"


def test_a_reply_for_an_already_confirmed_video_decision_changes_nothing():
    request = "A reel for my shop launch, 60 seconds."
    first, _ = analyze(request, "video", [ai_point("length_count", "60 seconds")])
    assert states(first)["length_count"] == "confirmed"
    result, _ = reply("video", [request, "Make it 90 seconds please."], first["points"],
                      [ai_point("length_count", "Make it 90 seconds")])
    assert [(p["category"], p["quote"], p["status"]) for p in result["points"]] == \
           [(p["category"], p["quote"], p["status"]) for p in first["points"]]
    assert states(result)["length_count"] == "confirmed"


def test_open_decisions_for_the_reply_come_from_the_new_lists():
    import replies
    open_video = replies.open_decisions([], "video")
    assert [d["key"] for d in open_video] == VIDEO_KEYS
    assert [d["key"] for d in replies.open_decisions([], "writing")] == WRITING_KEYS


def test_the_reply_endpoint_keeps_the_video_type():
    assert pipeline._clean_type(" Video ") == "video"
    assert pipeline._clean_type("WRITING") == "writing"
    assert pipeline._clean_type("audio") == "other"
