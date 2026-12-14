# BriefReady

Turn a vague client request into a clear project brief.

Team Lone Quill, CodeAstra India 2026 (Agentic AI track). Built solo by Himavanth S.

**Live link:** https://brief-ready-1cl9.vercel.app (the first request after a quiet spell can take up to 30 seconds while the free server wakes up)

**Code:** https://github.com/himavanths1801/BriefReady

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
- Scopesense: the AI picks the project type in the same call (website, mobile app, design, video, writing or other), and code gives each type its own checklist and questions. A logo request is asked about file formats, not pages, and a video request about length and footage. Anything else uses the general list of 5.
- Briefback: after the first analysis I can paste the client's reply. The AI matches it to the open decisions, every answer carries an exact quote from the reply, and my code checks it. Answered decisions become Confirmed and the score and chips update. I can paste more replies.
- Commitment level: a point is marked Unclear when its quote, or the few words just before it, has a soft word (ideally, if possible, nice to have, optional, could add), and a Budget point is marked Unclear when it has no amount. This is plain code, no AI. It only lowers a point, never raises one.

## Why the quotes can be trusted

I don't trust the AI to quote people accurately, so the code checks it. The AI reads the message and suggests points with quotes. The code then looks for each quote in what the client actually wrote. If the words aren't there, the point is thrown away. The brief, the checklist and the questions are built from templates using only the quotes that passed, so everything in the brief traces back to something the client really said.

A list of vague words, like "modern", "quickly" and "cheap", marks a point as Unclear even when the AI sounds sure. What is Missing is worked out by code as well: if the client never mentioned a deadline, the deadline is Missing.

A vague word lowers a point only if the word belongs to that point's own decision. "Modern" belongs to design, "quickly" to deadline, "cheap" to budget. If a pages point says "a modern homepage and four interior pages", the pages point stays Confirmed, and "modern" gets its own Unclear point and question under design. The guard: if the quote is mostly the vague word, it is lowered anyway. A point is kept only if, with the vague words taken out, it still has at least 3 other words that are not stop words, or a digit. So "done fast" as a done point and "simple" as a goal are still lowered. The word list, the home decision of each word and the stop words are in `backend/vague_words.py`. Before this rule, one vague word could lower every point it appeared in, and a post with three concrete points scored 0 of 9.

## Commitment level

After the vague-word check, a second check looks at how firm a point is. It is plain code and uses no AI. It only lowers a point from Confirmed to Unclear. It never raises one, and it does not touch a point that is already Unclear or Missing.

- Soft words: if the point's quote, or the few words just before it, has "ideally", "if possible", "nice to have", "optional" or "could add", the point becomes Unclear.
- Headings and colons: if one of those phrases is in a short heading line (no bullet, up to 8 words, with bullet lines after it) or in the part of a line before a colon, it also covers the rest of that line after the colon and every bullet line that follows. A blank line or a line that is not a bullet ends it. Bullets start with •, -, * or a number and a dot or bracket.
- Budget: a Budget point stays Confirmed only if its quote has an amount, such as "Rs 40,000", "40k" or "30-50k". Otherwise it becomes Unclear.
- Deadline: a Deadline point stays Confirmed only if its quote has a digit, a full month name or weekday (such as January or Friday), a short form such as Jan or Fri right after by, on, before, until or next, or one of today, tomorrow, tonight, week, weeks, month, months, day, days, hour, hours. Otherwise it becomes Unclear. The word "may" and bare short forms like "sat" or "sun" do not count on their own. This is for posts like "please share your past work, estimated cost, and timeline", where the client is asking me for a timeline, not giving a deadline. The list is in the settings block of `backend/commitment.py`.
- Revisions: a Revisions point stays Confirmed only if its quote has a digit or a count word (one to ten, once, twice, couple, unlimited). Open-ended wording such as "until it feels right", "until I'm happy", "as many as needed" or "whatever it takes" has none, so the point becomes Unclear and the question is: How many rounds of changes would you like included? "unlimited revisions" and "unlimited rounds" are not flagged as vague, because they are a clear answer. "unlimited changes" still is.

The Clarivue Score is counted after this check, so a lowered point no longer counts as settled. A point that is already Unclear from the vague-word list is not lowered again, and it gets one question.

The client question for a lowered point is: You said “…”. Is this required, or a nice-to-have? For a Budget point with no amount it is: You said “…”. What amount or range do you have in mind?

Known limits of this check:

