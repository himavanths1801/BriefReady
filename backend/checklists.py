"""The decision lists.

Every request is checked against one list of decisions the freelancer
needs from the client. Each decision has a fixed key (used in code and in
the AI's category field) and a display name (shown on the page).

A website request uses the 9-decision list. Any other type, or an unclear
type, uses the general 5-item list.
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

GENERAL = [
    ("scope", "Scope"),
    ("deadline", "Deadline"),
    ("budget", "Budget"),
    ("content", "Content"),
    ("done", "What \"done\" means"),
]

# The project type that gets the 9-decision list.
WEBSITE_TYPE = "website"
# ---------------------------------------------------------------------------


def get_checklist(project_type):
    """Return the list of (key, display name) for this project type.

    "website" gets the 9-item list. Anything else (including None or a
    type I do not know) gets the general 5-item list.
    """
    if isinstance(project_type, str) and project_type.strip().lower() == WEBSITE_TYPE:
        return WEBSITE
    return GENERAL


def category_keys(project_type):
    """Return the set of valid category keys for this project type."""
    return {key for key, _ in get_checklist(project_type)}
