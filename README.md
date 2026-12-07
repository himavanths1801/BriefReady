# BriefReady

Turn a vague client request into a clear project brief.

Team Lone Quill, CodeAstra India 2026 (Agentic AI track). Built solo by Himavanth S.

**Live link:** https://brief-ready-1cl9.vercel.app (the first request after a quiet spell can take up to 30 seconds while the free server wakes up)

## The problem

A freelancer gets a message like "I need a modern website, done quickly, and not too expensive." It sounds like a brief, but it isn't one. Modern in what way? Quickly by when? How much is not too expensive? Those questions usually come up halfway through the project, when changing things already costs time and money. I built BriefReady to show those gaps on day one.

## What it does

The freelancer pastes the client's message and gets back:

- a draft brief in three groups: what the client confirmed, what is unclear, and what they never mentioned
- the client's own words, quoted next to each point
- the pasted request shown again with every verified quote marked in place, so the client's own words are easy to find
- a checklist of what needs to be delivered
- a list of questions to send back to the client
- a Clarivue Score, which shows how many checklist items are actually settled

## Why the quotes can be trusted

I don't trust the AI to quote people accurately, so the code checks it. The AI reads the message and suggests points with quotes. The code then looks for each quote in what the client actually wrote. If the words aren't there, the point is thrown away. The brief, the checklist and the questions are built from templates using only the quotes that passed, so everything in the brief traces back to something the client really said.

A list of vague words, like "modern", "quickly" and "cheap", marks a point as Unclear even when the AI sounds sure. What is Missing is worked out by code as well: if the client never mentioned a deadline, the deadline is Missing.

## Privacy

The privacy filter hides emails, phone numbers, card numbers and account numbers before anything is sent to the AI, and puts them back afterwards. Account numbers are caught when the text labels them (for example "account number" or "a/c") or when they are 10 or more digits. Names are not filtered, so the page asks users to remove them first. The text is sent to Google's Gemini, with Groq as a backup. The free tiers of these services may use submitted text to improve their products, so it is best not to paste anything that should not be shared. The text is not stored and is never written to the server logs.

## Tech stack

- Back end: Python and FastAPI
- Front end: React and Vite
- AI: Gemini, with Groq as a backup, called over plain HTTP
- No login and no database
- Built for free hosting, so the first request after a quiet spell can take up to 30 seconds while the server wakes up. The page says so while it waits.

## Models used

Gemini gemini-3.5-flash-lite is tried first, gemini-3.1-flash-lite second, and Groq openai/gpt-oss-120b is the last fallback. The model names are settings and can be changed with environment variables.

## Tested on real posts

On 7 December 2026 I ran six real public freelance posts through the live site. They scored 3 of 9, 5 of 9, 4 of 9, 2 of 5, 2 of 5 and 4 of 9. Every quote the page marked was found in the pasted text. What went wrong was judgment, and these are known limits: vague words are judged without context (for example "fast-loading" can be read as a deadline), a request for a timeline estimate can be read as a deadline, optional wording and a budget with no figure can count as Confirmed, style words on non-website requests get no question, and details behind a link are not read. Check the draft before sending anything to a client.

## Run it locally

Two terminal windows are needed. First, copy `backend/.env.example` to `backend/.env` and add API keys.

Back end, from `backend/`:

    python -m uvicorn main:app --reload --port 8001

Front end, from `frontend/`:

    npm install
    npm run dev

Then open http://localhost:5173. Use `localhost` and not `127.0.0.1`, because that is the only address the back end allows.

Tests: `python -m pytest` in `backend/` and `npm test` in `frontend/`. Neither needs a network or a key.

## Team

Lone Quill: Himavanth S, solo.