- Only five soft phrases are caught. A hyphen counts as a space, so "nice-to-have" works.
- The check reads the point's quote and up to four words before it. It stops looking at . , ; ! or ?, at a blank line, and at the start of a bullet line.
- The heading and colon rule covers that heading or colon and the bullets right after it, and nothing wider. It does not reach a paragraph after a blank line, a bullet list that comes later, or the bullets above a soft bullet. A soft phrase in one bullet covers only that bullet. A bullet with its own colon covers only the rest of its own line.
- A soft word on its own line followed by a plain sentence (no bullets, no blank line) is read only by the four-word look-back.
- If the AI puts a firm detail and a soft detail in one quote, the whole point becomes Unclear (for example "5 pages" with "ideally a blog").
- Any digit counts as an amount, so "Budget for 2 pages" passes and "two lakh" is lowered.
- Only the Budget category the AI chose is checked.
- The revisions rule looks for a count, not for a real limit. "a few rounds" is lowered, and "up to three revisions until I'm happy" stays Confirmed because it has a count.
- The deadline rule looks for a sign of a time, not for a real date. "by someday next month" passes, and "two weeks" written as "fortnight" is lowered. Vague words such as "ASAP" and "quick turnaround" are handled by the vague-word list as before.

## Project types

The AI picks one of six types: website, mobile app, design, video, writing or other. Code accepts only those names. A website redesign or a landing page is a website, and website copy that comes with a website build is also a website. A logo, poster or branding is design. Videos, editing, reels, animation, motion graphics and video ads are video. Articles, blog posts, copywriting, ebooks, scripts for reading, proofreading and translation are writing. Each type has its own checklist, and the score is out of its size:

| Type | Decisions |
|---|---|
| Website | 9 |
| Mobile app | 9 |
| Design | 8 |
| Video | 9 |
| Writing | 9 |
| General (anything else) | 5 |

Video: goal, length and number of videos, footage, script and music, style direction, platform and format, deadline, budget, revisions, what "done" means. Writing: goal, kind of piece and length, topic and sources, tone and audience, deadline, budget, revisions, what "done" means, what the client supplies. Each type has its own questions, so a logo client is never asked how many pages they want and a video client is never asked about hosting. Style words such as "modern", "engaging" and "professional" get a question on the design, video and writing lists. "engaging" is a new word on the vague-word list.

Known limits of project types:

- The AI picks the project type and the page does not let me change it. If the guess is wrong, the checklist and the questions are for the wrong kind of project.
- Other kinds of work, such as marketing, audio or data entry, use the general list of 5.
- The mobile app list has no login or backend decision.
- One phrase such as "60-second promo video" can fill only one decision, so the goal and the length can swap between runs.
- Words like "old" are not on the vague-word list, so "it looks old" gets no question.
- When a vague word is inside the goal quote and the quote is mostly that word (for example "I need a modern logo"), the goal shows Unclear but has no question of its own. The question is asked under the word's own decision. The score does not change.
- Words are still judged without context. The home decision of a word is fixed in a table, so "easy" in "easy to expand" is read as a design word, and a point with a vague word from another decision stays Confirmed if it has 3 other real words, even when the word changes its meaning. The guard counts words, it does not understand them.
- Only the first vague word of a decision gets its own Unclear point. If a Confirmed point has "clean" and "user-friendly" and another has "modern", the design question asks about "modern" only.

## Briefback: the client's reply

After the first analysis, the client writes back. I paste the reply under the draft and press Add reply. One AI call matches it to the decisions that are still open (Unclear or Missing). The AI returns only answers with a category and an exact quote from the reply. My code checks every quote against the reply text with the same quote check as for the first request, and then works out the status itself: vague words, soft wording and a budget with no amount still make an answer Unclear. A decision that gets a Confirmed answer becomes Confirmed, its earlier question goes away, and the score and the Scopesense chips update. The page shows a line such as "Reply 1 answered 2 open decisions: Pages or features, Deadline", tags each point with the text it came from, and marks the quotes in the request and in each reply. Nothing is sent to the client.

The server stores nothing and does not log the texts. With each reply, my browser sends the earlier texts and the earlier points back to my own server. The server checks every earlier point again against the text it came from, so a changed or invented point is dropped. A reply goes through the privacy filter like the first request. The AI sees only the new reply and the list of open decisions, not the earlier texts. Replies use the same rate limit as the first request. I can add up to 5 replies of up to 6,000 characters each, 20,000 characters in total. These numbers are in the tweakable block of `backend/main.py`. If I edited the draft by hand, the page asks before adding a reply, because the rebuilt draft replaces my edits.

