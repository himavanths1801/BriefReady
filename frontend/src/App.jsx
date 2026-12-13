import { useEffect, useRef, useState } from 'react'
import { analyzeText, replyTo, wakeUp } from './api.js'
import { answeredByReply, replyNote } from './results.js'
import { createRequestGuard } from './requestGuard.js'
import Results from './Results.jsx'
import { createExamplePicker } from './examples.js'
import { AlertIcon, InfoIcon, LogoMark } from './icons.jsx'

// ---------------------------------------------------------------------------
// SETTINGS I MAY WANT TO TWEAK
// ---------------------------------------------------------------------------
const MAX_CHARS = 6000 // must match MAX_CHARS in backend/main.py
const SLOW_AFTER_MS = 8000 // after this, say the server is waking up
const SOURCE_URL = 'https://github.com/himavanths1801/BriefReady'
const READING_MESSAGE = 'Reading your request...'
const PRIVACY_NOTICE =
  "Privacy: your text goes to an AI service (Google Gemini, or Groq if Gemini is busy). Emails, phone numbers, card numbers and account numbers are hidden first. Names are not hidden, so please leave out private details. I store nothing. On Gemini's unpaid tier, Google may use submitted text to improve its products, and human reviewers may read it."
const EXAMPLE_NOTE = 'Example added. Press Analyze.'
const WAKING_MESSAGE =
  'The server was asleep and is waking up. This can take up to 30 seconds.'
// ---------------------------------------------------------------------------

