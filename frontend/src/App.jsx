import { useEffect, useRef, useState } from 'react'
import { analyzeText, wakeUp } from './api.js'
import Results from './Results.jsx'
import { EXAMPLE_REQUEST } from './examples.js'

// ---------------------------------------------------------------------------
// SETTINGS I MAY WANT TO TWEAK
// ---------------------------------------------------------------------------
const MAX_CHARS = 6000 // must match MAX_CHARS in backend/main.py
const SLOW_AFTER_MS = 8000 // after this, say the server is waking up
const READING_MESSAGE = 'Reading your request...'
const PRIVACY_NOTICE =
  'Privacy: the text you paste is sent to an AI service (Google Gemini, or Groq if Gemini is busy). Emails, phone numbers and card numbers are hidden before it is sent. Names and addresses are not hidden. Free AI plans may use submitted text to improve their products, so please do not paste anything private. I do not store your text.'
const WAKING_MESSAGE =
  'The server was asleep and is waking up. This can take up to 30 seconds.'
// ---------------------------------------------------------------------------

export default function App() {
  const [text, setText] = useState('')
  const [running, setRunning] = useState(false)
  const [slow, setSlow] = useState(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const slowTimer = useRef(null)

  // The silent wake-up call. The result and any error are ignored.
  useEffect(() => {
    wakeUp()
  }, [])

  // Stop the timer if the page goes away while waiting.
  useEffect(() => () => clearTimeout(slowTimer.current), [])

  const tooLong = text.length > MAX_CHARS
  const canAnalyze = text.trim() !== '' && !tooLong && !running
  const showStartOver = text !== '' || result !== null || error !== ''

  // Remove the old result, the edited text, any error and the waking-up message.
  function clearOutput() {
    setResult(null)
    setError('')
    setSlow(false)
  }

  // Put the example in the box. It does not run the analysis. The old result
  // would no longer match the new text, so it is cleared.
  function handleExample() {
    clearOutput()
    setText(EXAMPLE_REQUEST)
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
    try {
      setResult(await analyzeText(text))
    } catch (err) {
      setError(err.message)
    } finally {
      clearTimeout(slowTimer.current)
      setRunning(false)
      setSlow(false)
    }
  }

  return (
    <main>
      <h1>BriefReady</h1>
      <p>
        Paste a short, vague client request. I will turn it into a draft brief
        that shows what is confirmed, what is unclear and what is missing.
      </p>

      <p>{PRIVACY_NOTICE}</p>

      <label htmlFor="request">Client request</label>
      <textarea
        id="request"
        rows={12}
        value={text}
        onChange={(event) => setText(event.target.value)}
      />
      <p>
        {text.length.toLocaleString('en-US')} / {MAX_CHARS.toLocaleString('en-US')}
        {tooLong && ' (too long)'}
      </p>

      <div className="buttons">
        <button type="button" onClick={handleAnalyze} disabled={!canAnalyze}>
          Analyze
        </button>
        <button type="button" onClick={handleExample} disabled={running}>
          Try an example
        </button>
        {showStartOver && (
          <button type="button" onClick={handleStartOver} disabled={running}>
            Start over
          </button>
        )}
      </div>

      {running && <p role="status">{slow ? WAKING_MESSAGE : READING_MESSAGE}</p>}
      {error && <p role="alert">{error}</p>}

      {result && <Results result={result} />}
    </main>
  )
}
