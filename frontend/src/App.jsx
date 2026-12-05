import { useEffect, useRef, useState } from 'react'
import { analyzeText, wakeUp } from './api.js'

// ---------------------------------------------------------------------------
// SETTINGS I MAY WANT TO TWEAK
// ---------------------------------------------------------------------------
const MAX_CHARS = 6000 // must match MAX_CHARS in backend/main.py
const SLOW_AFTER_MS = 8000 // after this, say the server is waking up
const READING_MESSAGE = 'Reading your request...'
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

  async function handleAnalyze() {
    setRunning(true)
    setSlow(false)
    setResult(null)
    setError('')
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

      <button type="button" onClick={handleAnalyze} disabled={!canAnalyze}>
        Analyze
      </button>

      {running && <p role="status">{slow ? WAKING_MESSAGE : READING_MESSAGE}</p>}
      {error && <p role="alert">{error}</p>}

      {result && (
        <section>
          <h2>Result</h2>
          <p>
            Clarivue score: {result.score.text} ({result.score.colour})
          </p>
          <p>Project type: {result.project_type}</p>
          <h3>Points</h3>
          {result.points.length === 0 ? (
            <p>No points found.</p>
          ) : (
            <ul>
              {result.points.map((point, index) => (
                <li key={index}>
                  <strong>{point.label}</strong> · {point.category} · {point.status}
                  <br />
                  “{point.quote}”
                </li>
              ))}
            </ul>
          )}
        </section>
      )}
    </main>
  )
}
