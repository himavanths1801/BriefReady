"""Manual live check. Run it myself with real keys. It is not a test.

    python scripts/live_check.py                 (uses the sample request)
    python scripts/live_check.py my_request.txt  (uses my own text file)

It does the whole backend pipeline once:
  privacy filter -> one AI call -> quote check and status (Step 2)
  -> brief, checklist and questions (Step 3)
and prints the result with the real values put back.

It reads the keys from backend/.env. It makes one real AI call, and the
text I use goes to the AI provider. The sample below has made-up details.
"""

import sys
from pathlib import Path

# Let this script import the modules that sit one folder up.
BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

from dotenv import load_dotenv  # noqa: E402

import ai_read  # noqa: E402
import builders  # noqa: E402
import points  # noqa: E402
import privacy_filter  # noqa: E402
import providers  # noqa: E402
import score  # noqa: E402

SAMPLE = (
    "Hi, I need a modern website for my bakery, and I need it quickly. "
    "I want a page with our menu and a contact form. "
    "My budget is around Rs 40,000. "
    "You can reach me at test.person@example.com or on 98765 43210."
)


def main():
    load_dotenv(BACKEND / ".env")

    if len(sys.argv) > 1:
        text = Path(sys.argv[1]).read_text(encoding="utf-8")
    else:
        text = SAMPLE

    filtered, mapping = privacy_filter.hide(text)
    print("=== Text sent to the AI (after the privacy filter) ===")
    print(filtered)
    print()

    try:
        answer = ai_read.read_request(filtered)
    except providers.AllProvidersFailed as error:
        print("Every provider failed. This is what the page would call 'busy'.")
        for provider, reason in error.failures:
            print(f"  {provider}: {reason}")
        return 1

    project_type = answer["project_type"]
    result = points.review(answer["points"], filtered, project_type)
    brief = builders.build_brief(result, project_type)
    checklist = builders.build_checklist(result, project_type)
    questions = builders.build_questions(result, project_type)
    blocks = builders.to_text(brief, checklist, questions)
    clarivue = score.clarivue_score(result["kept"], project_type)

    print(f"provider_used: {answer['provider_used']}")
    print(f"project_type:  {project_type}")
    print(f"AI points:     {len(answer['points'])}")
    print(f"dropped:       {len(result['dropped'])}")
    for item in result["dropped"]:
        print(f"  - {item['reason']}: {item['point']}")
    print(f"score:         {clarivue['text']} ({clarivue['colour']})")
    print()
    for name in ("brief", "checklist", "questions"):
        print(privacy_filter.restore(blocks[name], mapping))
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
