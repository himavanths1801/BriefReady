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
- Scopesense: the AI picks the project type in the same call (website, mobile app, design or other), and code gives each type its own checklist and questions. A logo request is asked about file formats, not pages. Anything else uses the general list of 5.
- Commitment level: a point is marked Unclear when its quote, or the few words just before it, has a soft word (ideally, if possible, nice to have, optional, could add), and a Budget point is marked Unclear when it has no amount. This is plain code, no AI. It only lowers a point, never raises one.

## Why the quotes can be trusted

I don't trust the AI to quote people accurately, so the code checks it. The AI reads the message and suggests points with quotes. The code then looks for each quote in what the client actually wrote. If the words aren't there, the point is thrown away. The brief, the checklist and the questions are built from templates using only the quotes that passed, so everything in the brief traces back to something the client really said.

A list of vague words, like "modern", "quickly" and "cheap", marks a point as Unclear even when the AI sounds sure. What is Missing is worked out by code as well: if the client never mentioned a deadline, the deadline is Missing.

## Commitment level

After the vague-word check, a second check looks at how firm a point is. It is plain code and uses no AI. It only lowers a point from Confirmed to Unclear. It never raises one, and it does not touch a point that is already Unclear or Missing.

- Soft words: if the point's quote, or the few words just before it, has "ideally", "if possible", "nice to have", "optional" or "could add", the point becomes Unclear.
- Budget: a Budget point stays Confirmed only if its quote has an amount, such as "Rs 40,000", "40k" or "30-50k". Otherwise it becomes Unclear.

The Clarivue Score is counted after this check, so a lowered point no longer counts as settled. A point that is already Unclear from the vague-word list is not lowered again, and it gets one question.

The client question for a lowered point is: You said “…”. Is this required, or a nice-to-have? For a Budget point with no amount it is: You said “…”. What amount or range do you have in mind?

Known limits of this check:

- Only five soft phrases are caught. A hyphen counts as a space, so "nice-to-have" works.
- The check reads the point's quote and up to four words before it. It stops looking at . , ; ! or ?.
- If the AI puts a firm detail and a soft detail in one quote, the whole point becomes Unclear (for example "5 pages" with "ideally a blog").
- Any digit counts as an amount, so "Budget for 2 pages" passes and "two lakh" is lowered.
- Only the Budget category the AI chose is checked.

## Project types

The AI picks one of four types: website, mobile app, design or other. Code accepts only those names. A website redesign or a landing page is a website, and a logo, poster or branding is design. Website and mobile app requests are checked against 9 decisions, design against 8, and anything else against the general 5. The score is out of that number. Each type has its own questions, so a logo client is never asked how many pages they want.

Known limits of project types:

- The AI picks the project type and the page does not let me change it. If the guess is wrong, the checklist and the questions are for the wrong kind of project.
- The mobile app list has no login or backend decision.
- Words like "old" are not on the vague-word list, so "it looks old" gets no question.
- When a vague word is inside the goal quote (for example "I need a modern logo"), the goal shows Unclear but has no question of its own. The question is asked under the word's own decision. The score does not change.

## Privacy

The privacy filter hides emails, phone numbers, card numbers and account numbers before anything is sent to the AI, and puts them back afterwards. Account numbers are caught when the text labels them (for example "account number" or "a/c") or when they are 10 or more digits. Names are not filtered, so the page asks users to remove them first. The text is sent to Google's Gemini, with Groq as a backup. The free tiers of these services may use submitted text to improve their products, so it is best not to paste anything that should not be shared. The text is not stored and is never written to the server logs.

## Tech stack

- Back end: Python and FastAPI
- Front end: React and Vite
- AI: Gemini, with Groq as a backup, called over plain HTTP
- No login and no database
- Built for free hosting, so the first request after a quiet spell can take up to 30 seconds while the server wakes up. The page says so while it waits.

## Models used

Gemini gemini-3.5-flash-lite is tried first, gemini-3.1-flash-lite second, and Groq openai/gpt-oss-120b is the last fallback. The model names are settings and can be changed with environment variables. On 7 December 2026 the live server's answers came from the Groq fallback in my checks, while Gemini works when I run the same code locally with the same model names. I did not find the cause. On 12 December 2026, three live checks were answered by gemini-3.5-flash-lite. I have not found out why the 7 December answers came from Groq.

## Tested on real posts

On 7 December 2026 I ran six real public freelance posts through the live site. They scored 3 of 9, 5 of 9, 4 of 9, 2 of 5, 2 of 5 and 4 of 9. Every quote the page marked was found in the pasted text. What went wrong was judgment, and these are known limits: the vague-word list has a few fixed exception phrases ("fast-loading", "quick check-ins" and "clean code" wording), but other cases such as "respond quickly" are still flagged, and vague words are otherwise not judged in context; a request for a timeline estimate can be read as a deadline, style words on requests that use the general list get no question, details behind a link are not read, and the score can differ by about 2 points when the same text is analysed twice, because the AI picks different points each time. Check the draft before sending anything to a client.

I then retested on three public posts and four short test texts on my local version, and compared the three posts and two of the short texts with the live version from before the change. "fast-loading", "quick check-ins" and "clean, well-commented code" are no longer flagged, while "done fast" and "as soon as we agree" still are.

I also tried letting the AI judge vague words in context on a separate branch. It wrongly confirmed a genuinely vague "done fast", so I did not ship it.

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
