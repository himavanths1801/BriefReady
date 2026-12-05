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

There is no server yet. Step 1 only has two pieces of plain Python:

- `quote_check.py`: checks that a quote really appears in the pasted text.
- `privacy_filter.py`: hides emails, phones and card or account numbers, and restores them later.

The command to start the server will be added here when it exists.
