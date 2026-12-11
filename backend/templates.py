"""Fixed wording for the brief, the checklist and the questions.

All the words the freelancer's client will read are here, in one place.
Nothing here comes from an AI. I can edit any line.

Slots in curly braces are filled in by code:
  {name}    the decision name, like "Deadline"
  {quotes}  the client's own words, already in quote marks
  {quote}   one of the client's quotes, already in quote marks
"""

# ---------------------------------------------------------------------------
# SETTINGS I MAY WANT TO TWEAK
# ---------------------------------------------------------------------------

# Quote marks put around the client's words.
OPEN_QUOTE = "“"
CLOSE_QUOTE = "”"

# Words that join several quotes: “modern” and “clean”.
AND_WORD = "and"

# Headings of the three blocks.
BRIEF_HEADING = "Draft brief"
CHECKLIST_HEADING = "Deliverables checklist"
QUESTIONS_HEADING = "Questions for the client"

# The words shown for anything that is not settled yet.
TO_BE_CONFIRMED = "To be confirmed"

# Brief lines.
BRIEF_CONFIRMED = "{name}: {quote}"
BRIEF_CONFIRMED_MANY = "{name}:"       # followed by one indented quote per line
BRIEF_QUOTE_LINE = "  {quote}"
BRIEF_UNCLEAR = "{name}: {quote} ({tbc})"
BRIEF_MISSING = "{name}: {tbc}"

# Checklist lines. Each one starts with an empty box to tick.
CHECKLIST_CONFIRMED = "[ ] {name}: {quote}"
CHECKLIST_OPEN = "[ ] {name}: {tbc}"

# When nothing is left to ask.
NO_QUESTIONS = "No open questions. Everything is confirmed."

# Question for a decision that is Missing (the client said nothing about it).
# One for every decision key in both checklists.
QUESTION_MISSING = {
    "goal": "What do you want this website to achieve?",
    "pages_features": "Which pages or features do you need?",
    "content": "Who will provide the content, such as text and photos?",
    "design": "Do you have a look or style in mind? Examples of sites you like would help me.",
    "deadline": "When do you need this to be ready?",
    "budget": "What budget do you have in mind for this project?",
    "hosting_domain": "Do you already have hosting and a domain name, or would you like me to help with those?",
    "revisions": "How many rounds of changes would you like included?",
    "done": "How will we both know the project is finished?",
    "scope": "What exactly would you like me to make?",
}

# Question for a decision that is Unclear (the client used a vague word).
# {quotes} is the vague word or words, like “modern” and “clean”.
QUESTION_UNCLEAR = {
    "goal": "What do you mean by {quotes}? What should the website achieve for you?",
    "pages_features": "What do you mean by {quotes}? Which pages or features do you need?",
    "content": "What do you mean by {quotes}? Who will provide the text, photos and other content?",
    "design": "What do you mean by {quotes}? Could you share two examples you like?",
    "deadline": "What do you mean by {quotes}? Is there a date you need it by?",
    "budget": "What do you mean by {quotes}? Could you give me a figure or a range?",
    "hosting_domain": "What do you mean by {quotes}? Do you already have hosting and a domain name?",
    "revisions": "What do you mean by {quotes}? How many rounds of changes would you like?",
    "done": "What do you mean by {quotes}? How will we both know the project is finished?",
    "scope": "What do you mean by {quotes}? What exactly would you like me to make?",
}

# Questions for a Confirmed-looking point that was lowered to Unclear.
# {quotes} is the client's own words for that point.
QUESTION_SOFT = "You said {quotes}. Is this required, or a nice-to-have?"
QUESTION_NO_AMOUNT = "You said {quotes}. What amount or range do you have in mind?"
# ---------------------------------------------------------------------------


def quoted(text):
    """Put the quote marks around one piece of the client's words."""
    return f"{OPEN_QUOTE}{text}{CLOSE_QUOTE}"


def join_quotes(texts):
    """Join quotes: “a”, “b” and “c”. Each text gets quote marks."""
    marked = [quoted(t) for t in texts]
    if len(marked) <= 1:
        return "".join(marked)
    return ", ".join(marked[:-1]) + f" {AND_WORD} " + marked[-1]
