"""The decision lists.

Every request is checked against one list of decisions the freelancer
needs from the client. Each decision has a fixed key (used in code and in
the AI's category field) and a display name (shown on the page).

A website request uses the 9-decision list, a mobile app request the 9-item
app list, a design request (such as a logo) the 8-item design list, a video
request the 9-item video list and a writing request the 9-item writing list.
Any other type, or an unclear type, uses the general 5-item list.
"""

# ---------------------------------------------------------------------------
# SETTINGS I MAY WANT TO TWEAK
# ---------------------------------------------------------------------------
# (key, display name). The order here is the order shown on the page.
WEBSITE = [
    ("goal", "Goal"),
    ("pages_features", "Pages or features"),
    ("content", "Content provider"),
    ("design", "Design direction"),
    ("deadline", "Deadline"),
    ("budget", "Budget"),
    ("hosting_domain", "Hosting and domain"),
    ("revisions", "Revisions"),
    ("done", "What \"done\" means"),
]

# Mobile app. The keys goal, design, deadline, budget, revisions and done are
# the same as on the website list, so the vague words and the budget check
# work without any change.
MOBILE_APP = [
    ("goal", "Goal"),
    ("platforms", "Platforms"),
    ("screens_features", "Screens or features"),
    ("design", "Design direction"),
    ("deadline", "Deadline"),
    ("budget", "Budget"),
    ("store_accounts", "Store publishing and accounts"),
    ("revisions", "Revisions"),
    ("done", "What \"done\" means"),
]

# Design, such as a logo, poster or brand work. 8 decisions.
DESIGN = [
    ("goal", "Goal or use"),
    ("deliverables", "Deliverables and file formats"),
    ("design", "Style direction"),
    ("brand_assets", "Brand assets provided"),
    ("deadline", "Deadline"),
    ("budget", "Budget"),
    ("revisions", "Revisions"),
    ("done", "What \"done\" means"),
]

# Video, such as editing, reels, animation, motion graphics or video ads.
# 9 decisions. goal, deadline, budget, revisions and done keep their usual keys.
VIDEO = [
    ("goal", "Goal"),
    ("length_count", "Length and number of videos"),
    ("footage_script", "Footage, script and music"),
    ("style", "Style direction"),
    ("platform_format", "Platform and format"),
    ("deadline", "Deadline"),
    ("budget", "Budget"),
    ("revisions", "Revisions"),
    ("done", "What \"done\" means"),
]

# Writing, such as articles, blog posts, copywriting, ebooks, proofreading or
# translation. 9 decisions. goal, deadline, budget, revisions, done and
# content keep the keys they have on the other lists.
WRITING = [
    ("goal", "Goal"),
    ("content_type_length", "Kind of piece and length"),
    ("topic_sources", "Topic and sources"),
    ("tone_audience", "Tone and audience"),
    ("deadline", "Deadline"),
    ("budget", "Budget"),
    ("revisions", "Revisions"),
    ("done", "What \"done\" means"),
    ("content", "What the client supplies"),
]

GENERAL = [
    ("scope", "Scope"),
    ("deadline", "Deadline"),
    ("budget", "Budget"),
    ("content", "Content"),
    ("done", "What \"done\" means"),
]

# The project type that gets the 9-decision list.
WEBSITE_TYPE = "website"

# The only project types that have their own list. Anything else is General.
CHECKLISTS = {
    WEBSITE_TYPE: WEBSITE,
    "mobile app": MOBILE_APP,
    "design": DESIGN,
    "video": VIDEO,
    "writing": WRITING,
}
# ---------------------------------------------------------------------------


def list_name(project_type):
    """The project type code accepts: "website", "mobile app", "design", "video", "writing" or "general".

    Capitals and extra spaces are ignored. Anything not on the list, including
    None, a number or "other", is "general".
    """
    if isinstance(project_type, str):
        name = project_type.strip().lower()
        if name in CHECKLISTS:
            return name
    return "general"


def get_checklist(project_type):
    """Return the list of (key, display name) for this project type.

    Only the types in CHECKLISTS have their own list. Anything else
    (including None or a type I do not know) gets the general 5-item list.
    """
    return CHECKLISTS.get(list_name(project_type), GENERAL)


def category_keys(project_type):
    """Return the set of valid category keys for this project type."""
    return {key for key, _ in get_checklist(project_type)}
