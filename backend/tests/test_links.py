# Link flag. All links and numbers here are made up.
import pytest

import links
import pipeline
from fake_ai import KEYS, MAIN, FakeAI
from privacy_filter import hide, restore


def found(text):
    return links.find_links(text)


# ---- finding links ----------------------------------------------------------

def test_no_link():
    assert found("Build a modern website quickly.") == []


def test_one_link():
    assert found("Like this: https://example.com/shop please") == ["https://example.com/shop"]


def test_three_links():
    text = "See https://a.example.com, http://b.example.com and www.c.example.com now"
    assert found(text) == ["https://a.example.com", "http://b.example.com", "www.c.example.com"]


def test_four_links_only_three_are_kept():
    text = "https://a.example.com https://b.example.com https://c.example.com https://d.example.com"
    assert found(text) == ["https://a.example.com", "https://b.example.com", "https://c.example.com"]


def test_same_link_twice_counts_once():
    text = "See https://a.example.com and again https://a.example.com"
    assert found(text) == ["https://a.example.com"]


def test_a_repeat_does_not_use_up_one_of_the_three_places():
    text = "https://a.example.com https://a.example.com https://b.example.com https://c.example.com"
    assert found(text) == ["https://a.example.com", "https://b.example.com", "https://c.example.com"]


@pytest.mark.parametrize("text", [
    "Like https://example.com/page.",
    "Like https://example.com/page,",
    "Like https://example.com/page!",
    "Like https://example.com/page;",
    "Like https://example.com/page...",
])
def test_trailing_punctuation_is_cut(text):
    assert found(text) == ["https://example.com/page"]


def test_www_link():
    assert found("Our site is www.example.com/work today") == ["www.example.com/work"]


def test_link_inside_brackets():
    assert found("Look at this (https://example.com/page) and that") == ["https://example.com/page"]
    assert found("Look at [https://example.com/page]") == ["https://example.com/page"]


def test_http_as_a_plain_word_is_not_a_link():
    assert found("We use http for the old pages") == []
    assert found("http:// is the start of a link") == []
    assert found("just www. here") == []


def test_a_word_that_ends_in_www_is_not_a_link():
    assert found("awww.example is not one") == []


def test_capital_letters_still_count():
    assert found("See HTTPS://Example.com/A") == ["HTTPS://Example.com/A"]


# ---- the privacy filter ---------------------------------------------------

def test_digits_in_a_link_are_not_a_phone_number():
    text = "See https://example.com/post/9876543210 for the style"
    out, mapping = hide(text)
    assert out == text and mapping == {}


def test_digits_in_a_link_are_not_an_account_number():
    text = "Look at https://example.com/account/123456789012 please"
    out, mapping = hide(text)
    assert out == text and mapping == {}


def test_a_long_id_in_a_www_link_stays():
    text = "Ours: www.example.com/id/12345678901234567890."
    assert hide(text)[0] == text


def test_a_phone_number_next_to_a_link_is_still_hidden():
    out, mapping = hide("Call 9876543210 or see https://example.com/a")
    assert out == "Call [PHONE_1] or see https://example.com/a"
    assert mapping == {"[PHONE_1]": "9876543210"}


def test_an_email_inside_a_link_is_still_hidden():
    out, mapping = hide("Open https://example.com/?mail=anu@example.org now")
    assert "anu@example.org" not in out
    assert list(mapping.values()) == ["anu@example.org"]


def test_the_link_is_found_in_the_original_text_not_the_placeholder_text():
    text = "Mail anu@example.com about https://example.com/work and 9876543210"
    filtered, mapping = hide(text)
    assert "[EMAIL_1]" in filtered and "[PHONE_1]" in filtered
    assert found(text) == ["https://example.com/work"]
    assert "https://example.com/work" in filtered
    assert restore(filtered, mapping) == text


# ---- the pipeline ------------------------------------------------------------

def analyze(text, ai_points=()):
    fake = FakeAI({MAIN: {"project_type": "website", "points": list(ai_points)}})
    return pipeline.analyze(text, client=fake.client(), env=KEYS), fake


def test_analyze_returns_an_empty_list_with_no_link():
    result, _ = analyze("Build a modern website quickly.")
    assert result["links"] == []
    assert not any(q["kind"] == "link" for q in result["questions"])


def test_analyze_returns_the_link_and_one_question_per_link():
    text = "Build a website like https://example.com/a and https://example.org/b."
    result, _ = analyze(text)
    assert result["links"] == ["https://example.com/a", "https://example.org/b"]
    link_questions = [q["text"] for q in result["questions"] if q["kind"] == "link"]
    assert link_questions == [
        "You shared a link (https://example.com/a). I cannot read what is behind it. "
        "Could you paste the details here?",
        "You shared a link (https://example.org/b). I cannot read what is behind it. "
        "Could you paste the details here?",
    ]


def test_link_questions_come_after_all_the_other_questions():
    result, _ = analyze("Build a modern website like https://example.com/a quickly.")
    kinds = [q["kind"] for q in result["questions"]]
    assert kinds[-1] == "link" and "link" not in kinds[:-1]
    assert result["text"]["questions"].splitlines()[-1].startswith(f"{len(kinds)}. You shared a link")


def test_the_ai_gets_the_link_text_unchanged():
    text = "Build a website like https://example.com/post/9876543210 quickly."
    result, fake = analyze(text)
    body = fake.requests[0].content.decode()
    assert "https://example.com/post/9876543210" in body
    assert result["links"] == ["https://example.com/post/9876543210"]


def test_the_link_flag_does_not_change_the_score_or_any_status():
    with_link, _ = analyze("Build a modern website quickly. See https://example.com/a")
    without, _ = analyze("Build a modern website quickly. See the example")
    assert with_link["score"] == without["score"]
    assert [(b["key"], b["state"]) for b in with_link["brief"]] == \
           [(b["key"], b["state"]) for b in without["brief"]]
    assert with_link["missing"] == without["missing"]
    assert with_link["brief"] == without["brief"]
    assert with_link["checklist"] == without["checklist"]


def test_a_reply_keeps_the_flag_from_the_first_request_only():
    request = "Build a modern website like https://example.com/a quickly."
    first, _ = analyze(request)
    answers = {"answers": []}
    fake = FakeAI({MAIN: answers})
    reply_text = "Also see https://example.org/other for the colours."
    result = pipeline.reply("website", [request, reply_text], first["points"],
                            client=fake.client(), env=KEYS)
    assert result["links"] == ["https://example.com/a"]
    assert sum(q["kind"] == "link" for q in result["questions"]) == 1
