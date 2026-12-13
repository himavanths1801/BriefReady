"""Soft wording in a heading or before a colon covers the bullets after it."""

import pytest
from fastapi.testclient import TestClient

import main
from commitment import in_soft_scope
from fake_ai import KEYS, MAIN, FakeAI
from points import verify_points
from rate_limit import RateLimiter


def status(text, quote, category="pages_features"):
    kept, _ = verify_points(
        [{"label": "P", "category": category, "quote": quote}], text, "website")
    return kept[0]["status"], kept[0].get("lowered")


POST = (
    "Hi, I need a shop website.\n"
    "Core: product pages and a checkout\n"
    "\n"
    "Nice-to-have (but flexible)\n"
    "• Discount codes and abandoned-cart emails\n"
    "• Integration with a shipping API for live rates\n"
)


def test_the_two_real_bullets_become_unclear():
    assert status(POST, "Discount codes and abandoned-cart emails") == ("unclear", "soft_wording")
    assert status(POST, "Integration with a shipping API for live rates") == ("unclear", "soft_wording")


def test_the_firm_line_before_the_heading_is_untouched():
    assert status(POST, "product pages and a checkout") == ("confirmed", None)


def test_the_questions_ask_if_it_is_required_or_a_nice_to_have():
    ai = {"project_type": "website", "points": [
        {"label": "Codes", "category": "pages_features",
         "quote": "Discount codes and abandoned-cart emails"},
        {"label": "Shipping", "category": "pages_features",
         "quote": "Integration with a shipping API for live rates"},
    ]}
    client = TestClient(main.create_app(
        allowed_origins=["http://localhost:5173"], ai_client=FakeAI({MAIN: ai}).client(),
        env=KEYS, limiter=RateLimiter(100, 100, 60)))
    data = client.post("/api/analyze", json={"text": POST}).json()
    texts = [q["text"] for q in data["questions"]]
    assert any("Is this required, or a nice-to-have?" in t and "Discount codes" in t for t in texts)
    assert data["score"]["n"] == 0 or all(
        p["status"] == "unclear" for p in data["points"] if p["category"] == "pages_features")
    assert all(p["status"] == "unclear" for p in data["points"])


def test_text_after_a_colon_on_the_same_line_is_lowered():
    text = "Nice-to-have (let me know what you can include): a contact form, a blog."
    assert status(text, "a contact form, a blog") == ("unclear", "soft_wording")


def test_a_later_sentence_on_the_same_line_is_not_covered():
    text = "Nice-to-have: online ordering. I need a menu page."
    assert status(text, "I need a menu page") == ("confirmed", None)


def test_a_soft_heading_then_a_blank_line_does_not_cover_the_paragraph():
    text = "Optional\n\nI need a menu page and a contact form."
    assert status(text, "a menu page and a contact form") == ("confirmed", None)


def test_firm_bullets_under_core_requirements_are_untouched():
    text = "Core requirements:\n• A menu page\n• A contact form\n"
    assert status(text, "A menu page") == ("confirmed", None)
    assert status(text, "A contact form") == ("confirmed", None)


def test_a_soft_phrase_in_one_bullet_covers_only_that_bullet():
    text = "Needs:\n• A menu page\n• Ideally a blog\n• A contact form\n"
    assert status(text, "A menu page") == ("confirmed", None)
    assert status(text, "Ideally a blog") == ("unclear", "soft_wording")
    assert status(text, "A contact form") == ("confirmed", None)


def test_optional_alone_on_a_heading_line_covers_the_bullets_under_it():
    text = "Optional\n- A blog\n- A gallery\n"
    assert status(text, "A blog") == ("unclear", "soft_wording")
    assert status(text, "A gallery") == ("unclear", "soft_wording")


def test_a_long_line_with_a_soft_word_is_not_a_heading():
    text = ("I would like ideally to have all of the following things listed here\n"
            "• A blog\n")
    assert status(text, "A blog") == ("confirmed", None)


def test_a_colon_line_covers_the_bullets_after_it():
    text = "Nice to have, if the budget allows:\n1. A blog\n2) A gallery\n"
    assert status(text, "A blog") == ("unclear", "soft_wording")
    assert status(text, "A gallery") == ("unclear", "soft_wording")


@pytest.mark.parametrize("mark", ["•", "-", "*", "1.", "2)", "3]"])
def test_every_bullet_style_counts(mark):
    text = f"Optional\n{mark} A blog\n"
    assert status(text, "A blog") == ("unclear", "soft_wording")


def test_a_bullet_with_its_own_colon_does_not_cover_its_neighbours():
    text = "Needs:\n• Ideally: a blog\n• A gallery\n"
    assert status(text, "A gallery") == ("confirmed", None)


def test_a_blank_line_between_bullets_ends_the_cover():
    text = "Optional\n• A blog\n\n• A gallery\n"
    assert status(text, "A blog") == ("unclear", "soft_wording")
    assert status(text, "A gallery") == ("confirmed", None)


def test_a_soft_heading_only_lowers_never_raises():
    text = "Optional\n• Maybe a modern blog\n"
    kept, _ = verify_points(
        [{"label": "P", "category": "design", "quote": "Maybe a modern blog"}], text, "website")
    assert kept[0]["status"] == "unclear" and "lowered" not in kept[0]  # vague word, as before


def test_in_soft_scope_with_nothing_soft_is_false():
    assert in_soft_scope("Hello there\n• A blog", 14) is False
    assert in_soft_scope("", 0) is False