export default function App() {
  const [text, setText] = useState('')
  const [running, setRunning] = useState(false)
  const [slow, setSlow] = useState(false)
  const [result, setResult] = useState(null)
  // The text that was analyzed, kept when the analysis succeeds, so editing
  // the box afterwards does not change the marked card.
  const [analyzedText, setAnalyzedText] = useState('')
  const [error, setError] = useState('')
  // Briefback: the replies pasted so far, the line about the last one, and
  // the state of the reply that is being added.
  const [replies, setReplies] = useState([])
  const [note, setNote] = useState('')
  const [replyRunning, setReplyRunning] = useState(false)
  const [replyWaking, setReplyWaking] = useState(false)
  const [replyError, setReplyError] = useState('')
  // The small line shown after "Try an example", until the box is edited.
  const [exampleAdded, setExampleAdded] = useState(false)
  const slowTimer = useRef(null)
  const replySlowTimer = useRef(null)
  const analyzeRef = useRef(null)
  // One example per press, in random order, no repeat until all were shown.
  const nextExample = useRef(createExamplePicker())
  // Start over, a new Analyze and the example make any reply still on its way
  // old. Its answer is then ignored (see requestGuard.js).
  const guard = useRef(createRequestGuard())

  // The silent wake-up call. The result and any error are ignored.
  useEffect(() => {
    wakeUp()
  }, [])

  // Stop the timer if the page goes away while waiting.
  useEffect(
    () => () => {
      clearTimeout(slowTimer.current)
      clearTimeout(replySlowTimer.current)
    },
    [],
  )

  // After a reply is added, go back to the top of the review page.
  useEffect(() => {
    if (replies.length > 0) {
      document.getElementById('results-top')?.scrollIntoView({ block: 'start' })
    }
  }, [replies.length])

  // If the analysis failed, put focus back on the Analyze button. It was
  // switched off while it worked, so the focus would otherwise be lost.
  useEffect(() => {
    if (error) analyzeRef.current?.focus()
  }, [error])

  const tooLong = text.length > MAX_CHARS
  const canAnalyze = text.trim() !== '' && !tooLong && !running
  const showStartOver = text !== '' || result !== null || error !== ''

  // Remove the old result, the edited text, any error and the waking-up message.
  function clearOutput() {
    guard.current.cancel()
    setExampleAdded(false)
    clearTimeout(replySlowTimer.current)
    setReplyRunning(false)
    setResult(null)
    setAnalyzedText('')
    setError('')
    setSlow(false)
    setReplies([])
    setNote('')
    setReplyError('')
    setReplyWaking(false)
  }

  // Put the example in the box. It does not run the analysis. The old result
  // would no longer match the new text, so it is cleared.
  function handleExample() {
    clearOutput()
    setText(nextExample.current())
    setExampleAdded(true)
  }

  // Back to the start state.
  function handleStartOver() {
    clearOutput()
    setText('')
  }

  async function handleAnalyze() {
    setRunning(true)
    clearOutput()
    slowTimer.current = setTimeout(() => setSlow(true), SLOW_AFTER_MS)
    const sent = text
    try {
      const data = await analyzeText(sent)
      setResult(data)
      setAnalyzedText(sent)
    } catch (err) {
      setError(err.message)
    } finally {
      clearTimeout(slowTimer.current)
      setRunning(false)
      setSlow(false)
    }
  }

  // Add a client's reply. The earlier texts and points go back to the server,
  // which checks the points again. On success the new result replaces the
  // old one and the page shows what the reply answered. On failure the old
  // result stays.
  async function handleAddReply(replyText) {
    const id = guard.current.start()
    setReplyRunning(true)
    setReplyError('')
    replySlowTimer.current = setTimeout(() => setReplyWaking(true), SLOW_AFTER_MS)
    try {
      const data = await replyTo({
        projectType: result.project_type,
        texts: [analyzedText, ...replies, replyText],
        points: result.points,
      })
      // The page started over while the reply was on its way: drop the answer.
      if (!guard.current.isCurrent(id)) return
      const number = replies.length + 1
      setNote(replyNote(number, answeredByReply(result.brief, data.brief)))
      setReplies([...replies, replyText])
      setResult(data)
    } catch (err) {
      if (!guard.current.isCurrent(id)) return
      setReplyError(err.message)
    } finally {
      if (guard.current.isCurrent(id)) {
        clearTimeout(replySlowTimer.current)
        setReplyRunning(false)
        setReplyWaking(false)
      }
    }
  }

  return (
    <main>
      <header className="header">
        <div className="title-row">
          <LogoMark />
          <h1>BriefReady</h1>
        </div>
        <p className="lead">
          Paste a vague client request. Get a draft project brief that shows what
          is confirmed, unclear and missing.
        </p>
        <ol className="how-it-works">
          <li>
            <span className="step-number">1</span>Paste the request
          </li>
          <li>
            <span className="step-number">2</span>Analyze
          </li>
          <li>
            <span className="step-number">3</span>Review and copy
          </li>
          <li>
            <span className="step-number">4</span>Paste the client's reply
          </li>
        </ol>
      </header>

      <div className="privacy-notice">
        <InfoIcon />
        <p>
          <strong>Privacy:</strong>
          {PRIVACY_NOTICE.slice('Privacy:'.length)}
        </p>
      </div>

      <section className="input-card">
        <label htmlFor="request">Client request</label>
        <textarea
          id="request"
          rows={8}
          value={text}
          placeholder="Paste the message from your client here."
          onChange={(event) => {
            setText(event.target.value)
            setExampleAdded(false)
          }}
        />
        <p className={tooLong ? 'counter counter-error' : 'counter'}>
          {text.length.toLocaleString('en-US')} / {MAX_CHARS.toLocaleString('en-US')}
          {tooLong && ' (too long)'}
        </p>

        <div className="buttons button-row">
          <button
            type="button"
            className="primary-button"
            onClick={handleAnalyze}
            disabled={!canAnalyze}
            ref={analyzeRef}
          >
            Analyze
          </button>
          <button
            type="button"
            className="secondary-button"
            onClick={handleExample}
            disabled={running}
          >
            Try an example
          </button>
          {showStartOver && (
            <button
              type="button"
              className="text-button"
              onClick={handleStartOver}
              disabled={running}
            >
              Start over
            </button>
          )}
        </div>

        {exampleAdded && !running && (
          <p className="example-note" role="status">
            {EXAMPLE_NOTE}
          </p>
        )}

        {running && (
          <div className="status-message" role="status">
            <p className="status-title">{slow ? WAKING_MESSAGE : READING_MESSAGE}</p>
            <div className="progress-bar">
              <span className="progress-segment" />
            </div>
            <p className="status-note">
              You can leave this page open. Your text is safe in the box.
            </p>
          </div>
        )}
      </section>

      {error && (
        <div className="error-banner" role="alert">
          <AlertIcon />
          <div>
            <p className="error-message">{error}</p>
            <p className="error-note">
              Your text is still in the box. Press Analyze to try again.
            </p>
          </div>
        </div>
      )}

      {result && (
        <Results
          key={replies.length}
          result={result}
          texts={[analyzedText, ...replies]}
          note={note}
          onAddReply={handleAddReply}
          replyRunning={replyRunning}
          replyWaking={replyWaking}
          replyError={replyError}
        />
      )}

      <footer className="site-footer">
        Built for CodeAstra India 2026 ·{' '}
        <a href={SOURCE_URL}>Source code</a>
      </footer>
    </main>
  )
}
