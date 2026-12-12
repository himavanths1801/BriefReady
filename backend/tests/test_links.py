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

def test_digits_in_a_link_are_hidden_like_any_other_phone_number():
    out, mapping = hide("See https://example.com/post/9876543210 for the style")
    assert out == "See https://example.com/post/[PHONE_1] for the style"
    assert mapping == {"[PHONE_1]": "9876543210"}


def test_an_account_number_in_a_link_is_hidden():
    out, mapping = hide("Look at https://example.com/account-123456789012 please")
    assert out == "Look at https://example.com/account-[CARD_1] please"
    assert mapping == {"[CARD_1]": "123456789012"}


def test_a_long_id_in_a_www_link_is_hidden():
    out, mapping = hide("Ours: www.example.com/id/12345678901234567890.")
    assert out == "Ours: www.example.com/id/[CARD_1]."
    assert mapping == {"[CARD_1]": "12345678901234567890"}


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


def test_the_ai_gets_a_placeholder_but_the_page_gets_the_original_link():
    link = "https://example.com/post/9876543210"
    result, fake = analyze(f"Build a website like {link} quickly.")
    body = fake.requests[0].content.decode()  # recorded, not guessed
    assert "9876543210" not in body
    assert "https://example.com/post/[PHONE_1]" in body
    assert result["links"] == [link]
    link_question = [q["text"] for q in result["questions"] if q["kind"] == "link"]
    assert link_question == [
        f"You shared a link ({link}). I cannot read what is behind it. "
        "Could you paste the details here?"
    ]
    assert link in result["text"]["questions"]


def test_a_wa_me_link_and_a_tel_number_never_reach_the_ai():
    wa = "https://wa.me/919876543210"
    text = f"Build a website. Chat with me at {wa} or call tel:+919123456789 or tel:9988776655."
    result, fake = analyze(text)
    body = fake.requests[0].content.decode()
    for digits in ("919876543210", "9123456789", "9988776655"):
        assert digits not in body
    assert "https://wa.me/[PHONE_1]" in body
    assert "tel:[PHONE_2]" in body and "tel:[PHONE_3]" in body
    # the page still gets the original link, with the real digits
    assert result["links"] == [wa]
    assert f"You shared a link ({wa})." in result["text"]["questions"]
    assert "[PHONE_" not in result["text"]["questions"]


def test_a_link_with_digits_in_a_reply_is_hidden_from_the_ai_too():
    request = "Build a modern website quickly."
    first, _ = analyze(request)
    fake = FakeAI({MAIN: {"answers": []}})
    pipeline.reply("website", [request, "Chat: https://wa.me/919876543210"], first["points"],
                   client=fake.client(), env=KEYS)
    body = fake.requests[0].content.decode()
    assert "919876543210" not in body and "https://wa.me/[PHONE_1]" in body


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
