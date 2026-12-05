# BriefReady

Turn a vague client request into a clear project brief.

I'm Himavanth, and this is my entry for CodeAstra India 2026 (Agentic AI track), team Lone Quill. I built it alone.

## The problem

A freelancer gets a message like "I need a modern website, done quickly, and not too expensive." It sounds like a brief, but it isn't one. Modern in what way? Quickly by when? How much is not too expensive? Those questions usually come up halfway through the project, when changing things already costs time and money. I wanted a tool that shows those gaps on day one.

## What it does

I paste the client's message into BriefReady and get back:

- a draft brief in three groups: what the client confirmed, what is unclear, and what they never mentioned
- the client's own words, quoted next to each point
- a checklist of what I need to deliver
- a list of questions I can send back to the client
- a Clarivue Score, which shows how many checklist items are actually settled

Live link: coming soon.

## The part I care about most

I don't trust the AI to quote people accurately, so my code checks it. The AI reads the message and suggests points with quotes. Then my code looks for each quote in what the client actually wrote. If the words aren't there, the point is thrown away. The brief, the checklist and the questions are built from templates using only the quotes that passed. So everything in the brief traces back to something the client really said.

I also keep a list of vague words, like "modern", "quickly" and "cheap". When one shows up, the point is marked Unclear, even if the AI sounded sure. What's Missing is worked out by code too. If the client never mentioned a deadline, the deadline is Missing.

## Privacy

Before the text goes to the AI, emails, phone numbers and card numbers are replaced with placeholders, and they're put back afterwards. The text is sent to Google's Gemini, with Groq as a backup. The free tiers of these services may use submitted text to improve their products, so I wouldn't paste anything I wouldn't want shared. I don't store the text, and it is never written to my server logs.

## What I used

Python and FastAPI on the back end, React and Vite on the front end. I call Gemini and Groq with plain HTTP requests. There is no login and no database. I host it on free plans, so the first request after a quiet spell can take up to 30 seconds while the server wakes up. The page says so while you wait.

## Run it yourself

I need two terminal windows. First I copy `backend/.env.example` to `backend/.env` and add my API keys.

Back end, from `backend/`:

    python -m uvicorn main:app --reload --port 8001

Front end, from `frontend/`:

    npm install
    npm run dev

Then I open http://localhost:5173. I use `localhost` and not `127.0.0.1`, because that is the only address the back end allows.

To run the tests, I use `python -m pytest` in `backend/` and `npm test` in `frontend/`. Neither needs a network or a key.
