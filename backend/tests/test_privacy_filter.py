# All numbers and emails in these tests are made up.
from privacy_filter import hide, restore


def hidden(text):
    return hide(text)[0]


# ---- emails ---------------------------------------------------------------

def test_email_is_hidden():
    out, mapping = hide("Mail me at anu@example.com please")
    assert out == "Mail me at [EMAIL_1] please"
    assert mapping == {"[EMAIL_1]": "anu@example.com"}


def test_email_at_end_of_sentence_keeps_the_full_stop():
    assert hidden("Write to anu@example.com.") == "Write to [EMAIL_1]."


# ---- budgets stay visible -------------------------------------------------

def test_budgets_with_words_and_symbols_stay_visible():
    for text in [
        "Budget is 30,000 rupees",
        "Budget is ₹40,000",
        "Budget is Rs 40000",
        "Budget is Rs.9876543210",   # a currency next to it means budget
        "Budget is INR 1234567890",
        "about 40k",
        "around 5 lakh",
        "30000-40000 rupees",
    ]:
        assert hidden(text) == text, text


def test_thousands_separators_stay_visible_without_a_currency():
    for text in ["Budget 30,000", "Budget 1,00,000", "Budget 1,234,567,890"]:
        assert hidden(text) == text, text


def test_other_currencies_stay_visible():
    assert hidden("Budget is $5000000000") == "Budget is $5000000000"
    assert hidden("Budget is 2000 USD") == "Budget is 2000 USD"


def test_word_starting_with_k_is_not_a_currency():
    # "k" must be its own word, "kindly" does not protect a phone number
    assert hidden("9876543210 kindly call") == "[PHONE_1] kindly call"


# ---- phones ---------------------------------------------------------------

def test_bare_ten_digit_mobile_is_hidden():
    out, mapping = hide("Call 9876543210 today")
    assert out == "Call [PHONE_1] today"
    assert mapping["[PHONE_1]"] == "9876543210"


def test_mobile_with_country_code_zero_spaces_and_dashes_is_hidden():
    for number in ["+91 98765 43210", "+91-9876543210", "09876543210",
                   "98765-43210", "98765 43210", "0 98765 43210"]:
        assert hidden(f"Call {number} now") == "Call [PHONE_1] now", number


def test_plus_number_with_8_to_15_digits_is_hidden():
    assert hidden("Call +44 20 7946 0958 now") == "Call [PHONE_1] now"   # 12 digits
    assert hidden("Call +12345678 now") == "Call [PHONE_1] now"          # 8 digits
    assert hidden("Call +123456789012345 now") == "Call [PHONE_1] now"   # 15 digits


def test_plus_number_with_too_few_digits_stays():
    assert hidden("Add +1234567 more") == "Add +1234567 more"            # 7 digits


# ---- cards and accounts ---------------------------------------------------

def test_card_in_groups_of_four_is_hidden():
    out, mapping = hide("Card 4111 1111 1111 1111 expires soon")
    assert out == "Card [CARD_1] expires soon"
    assert mapping["[CARD_1]"] == "4111 1111 1111 1111"
    assert hidden("Card 4111-1111-1111-1111.") == "Card [CARD_1]."


def test_card_digits_alone_are_hidden_for_13_to_19_digits():
    assert hidden("Card 4111111111111111") == "Card [CARD_1]"             # 16
    assert hidden("Card 4222222222222") == "Card [CARD_1]"                # 13
    assert hidden("Card 4111111111111111111") == "Card [CARD_1]"          # 19


def test_account_number_after_the_word_account_is_hidden():
    for text, expected in [
        ("My account 123456789012 is new", "My account [CARD_1] is new"),
        ("Account number: 123456789012", "Account number: [CARD_1]"),
        ("a/c no. 123456789012", "a/c no. [CARD_1]"),
        ("A/C 123456789", "A/C [CARD_1]"),                                 # 9 digits
        ("acct 123456789012345678", "acct [CARD_1]"),                      # 18 digits
    ]:
        assert hidden(text) == expected, text


def test_nine_digit_number_without_account_word_stays():
    assert hidden("Order id 123456789 is ready") == "Order id 123456789 is ready"


def test_bare_twelve_digit_number_is_hidden_when_in_doubt():
    assert hidden("Ref 123456789012 ok") == "Ref [PHONE_1] ok"


def test_bare_ten_digit_number_not_starting_6_to_9_is_hidden_when_in_doubt():
    assert hidden("Ref 1234567890 ok") == "Ref [PHONE_1] ok"


def test_bare_number_longer_than_19_digits_is_hidden_as_card():
    assert hidden("Ref 12345678901234567890 ok") == "Ref [CARD_1] ok"


# ---- restoring ------------------------------------------------------------

