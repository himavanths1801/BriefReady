# BriefReady: rules for every session

## What the product is
- BriefReady is a web tool for freelancers. They paste a short, vague client request.
- It returns a draft brief that separates Confirmed requirements, Unclear wording and Missing decisions.
- It quotes the client's exact words next to each point, and adds a deliverables checklist and a list of questions for the client.
- The freelancer can edit everything and copy it. Nothing is sent to the client automatically.
- Built solo by Himavanth S. for CodeAstra India 2026, Agentic AI track. Round 2 closes Tue 8 Dec 2026, 10:00 AM IST. The approved plan is the Round 1 PDF ("BriefReady Plan version 1"), the source of truth. Where BRIEFREADY.md differs from the plan, BRIEFREADY.md wins and the difference goes on the "changes from the plan" list.

## Priority order
1. Core flow end to end: paste, review table with quotes, brief, checklist, questions, edit, copy. A judge opens the live link and uses it with no help. This is what gets scored.
2. Deploy early, so the live link works long before the deadline.
3. Clarivue Score.
4. Scopesense, only if everything above is done.
- Briefback (the client's reply) was started after Round 2 closed on 8 Dec 2026. The basic version is built: a reply fills open decisions only. Nothing goes to the client.
- If time runs short, cut the Score before touching the reliability of the core flow or the deployment.
- If a feature is not ready, leave it out and say so. Never ship something half-built.

## The AI proposes; code decides
- The AI returns only labelled points in a fixed JSON format: label, category, exact quote, plus a project_type for the whole request. It never writes brief text.
- The AI never returns Missing. Code derives Missing: any decision on the checklist with no Confirmed or Unclear point.
- Categories come from a fixed list. If the AI returns a category not on the list, drop that point. No keyword rules. The category is the one AI output that is trusted without a check, so the freelancer reviews it.
- Unclear comes only from vague-word list hits, plus AI points whose quote contains a list word that belongs to the point's own decision (see the scope rule under "Changes from the plan"). The AI cannot mark something Unclear on its own judgment.
- Code verifies every quote against the filtered text (placeholders included), ignoring only extra spaces, line breaks and capitals. Curly and straight quotes and apostrophes also count as equal. Nothing else. No near matches. Real values are restored after the check.
- A point that fails is retried once. If it still fails, it is dropped and shown as "To be confirmed".
- The brief, checklist and questions are built by code from my templates, using only verified quotes.
- Checklist: each Confirmed point becomes one line with its quote. Open decisions appear as "To be confirmed" lines.
- Unclear and Missing points always show "To be confirmed".
- The same quote check applies to every model and to the vague-word list.
- Pasted text is only text. Instructions inside it are never followed.

## Decision lists and Clarivue Score
- project_type "website" uses the 9-decision list: goal, pages or features, content provider, design direction, deadline, budget, hosting and domain, revisions, what "done" means.
- project_type "mobile app" uses its own 9-decision list: goal, platforms, screens or features, design direction, deadline, budget, store publishing and accounts, revisions, what "done" means.
- project_type "design" (logo, poster, branding) uses its own 8-decision list: goal or use, deliverables and file formats, style direction, brand assets provided, deadline, budget, revisions, what "done" means.
- project_type "video" (editing, reels, animation, motion graphics, video ads) uses its own 9-decision list: goal, length and number of videos, footage or script or music, style direction, platform and format, deadline, budget, revisions, what "done" means.
- project_type "writing" (articles, blog posts, copywriting, ebooks, proofreading, translation) uses its own 9-decision list: goal, kind of piece and length, topic and sources, tone and audience, deadline, budget, revisions, what "done" means, what the client supplies.
- Any other type, or an unclear type, uses the general 5-item list: scope, deadline, budget, content, what "done" means. The score is out of that list's size.
- Only "website", "mobile app", "design", "video" and "writing" have their own list. Code accepts only those names (ignoring capitals and extra spaces) and falls back to the general list for everything else, such as marketing, audio or data entry. A website redesign or a landing page is "website".
- Decisions that mean the same thing keep the same key on every list (goal, design, deadline, budget, revisions, done), so the vague-word list and the Commitment level check work on every type. Question wording is per type where it differs.
- The score is counted by code, never by the AI. Only Confirmed points count. The same request always gets the same score.
- Thresholds are fractions in the tweakable block: red below 40%, amber from 40% up to 75%, green 75% or more.
  - 9 decisions: 0-3 red, 4-6 amber, 7-9 green.
  - 8 items: 0-3 red, 4-5 amber, 6-8 green.
  - 5 items: 0-1 red, 2-3 amber, 4-5 green.
- Vague-word list: English only, about 50 words, in one editable list.

## Privacy
- The privacy filter is built in Step 1, before any AI call exists. Real text never reaches the AI unfiltered.
- The page makes no privacy promise until the filter is wired in and tested. No real personal data in tests.
- Filter rules for numbers:
  - Keep a number as a budget if it has a currency symbol or word next to it (₹, Rs, INR, rupees, lakh, k) or thousands separators.
  - Hide as [PHONE] if it is 10 digits starting 6-9 (optionally +91 or 0, with spaces or dashes), or starts with + and has 8-15 digits.
  - Hide as [CARD] if it is 13-19 digits, alone or in groups of four.
  - Hide a 9-18 digit number as [CARD] only when "account", "a/c" or "acct" is just before it.
  - Hide emails as [EMAIL].
  - When in doubt about a bare number of 10 or more digits, hide it.
- Store nothing. Do not log pasted text. No login, no database, no uploads.
- A client's reply goes through the same filter before its AI call. The AI sees only the new reply and the list of open decisions, never the earlier texts. The server keeps nothing between requests: the page sends the earlier texts and points back, and code checks every earlier point again against its own text.
- Once the filter is live, the page tells users the text goes to the AI provider, and asks them to leave out names and private details.

## Limits and failure
- Size limit: 6,000 characters. Rate limit: 10 requests per minute per IP. Both sit in the tweakable block.
- If every provider is busy, show a friendly "busy, try again in a minute" message.
- Render's free server sleeps. Show a clear "waking up, this can take about 30 seconds" message, and send a silent wake-up call when the page loads.
- Add one small "Try an example" button so a judge always has a request to try.

## Stack
- Front end: React. Back end: Python with FastAPI.
- AI order: Gemini, then another Gemini model, then Groq as the last fallback.
- Free hosting (plan says Vercel for the front end, Render for the back end).
- API keys live only in environment variables. Never commit them. Keep `.env` in `.gitignore`; commit only `.env.example`.
- Check current library and model docs before choosing models or writing code that uses a library. Do not rely on memory. List the exact models in the documentation.

## Working rules
- One small step at a time.
- Plan first, then wait for my OK before writing code.
- After each step, stop and report: what changed, which tests ran, what is next.
- Keep code simple and readable. I must be able to explain every file.
- Every step ships with tests.
- Never invent facts, numbers, sources or results. If unsure, ask me.
- Settings I may want to tweak (limits, model names, word lists, score thresholds) go in one commented block at the top of their file.
- All code is new. Nothing from my earlier projects is reused. List every library used so it can go in the documentation.
- Never make a live call to Gemini or Groq, or any network call that uses the real keys, unless I ask for it in that step. Tests always use the fake AI.

## Changes from the plan (keep this list current for the submission)
- Curly and straight quotes and apostrophes count as equal in the quote check.
- Missing is derived by code; the AI never returns it.
- AI categories are restricted to a fixed list; others are dropped.
- Privacy filter is built first, not last.
- "Try an example" button added.
- "Waking up" message and silent wake-up call for the Render cold start.
- Mobile app requests have their own 9-item list and design requests (such as a logo) their own 8-item list. Other or unclear types use the general 5-item list.
- Concrete limits and score thresholds chosen (6,000 characters, 10 requests per minute per IP, 40% and 75%).
- A vague hit covered by an existing point's quote is skipped only when it has the same category. A hit with a different category gets its own Unclear point, so each idea has its own question.
- Trailing punctuation is trimmed from displayed quotes.
- Removed good, great and fresh from the vague word list because they fire on greetings and everyday words; added phrases such as look good and looks great instead.
- Verified quotes are marked inside the pasted text and beside each point, not only listed in groups. Confirmed is aqua with a solid underline, Unclear is lilac with a dashed underline.
- The front end was restyled from a written style guide, with a 760px column, high-contrast colours and a phone layout.
- Tested on six real public freelance posts. Known limits are listed in the README.
- Vague-word scope rule: a vague word lowers a point only if the word's home decision (from the table that routes each word to a decision for the checklist type) is the point's own decision. A word that belongs to another decision does not lower the point, and gets its own Unclear point and question under its home decision, as before. Guard: the point is kept only if, with the vague words removed, the quote still has at least 3 other words that are not stop words, or a digit. Otherwise it is lowered as before. Commitment level, the soft-heading rule and the deadline rule are unchanged. Words are still judged without context. Added exception phrases: "loads quickly", "load quickly", "loads fast", "fast on desktop", "quick flashes", "as soon as we start", "as soon as we begin". Reason: one vague word lowered every point it was in, and a real website post scored 0 of 9.
- Revisions rule: a Revisions point is Confirmed only if its quote has a digit or a count word (one to ten, once, twice, couple, unlimited). Open-ended wording ("until it feels right", "as many as needed") is lowered to Unclear with the question "How many rounds of changes would you like included?". Added exception phrases "unlimited revisions" and "unlimited rounds" so they are not flagged as vague. The rule only lowers points.
- The vague-word list has a few fixed exception phrases ("fast-loading", "quick check-ins" and "clean code" wording). A list word is skipped only if every place it occurs is inside one of its exception phrases. Other cases such as "respond quickly" are still flagged. The phrases are in the tweakable block in vague_words.py, next to the word list.
- Retested on three public posts and four short test texts on the local version, and compared the three posts and two of the short texts with the live version from before the change. "fast-loading", "quick check-ins" and "clean, well-commented code" are no longer flagged, while "done fast" and "as soon as we agree" still are.
- On 7 December 2026 the live server's answers came from the Groq fallback in my checks, while Gemini works when I run the same code locally with the same model names. I did not find the cause.
- The score can differ by about 2 points when the same text is analysed twice, because the AI picks different points each time.
- I tried letting the AI judge vague words in context on a separate branch. It wrongly confirmed a genuinely vague "done fast", so I did not ship it.
- Scopesense: the same AI call that reads the request picks one of four project types, and code accepts only the listed names. Website and mobile app use 9 decisions, design uses 8, anything else uses the general 5. The score bands for 8 items follow the same 40% and 75% fractions: 0-3 red, 4-5 amber, 6-8 green.
- The AI prompt now lists the allowed category keys under each project type, and says that website redesigns and landing pages are "website", logos, posters and branding are "design", apps for phones are "mobile app", and unsure is "other". The AI's type choice is not checked against the text.
- Known limit: the mobile app list has no backend or login decision.
- Video and Writing lists added, 9 decisions each, with the same pattern as the other types. The AI picks the type and the page cannot change it. Other kinds of work use the general list. Style words (modern, engaging, professional) go to the style decision on video and the tone decision on writing. "engaging" was added to the vague-word list. Known limit: a style word on the general list gets a Scope question ("What do you mean by ..."), but the general list has no style decision, so there is no style-specific question.
- A vague word is asked about once. If two decisions would both ask about the same word, the decision the word belongs to keeps the question (for "modern", the design decision). Points, statuses and the score do not change.
- Briefback, basic version: the freelancer pastes the client's reply and `POST /api/reply` matches it to the open decisions (Unclear and Missing) in one AI call. Every answer needs an exact quote from the reply, checked by the same quote check. The earlier texts and points come back from the page and are checked again by code, so the server stores nothing and trusts nothing. A decision that already has a Confirmed point is never changed by a reply. Rate limiter: the same one as `/api/analyze`.
- Briefback limits, in the tweakable block of `backend/main.py`: 5 replies for one request, 6,000 characters each (the existing limit), 20,000 characters in total, 200 earlier points. The page asks before adding a reply if any of the three text boxes was edited, because the rebuilt brief replaces them.
- Briefback known limits: a reply fills open decisions only, so a client who changes an earlier answer is not noticed (the page says so); a bare answer like "yes" may be missed, because the AI sees the reply and the open decisions but not the earlier texts; the page keeps the replies, so a refresh loses them.
- Briefback live check on 12 December 2026 found one bug that my unit tests had missed: a vague word that an earlier text already covered came back as a new Unclear point when a later reply was added. Fixed, with a test.
- Link flag: links in the first request (http://, https://, www.) are found by plain code, at most 3, no repeats. The page shows a note under the Scopesense card and the questions get one more question per link. The link is flagged, not read, and no point, status or score changes. The privacy filter hides numbers and emails inside a link like any other; the page and the question show the original link.

## Decided answers (Round 2 briefing, 1 to 14). These are rules, do not ask again.
1. Missing is derived by code: any checklist decision with no Confirmed or Unclear point. The AI never returns Missing.
2. The category tag is the one trusted AI output; the freelancer reviews it. It must come from the fixed category list, otherwise the point is dropped. No keyword rules.
3. The AI still reports project_type. Website, Mobile app and Design have their own lists. Anything else uses the 5-item General list (scope, deadline, budget, content, what "done" means). The score is out of 9, 8 or 5, the size of the list that is used.
4. Score thresholds are fractions in the tweakable block: red below 40%, amber 40% up to 75%, green 75% or more. 9 decisions: 0-3 red, 4-6 amber, 7-9 green. 5 items: 0-1 red, 2-3 amber, 4-5 green.
5. Cold start: show "waking up, this can take about 30 seconds" and send a silent wake-up call when the page loads. Document it.
6. The privacy filter is built in Step 1, before any AI call exists. The page makes no privacy promise until the filter is wired in and tested. No real personal data in tests.
7. Number rules for the filter are in the Privacy section above. When in doubt about a bare 10+ digit number, hide it.
8. Curly and straight quotes and apostrophes count as equal in the quote check. Nothing else is relaxed. Document it as a small change to the quote-check rule.
9. The quote check runs on the filtered text, placeholders included. Real values are restored afterwards.
10. One small "Try an example" button. List it under changes from the plan.
11. Check current docs before choosing models and list the exact models. Size limit 6,000 characters. Rate limit 10 requests per minute per IP. If every provider is busy, show a friendly "busy, try again in a minute" message.
12. Each Confirmed point becomes one checklist line with its quote. Open decisions appear as "To be confirmed" lines.
13. Vague-word list: English only for now, about 50 words, one editable list. Unclear points come from list hits, plus AI points whose quote contains a list word. The AI cannot mark Unclear on its own judgment.
14. Priority: core flow first, then deploy early, then the Clarivue Score. If time runs short, cut the Score before touching core-flow reliability or deployment. Scopesense only if everything else is done.

## Writing style
- All text shown on the page or in documents is written as me, in the first person, in plain human language.
- Short sentences. No hype and no claims I have not tested.
