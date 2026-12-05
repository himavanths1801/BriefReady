import { useEffect, useRef, useState } from 'react'
import {
  blocksFromResult,
  buildCopyAll,
  categoryName,
  groupPoints,
  tryCopy,
} from './results.js'

// ---------------------------------------------------------------------------
// SETTINGS I MAY WANT TO TWEAK
// ---------------------------------------------------------------------------
const COPIED_MS = 2000 // how long a button says "Copied"
const COPY_FAILED_MESSAGE = 'Could not copy. Select the text and copy it yourself.'

// The three editable blocks, in the order they are shown and copied.
const BLOCKS = [
  { key: 'brief', title: 'Brief' },
  { key: 'checklist', title: 'Checklist' },
  { key: 'questions', title: 'Questions for the client' },
]
// ---------------------------------------------------------------------------

// One group of points: a heading, then each point or "None".
function PointGroup({ title, points, brief }) {
  return (
    <div>
      <h3>{title}</h3>
      {points.length === 0 ? (
        <p>None</p>
      ) : (
        <ul>
          {points.map((point, index) => (
            <li key={index}>
              <strong>{point.label}</strong> ({categoryName(point.category, brief)})
              <blockquote>“{point.quote}”</blockquote>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}

// Shows one finished result. The three text blocks can be edited. The edits
// live only in this component. When a new request starts, App removes this
// component, so the old result and the edits are gone.
export default function Results({ result }) {
  const [blocks, setBlocks] = useState(() => blocksFromResult(result))
  // Which button was pressed last, and what happened: { target, status }
  const [copyState, setCopyState] = useState(null)
  const timer = useRef(null)

  useEffect(() => () => clearTimeout(timer.current), [])

  async function copy(target, text) {
    clearTimeout(timer.current)
    const worked = await tryCopy(text)
    setCopyState({ target, status: worked ? 'copied' : 'failed' })
    if (worked) {
      timer.current = setTimeout(() => setCopyState(null), COPIED_MS)
    }
  }

  function buttonLabel(target, normal) {
    const copied = copyState?.target === target && copyState.status === 'copied'
    return copied ? 'Copied' : normal
  }

  function failureNote(target) {
    const failed = copyState?.target === target && copyState.status === 'failed'
    return failed ? <span role="alert"> {COPY_FAILED_MESSAGE}</span> : null
  }

  const groups = groupPoints(result.points)

  return (
    <section>
      <h2>Result</h2>
      <p>
        Clarivue score: {result.score.text}{' '}
        <span className="colour-label">{result.score.colour}</span>
      </p>
      <p>Project type: {result.project_type}</p>

      <h2>What the client said</h2>
      <PointGroup title="Confirmed" points={groups.confirmed} brief={result.brief} />
      <PointGroup title="Unclear" points={groups.unclear} brief={result.brief} />
      <div>
        <h3>Missing</h3>
        {result.missing.length === 0 ? (
          <p>None</p>
        ) : (
          <ul>
            {result.missing.map((item) => (
              <li key={item.key}>{item.name}</li>
            ))}
          </ul>
        )}
      </div>

      <h2>Your draft</h2>
      <p>You can edit these. Your changes stay on this page.</p>
      {BLOCKS.map(({ key, title }) => (
        <div key={key} className="block">
          <label htmlFor={`block-${key}`}>{title}</label>
          <textarea
            id={`block-${key}`}
            rows={12}
            value={blocks[key]}
            onChange={(event) => setBlocks({ ...blocks, [key]: event.target.value })}
          />
          <button type="button" onClick={() => copy(key, blocks[key])}>
            {buttonLabel(key, 'Copy')}
          </button>
          {failureNote(key)}
        </div>
      ))}
      <div className="block">
        <button type="button" onClick={() => copy('all', buildCopyAll(blocks))}>
          {buttonLabel('all', 'Copy all')}
        </button>
        {failureNote('all')}
      </div>
    </section>
  )
}