def test_several_items_of_the_same_kind_restore_to_the_right_originals():
    text = ("Call 9876543210 or 9123456780. Mail a@example.com or b@example.com. "
            "Cards 4111 1111 1111 1111 and 4222222222222.")
    out, mapping = hide(text)
    assert out == ("Call [PHONE_1] or [PHONE_2]. Mail [EMAIL_1] or [EMAIL_2]. "
                   "Cards [CARD_1] and [CARD_2].")
    assert mapping["[PHONE_1]"] == "9876543210"
    assert mapping["[PHONE_2]"] == "9123456780"
    assert mapping["[EMAIL_2]"] == "b@example.com"
    assert mapping["[CARD_2]"] == "4222222222222"
    assert restore(out, mapping) == text


def test_restore_works_on_any_other_string_and_in_any_order():
    _, mapping = hide("Call 9876543210 or 9123456780")
    assert restore("second [PHONE_2], first [PHONE_1]", mapping) == \
        "second 9123456780, first 9876543210"


def test_ten_or_more_of_one_kind_do_not_mix_up():
    numbers = [f"98765{i:05d}" for i in range(11)]
    text = " ".join(f"call {n}" for n in numbers)
    out, mapping = hide(text)
    assert "[PHONE_11]" in out
    assert restore(out, mapping) == text


def test_same_value_twice_gets_the_same_placeholder():
    out, mapping = hide("Call 9876543210, again 9876543210")
    assert out == "Call [PHONE_1], again [PHONE_1]"
    assert len(mapping) == 1


def test_unknown_placeholder_is_left_alone():
    assert restore("see [PHONE_9]", {}) == "see [PHONE_9]"


# ---- things that must not change -----------------------------------------

def test_text_without_private_details_is_unchanged():
    text = ("Need a modern website for my bakery in 5 pages by 15 Jan 2026. "
            "Budget: 30,000 rupees. Call me Ravi.")
    out, mapping = hide(text)
    assert out == text
    assert mapping == {}


def test_names_are_not_filtered():
    assert hidden("Hi, I am Ravi Kumar from Pune") == "Hi, I am Ravi Kumar from Pune"


def test_short_numbers_and_dates_stay():
    text = "5 pages, 12 posts, pincode 560001, due 2026-12-08, 15/01/2027"
    assert hidden(text) == text


def test_empty_text():
    assert hide("") == ("", {})


# ---- budget ranges without a currency (Step 1b) -----------------------------

def test_client_sentences_stay_visible():
    for text in [
        "Budget is 60000-70000, need it by 15 Jan 2027.",
        "Around 60000 to 70000 rupees.",
        "Budget 50000.",
        "I need 10 pages and 12 blog posts.",
        "Need a modern website for my bakery.",
    ]:
        out, mapping = hide(text)
        assert out == text, text
        assert mapping == {}, text


def test_client_sentences_with_private_details_are_hidden():
    assert hidden("Call me on 98765 43210 or mail anu@example.com") == \
        "Call me on [PHONE_1] or mail [EMAIL_1]"
    assert hidden("My number is +91 98765 43210.") == "My number is [PHONE_1]."
    assert hidden("Pay to account number 123456789012.") == "Pay to account number [CARD_1]."


def test_budget_ranges_without_currency_stay_visible():
    for text in [
        "Budget 60000-70000",
        "Budget 60000 - 70000",
        "Budget 60000–70000",          # en dash
        "Budget 60000 to 70000",
        "Budget 60000 TO 70000",
        "Budget 30,000-40,000",
        "Budget 30,000–40,000",
        "Budget 60,000 to 70,000",
        "Budget 1,00,000-1,50,000",
        "Budget 600-700",
        "Budget 6000000-7000000",      # 7 digits each
        "Budget 65000-75000",
        "Budget 62500-67500",
    ]:
        assert hidden(text) == text, text


def test_numbers_outside_3_to_7_digits_are_not_a_range():
    # 2-digit numbers are not a range, and are too short to hide anyway
    assert hidden("Budget 15-20") == "Budget 15-20"
    # 8-digit numbers are not a range, but they are not private either
    assert hidden("Budget 12345678-23456789") == "Budget 12345678-23456789"


def test_real_phone_numbers_are_still_hidden():
    for number in ["9876543210", "98765 43210", "+91 98765 43210", "+91-98765-43210",
                   "09876543210", "98765-43210", "91234-56789", "+91 98765-43210",
                   "98765–43210"]:
        assert hidden(f"Call {number} now") == "Call [PHONE_1] now", number


def test_phone_next_to_a_range_is_still_hidden():
    out = hidden("Budget 60000-70000, call 9876543210")
    assert out == "Budget 60000-70000, call [PHONE_1]"


def test_card_written_with_dashes_is_not_mistaken_for_a_range():
    assert hidden("Card 4111-1111-1111-1111 ok") == "Card [CARD_1] ok"
    assert hidden("Card 4111–1111–1111–1111 ok") == "Card [CARD_1] ok"
    assert hidden("Card 4111-1111 1111 1111 ok") == "Card [CARD_1] ok"
    assert hidden("Budget 60000-70000, card 4111-1111-1111-1111") == \
        "Budget 60000-70000, card [CARD_1]"
