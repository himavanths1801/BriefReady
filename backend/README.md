# BriefReady backend

Python with FastAPI. The rules for this project are in `../BRIEFREADY.md`.

## Set up (PowerShell, from this folder)

```powershell
python -m venv venv
venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

Then put my API keys in `.env`. That file is never committed.

## Run the tests

```powershell
pytest
```

No network and no keys are needed for the tests.

## Run the server

There is no server yet. Step 1 has two pieces of plain Python:

- `quote_check.py`: checks that a quote really appears in the pasted text.
- `privacy_filter.py`: hides emails, phones and card or account numbers, and restores them later.

Step 2 adds more plain Python, still with no AI and no network:

- `checklists.py`: the 9-decision website list and the 5-item general list.
- `vague_words.py`: the editable vague-word list, and a finder for it.
- `points.py`: checks the AI's points, sets Confirmed or Unclear, and derives Missing.
- `score.py`: the Clarivue Score and its colour.

Step 3 builds the text the freelancer sees, still with no AI and no network:

- `templates.py`: all fixed wording in one block at the top. I edit the words here.
- `builders.py`: builds the brief, the deliverables checklist and the questions, and turns them into plain text for the Copy buttons.

Step 4 adds the AI calls. The keys and model names come from `.env` (see `.env.example`):

- `providers.py`: calls Gemini, then a second Gemini model, then Groq, with plain `httpx`. It moves on to the next one when a call fails.
- `ai_read.py`: the prompt, the reply check, `read_request` and `retry_dropped`.
- `scripts/live_check.py`: a manual check with real keys. It is not part of the tests.

Run the live check from this folder, after putting my keys in `.env`:

```powershell
python scripts/live_check.py
```

The command to start the server will be added here when it exists.