On 12 December 2026 I ran this example locally with the real AI. The first request was "Build a modern website quickly." and the reply was "5 pages: home, about, services, contact, blog. Need it by 15 Jan. Something clean and nice." Pages and deadline became Confirmed, the score went from 0 of 9 to 2 of 9, and "clean and nice" stayed Unclear. An empty reply could not be sent, a reply that answered nothing changed nothing, and a reply with an email and a phone number reached the AI only as placeholders.

Known limits of Briefback:

- A reply fills open decisions only. If the client changes an earlier answer, for example a new budget, the earlier Confirmed point stays and I have to edit the draft myself. The page says so.
- A bare answer like "yes" may be missed. The AI sees the reply and the open decisions, not the earlier texts, so it cannot know which question a "yes" belongs to.
- The AI picks the category of each answer. The category is the one AI output that is not checked by code, so I review it.
- The page keeps the replies. If I refresh the page, they are gone.
- The Back button leaves the app and loses the results, because nothing is stored.
- Quotes are checked against the pasted reply only. Details in an attachment are not read. Links are flagged, not read (see the link flag below).

## Link flag

Flagged, not read: if the first request has a link (text that starts with http://, https:// or www.), the page shows a small note under the Scopesense card, and the questions for the client get one more question per link. The flag does not read the link. I never open it, and the AI does not see or decide anything about it. It also changes no point, status or score.

How it works: plain code in `backend/links.py`. Trailing punctuation (. , ) ; ! and a few more) is cut off, repeats are removed, and at most 3 links are kept. Only the first request is checked, not the replies. `/api/analyze` and `/api/reply` return the links in a `links` list. The link is found in the original text. Numbers inside a link, such as a phone number in a wa.me link, are hidden from the AI like any other number, and emails inside a link are hidden too. The page and the question show the original link with the real digits.

## Privacy

The privacy filter hides emails, phone numbers, card numbers and account numbers before anything is sent to the AI, and puts them back afterwards. Account numbers are caught when the text labels them (for example "account number" or "a/c") or when they are 10 or more digits. Names are not filtered, so the page asks users to remove them first. The text is sent to Google's Gemini, with Groq as a backup. On Gemini's unpaid tier, Google may use submitted text to improve its products, and human reviewers may read it, so it is best not to paste anything that should not be shared. Groq's documentation says it does not retain inference data by default (I checked this on 7 December 2026). The same is true for a client's reply. The text is not stored and is never written to the server logs.

## Tech stack

- Back end: Python and FastAPI
- Front end: React and Vite
- AI: Gemini, with Groq as a backup, called over plain HTTP
- No login and no database
- Built for free hosting, so the first request after a quiet spell can take up to 30 seconds while the server wakes up. The page says so while it waits.

## Models used

Gemini gemini-3.5-flash-lite is tried first, gemini-3.1-flash-lite second, and Groq openai/gpt-oss-120b is the last fallback. The model names are settings and can be changed with environment variables. On 7 December 2026 the live server's answers came from the Groq fallback in my checks, while Gemini works when I run the same code locally with the same model names. I did not find the cause. On 12 December 2026, three live checks were answered by gemini-3.5-flash-lite. I have not found out why the 7 December answers came from Groq.

## Reliability

The AI is asked for its most repeatable answer, but results can still differ between runs and between models. For Gemini I send a fixed seed and leave the temperature at its default, because Google advises that for Gemini 3 models. For Groq I send temperature 0 and a fixed seed. Both providers treat the seed as a best effort. The values are in the settings block of `backend/providers.py`. Fixed seeds reduce the variation between runs on the same text, but do not remove it.

## Tested on real posts

I pasted seven real public freelance posts into the live site, with names and contact details removed. I pasted only the description, not the budget header. Every quote the page marked was found in the pasted text.

| Post | Type the AI picked | Score |
|---|---|---|
| Instagram Reel video | Video | 5 of 9 |
| Logo and branding | Design | 3 of 8 |
| B2B blog writing | Writing | 4 of 9 |
| Thin mobile app request | Mobile app | 2 of 9 |
| Detailed mobile app request | Mobile app | 2 of 9 |
| Complete website request | Website | 0 of 9 |
| E-commerce store | Website | 2 of 9 |

What went wrong in these posts was judgment, not quotes. They led to these changes, each in plain code with tests:

- Soft wording in a heading or before a colon, such as "Nice-to-have (but flexible)" above a bullet list, now also covers the bullets after it.
- A Deadline point needs a sign of a time (a digit, a date or a time word). "Please share your estimated cost and timeline" was read as a deadline, because the client was asking me for a timeline.
- A vague word now lowers a point only when it belongs to that point's own decision. Before, one word such as "modern" lowered every point it appeared in, and the complete website post scored 0 of 9.
- The logo post counted "until it feels right" as Confirmed revisions. A revisions point is now Confirmed only with a count, and open-ended wording is Unclear, with the question "How many rounds of changes would you like included?".

Known limits: the vague-word list has a few fixed exception phrases ("fast-loading", "quick check-ins", "loads quickly" and "clean code" wording), but other cases such as "respond quickly" are still flagged, and vague words are otherwise not judged in context. A style word on a request that uses the general list gets a Scope question ("What do you mean by ..."), but the general list has no style decision, so there is no style-specific question asking for examples. Details behind a link are flagged, not read. The score can differ by about 2 points when the same text is analysed twice, because the AI picks different points each time. Check the draft before sending anything to a client.

I then retested on three public posts and four short test texts on my local version, and compared the three posts and two of the short texts with the live version from before the change. "fast-loading", "quick check-ins" and "clean, well-commented code" are no longer flagged, while "done fast" and "as soon as we agree" still are.

I also tried letting the AI judge vague words in context on a separate branch. It wrongly confirmed a genuinely vague "done fast", so I did not ship it.

## Not built

- The Round 2 idea of choosing the main request as the scope quote was tried on 20 runs. It gained one run (16 to 17 of 20) and made the video platform decision worse (filled in 3 of 4 runs before, 0 of 4 after), so it was not shipped.
- A rule to confirm "done" from a list of deliverables wrongly confirmed "done" from a list of pages on the bakery example, so it was not shipped.

## Limits

A request can be up to 6,000 characters. Each person (IP address) can make 10 requests a minute, and all people together 60. Replies use the same limits and the extra ones listed under Briefback. If the AI services are all busy, the page says so and keeps the text in the box. If the server does not answer for 150 seconds, the page gives up and says so. The limits are in the settings block at the top of `backend/main.py` and `frontend/src/App.jsx`.

The page also has a "Try an example" button, which fills the box with a sample request and shows "Example added. Press Analyze." It does not run the analysis. There are 5 examples (a bakery website, a yoga studio app, a coffee roastery logo, a language course video and accounting blog articles). Each press shows a random one, with no repeat until all 5 have been shown. After the fifth, the order is shuffled again, and the new round never starts with the example shown last. The first press of a page load is random too. The examples are in one list at the top of `frontend/src/examples.js`.

## Run it locally

What I used: Python 3.11.9 (the version in `backend/.python-version`) and Node 24 with npm 11. The Python packages are pinned in `backend/requirements.txt`. I have not tried other versions.

Two terminal windows are needed. The commands below are for PowerShell on Windows. Under them are the macOS and Linux versions: same steps, I tested on Windows. I have not run them on macOS or Linux.

Back end, from `backend/` (Windows, PowerShell):

    python -m venv venv
    venv\Scripts\Activate.ps1
    pip install -r requirements.txt
    copy .env.example .env
    python -m uvicorn main:app --reload --port 8001

Back end on macOS or Linux (same steps; I tested on Windows):

    python3 -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt
    cp .env.example .env
    python -m uvicorn main:app --reload --port 8001

Open `backend/.env` and put at least one API key in it: `GEMINI_API_KEY` or `GROQ_API_KEY`. With both, Gemini is tried first and Groq is the fallback. The model names and `ALLOWED_ORIGINS` already have working defaults. The server starts without a key. If no key is set, the server prints "AI keys: GEMINI_API_KEY not set, GROQ_API_KEY not set." when it starts, and the page shows "No AI key is set on the server. Add GEMINI_API_KEY or GROQ_API_KEY to backend/.env and restart." when I press Analyze. Without keys only the tests work.

Front end, from `frontend/`, in a second window:

    npm install
    npm run dev

Then open http://localhost:5173. Use `localhost` and not `127.0.0.1`, because that is the only address the back end allows. The page finds the back end at http://127.0.0.1:8001. To use another address, copy `frontend/.env.example` to `frontend/.env` and change `VITE_API_URL`.

Tests: `python -m pytest` in `backend/` (with the virtual environment on) and `npm test` in `frontend/` (after `npm install`). Neither needs a network or a key. On my working copy I got 697 backend tests and 148 front end tests, all passing. I did not count them on a clean copy this time.

## Team

Lone Quill: Himavanth S, solo.
