"""Fixed wording for the brief, the checklist and the questions.

All the words the freelancer's client will read are here, in one place.
Nothing here comes from an AI. I can edit any line.

Slots in curly braces are filled in by code:
  {name}    the decision name, like "Deadline"
  {quotes}  the client's own words, already in quote marks
  {quote}   one of the client's quotes, already in quote marks
"""

from checklists import list_name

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
# One for every decision key in every checklist.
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

# Wording for the Mobile app, Design, Video and Writing lists. A key not listed here uses the
# shared wording above (deadline, budget, revisions and done read the same for
# every type). Website and General never use these.
QUESTION_MISSING_BY_TYPE = {
    "mobile app": {
        "goal": "What do you want this app to achieve?",
        "platforms": "Should it work on iPhone, Android, or both?",
        "screens_features": "Which screens or features do you need?",
        "design": "Do you have a look or style in mind? Examples of apps you like would help me.",
        "store_accounts": "Do you already have App Store or Google Play accounts, or would you like me to help set them up?",
    },
    "design": {
        "goal": "What will you use this design for?",
        "deliverables": "Which files do you need, such as PNG, SVG or PDF, and in which sizes?",
        "design": "Do you have a style in mind? Examples of designs you like would help me.",
        "brand_assets": "Do you already have a logo, colours, fonts or photos I should use?",
    },
}

QUESTION_MISSING_BY_TYPE["video"] = {
    "goal": "What do you want this video to achieve?",
    "length_count": "How long should the video be, and how many videos do you need?",
    "footage_script": "Who will provide the footage, script and music?",
    "style": "Do you have a style in mind, such as the pace, music or look? Examples of videos you like would help me.",
    "platform_format": "Where will you publish it, such as YouTube or Instagram? Do you need a certain aspect ratio or resolution?",
    "done": "What should I hand over when the video is finished, such as the file format and resolution?",
}
QUESTION_MISSING_BY_TYPE["writing"] = {
    "goal": "What is this writing for, and what should it achieve?",
    "content_type_length": "What kind of piece do you need, and how long should it be? For example, one article of 1,000 words.",
    "topic_sources": "What is the topic? Will you supply the facts, or should I research them and give sources?",
    "tone_audience": "Who is the audience, and what tone do you want? Examples of writing you like would help me.",
    "done": "How should I deliver it, such as a Word file or a Google Doc? Do you have any originality or AI-check requirements?",
    "content": "What will you give me to work from, such as notes, brand voice guidelines or examples?",
}

QUESTION_UNCLEAR_BY_TYPE = {
    "mobile app": {
        "goal": "What do you mean by {quotes}? What should the app achieve for you?",
        "platforms": "What do you mean by {quotes}? Should it work on iPhone, Android, or both?",
        "screens_features": "What do you mean by {quotes}? Which screens or features do you need?",
        "design": "What do you mean by {quotes}? Could you share two apps you like?",
        "store_accounts": "What do you mean by {quotes}? Do you already have App Store or Google Play accounts?",
    },
    "design": {
        "goal": "What do you mean by {quotes}? What will you use this design for?",
        "deliverables": "What do you mean by {quotes}? Which files and sizes do you need?",
        "design": "What do you mean by {quotes}? Could you share two designs you like?",
        "brand_assets": "What do you mean by {quotes}? Which logo, colours, fonts or photos should I use?",
    },
}

QUESTION_UNCLEAR_BY_TYPE["video"] = {
    "goal": "What do you mean by {quotes}? What should the video achieve for you?",
    "length_count": "What do you mean by {quotes}? How long should the video be, and how many do you need?",
    "footage_script": "What do you mean by {quotes}? Who will provide the footage, script and music?",
    "style": "What do you mean by {quotes}? Could you share two videos you like?",
    "platform_format": "What do you mean by {quotes}? Where will you publish it, and in which format?",
    "done": "What do you mean by {quotes}? What should I hand over when the video is finished?",
}
QUESTION_UNCLEAR_BY_TYPE["writing"] = {
    "goal": "What do you mean by {quotes}? What should this writing achieve for you?",
    "content_type_length": "What do you mean by {quotes}? What kind of piece do you need, and how long should it be?",
    "topic_sources": "What do you mean by {quotes}? What is the topic, and who will supply the facts?",
    "tone_audience": "What do you mean by {quotes}? Could you share two pieces of writing you like?",
    "done": "What do you mean by {quotes}? How should I deliver it, and are there any originality or AI-check requirements?",
    "content": "What do you mean by {quotes}? What will you give me to work from?",
}

# Questions for a Confirmed-looking point that was lowered to Unclear.
# {quotes} is the client's own words for that point.
QUESTION_SOFT = "You said {quotes}. Is this required, or a nice-to-have?"
QUESTION_LINK = "You shared a link ({link}). I cannot read what is behind it. Could you paste the details here?"
QUESTION_NO_AMOUNT = "You said {quotes}. What amount or range do you have in mind?"
# ---------------------------------------------------------------------------


def question_missing(project_type, key):
    """The question for a Missing decision, in the wording for this project type."""
    own = QUESTION_MISSING_BY_TYPE.get(list_name(project_type), {})
    return own.get(key) or QUESTION_MISSING[key]


def question_unclear(project_type, key):
    """The question for an Unclear decision, in the wording for this project type.

    It still has the {quotes} slot to fill.
    """
    own = QUESTION_UNCLEAR_BY_TYPE.get(list_name(project_type), {})
    return own.get(key) or QUESTION_UNCLEAR[key]


def quoted(text):
    """Put the quote marks around one piece of the client's words."""
    return f"{OPEN_QUOTE}{text}{CLOSE_QUOTE}"


def join_quotes(texts):
    """Join quotes: “a”, “b” and “c”. Each text gets quote marks."""
    marked = [quoted(t) for t in texts]
    if len(marked) <= 1:
        return "".join(marked)
    return ", ".join(marked[:-1]) + f" {AND_WORD} " + marked[-1]
