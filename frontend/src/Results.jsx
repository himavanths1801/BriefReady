import { useEffect, useLayoutEffect, useRef, useState } from 'react'
import {
  blocksEdited,
  blocksFromResult,
  buildCopyAll,
  categoryName,
  groupPoints,
  markQuotes,
  projectTypeLabel,
  scopesenseCard,
  sourceCards,
  sourceTag,
  tryCopy,
} from './results.js'
import { CheckCircleIcon, CheckIcon, MinusIcon, QuestionIcon } from './icons.jsx'
import { LinkNote, ScopesenseCard } from './Scopesense.jsx'

// ---------------------------------------------------------------------------
// SETTINGS I MAY WANT TO TWEAK
// ---------------------------------------------------------------------------
const COPIED_MS = 2000 // how long a button says "Copied"
const MAX_CHARS = 6000 // must match MAX_CHARS in backend/main.py
const MAX_REPLIES = 5 // must match MAX_REPLIES in backend/main.py
const REPLY_NOTE =
  'A reply fills open decisions only. If the client changes an earlier answer, edit the brief yourself.'
const EDITED_WARNING =
  'Adding a reply rebuilds the brief and replaces your edits. Add reply anyway?'
const COPY_FAILED_MESSAGE = 'Could not copy. Select the text and copy it yourself.'

// The three editable blocks, in the order they are shown and copied.
const BLOCKS = [
  { key: 'brief', title: 'Brief' },
  { key: 'checklist', title: 'Checklist' },
  { key: 'questions', title: 'Questions for the client' },
]
// ---------------------------------------------------------------------------

function countText(n, suffix = '') {
  return `${n} ${n === 1 ? 'item' : 'items'}${suffix}`
}

// One group of points: a heading with an icon and a count, then each point
// or "None". The icon and the word say the status, not just the colour.
function PointGroup({ kind, title, icon, points, brief, showSource }) {
  return (
    <div className={`point-group point-group-${kind}`}>
      <h3>
        {icon}
        <span className="group-title">{title}</span>
        {points.length > 0 && <span className="group-count">{countText(points.length)}</span>}
      </h3>
      {points.length === 0 ? (
        <p className="group-empty">None</p>
      ) : (
        <ul>
          {points.map((point, index) => (
            <li key={index} className="point-item">
              <strong>{point.label}</strong>{' '}
              <span className="point-category">
                ({categoryName(point.category, brief)})
              </span>
              {showSource && <span className="point-source">{sourceTag(point)}</span>}
              <blockquote>
                “<span className={`mark-${kind}`}>{point.quote}</span>”
              </blockquote>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}

// A text box that grows and shrinks to fit its text, so it never scrolls
// inside. The height is set again when the text changes, when the box first
// appears and when the window width changes (wrapped lines change).
function DraftTextarea({ id, value, onChange }) {
  const ref = useRef(null)

  function fit() {
    const box = ref.current
    if (!box) return
    box.style.height = 'auto'
    // scrollHeight leaves out the borders, and the box includes them.
    const borders = box.offsetHeight - box.clientHeight
    box.style.height = `${box.scrollHeight + borders}px`
  }

  useLayoutEffect(fit, [value])

  useEffect(() => {
    window.addEventListener('resize', fit)
    return () => window.removeEventListener('resize', fit)
  }, [])

  return <textarea ref={ref} id={id} rows={1} value={value} onChange={onChange} />
}

// Shows one finished result. The three text blocks can be edited. The edits
// live only in this component. When a new request starts, App removes this
// component, so the old result and the edits are gone.
export default function Results({
  result,
  texts,
  note,
  onAddReply,
  replyRunning,
  replyWaking,
  replyError,
}) {
  const hasReplies = texts.length > 1
  const [replyText, setReplyText] = useState('')
  const [blocks, setBlocks] = useState(() => blocksFromResult(result))
  // Which button was pressed last, and what happened: { target, status }
  const [copyState, setCopyState] = useState(null)
  const timer = useRef(null)
  const topRef = useRef(null)
  const addReplyRef = useRef(null)

  useEffect(() => () => clearTimeout(timer.current), [])

  // When the results appear (after Analyze, and after each reply), move focus
  // to them. The button that was pressed is switched off while it works, so
  // without this a keyboard user would be sent back to the top of the page.
  useEffect(() => {
    topRef.current?.focus()
  }, [])

  // If adding a reply failed, put focus back on the button for another try.
  useEffect(() => {
    if (replyError) addReplyRef.current?.focus()
  }, [replyError])

  async function copy(target, text) {
    clearTimeout(timer.current)
    const worked = await tryCopy(text)
    setCopyState({ target, status: worked ? 'copied' : 'failed' })
    if (worked) {
      timer.current = setTimeout(() => setCopyState(null), COPIED_MS)
    }
  }

  function isCopied(target) {
    return copyState?.target === target && copyState.status === 'copied'
  }

  function buttonLabel(target, normal) {
    return isCopied(target) ? (
      <>
        <CheckIcon /> Copied
      </>
    ) : (
      normal
    )
  }

  function failureNote(target) {
    const failed = copyState?.target === target && copyState.status === 'failed'
    return failed ? (
      <span role="alert" className="copy-failed">
        {COPY_FAILED_MESSAGE}
      </span>
    ) : null
  }

  const replyTooLong = replyText.length > MAX_CHARS
  const canReply = replyText.trim() !== '' && !replyTooLong && !replyRunning
  const replyLimitReached = texts.length - 1 >= MAX_REPLIES

  // Ask once if the three boxes were edited, because the rebuilt brief
  // replaces them. If nothing was edited, add the reply straight away.
  function handleReply() {
    if (blocksEdited(blocks, result) && !window.confirm(EDITED_WARNING)) return
    onAddReply(replyText)
  }

  const groups = groupPoints(result.points)

  const { n, m, colour, text } = result.score
  const scopesense = scopesenseCard(result.project_type, m, result.brief)

  return (
    <section className="results" id="results-top" ref={topRef} tabIndex={-1}>
      {note && (
        <p className="reply-result-note" role="status">
          {note}
        </p>
      )}
      <div className="summary-row">
        <div className="score-summary">
          <div className="score-top">
            <h2 className="score-heading">
              Clarivue score: {text}{' '}
              <span className={`score-pill score-${colour}`}>{colour}</span>
            </h2>
            <p className="project-type">
              Project type: <strong>{projectTypeLabel(result.project_type)}</strong>
            </p>
          </div>
          <div
            className={`score-meter score-${colour}`}
            role="img"
            aria-label={`${n} of ${m}, ${colour}`}
          >
            {Array.from({ length: m }, (_, i) => (
              <span key={i} className={i < n ? 'segment filled' : 'segment'} />
            ))}
          </div>
          <div className="score-foot">
            <p>How many key decisions the client has settled.</p>
            <span className="jump-links">
              <a className="jump-link" href="#your-draft">
                Jump to draft
              </a>
              <a className="jump-link" href="#client-reply">
                Jump to the client's reply
              </a>
            </span>
          </div>
        </div>
        <ScopesenseCard card={scopesense} />
        <LinkNote links={result.links} />
      </div>

      <div className="marked-request-slot">
        {texts[0] && (
          <>
            <h2 className="section-heading">
              {hasReplies ? 'The request and replies, with quotes marked' : 'Your request, with quotes marked'}
            </h2>
            <p className="quote-legend">
              <span>
                <span className="mark-confirmed">Confirmed</span> said clearly
              </span>
              <span>
                <span className="mark-unclear">Unclear</span> said, but vague
              </span>
            </p>
            {sourceCards(texts, result.points).map((card) => (
              <div key={card.source} className="marked-source">
                {hasReplies && <h3 className="source-label">{card.label}</h3>}
                <div className="marked-card">
                  {markQuotes(card.text, card.points).map((piece, index) =>
                    piece.kind ? (
                      <span key={index} className={`mark-${piece.kind}`}>
                        {piece.text}
                      </span>
                    ) : (
                      piece.text
                    ),
                  )}
                </div>
              </div>
            ))}
          </>
        )}
      </div>

      <h2 className="section-heading">What the client said</h2>
      <div className="point-groups">
        <PointGroup
          kind="confirmed"
          title="Confirmed"
          icon={<CheckCircleIcon />}
          points={groups.confirmed}
          brief={result.brief}
          showSource={hasReplies}
        />
        <PointGroup
          kind="unclear"
          title="Unclear"
          icon={<QuestionIcon />}
          points={groups.unclear}
          brief={result.brief}
          showSource={hasReplies}
        />
        <div className="point-group point-group-missing">
          <h3>
            <MinusIcon />
            <span className="group-title">Missing</span>
            {result.missing.length > 0 && (
              <span className="group-count">{countText(result.missing.length, ', no quotes')}</span>
            )}
          </h3>
          {result.missing.length === 0 ? (
            <p className="group-empty">None</p>
          ) : (
            <ul className="missing-list">
              {result.missing.map((item) => (
                <li key={item.key}>{item.name}</li>
              ))}
            </ul>
          )}
        </div>
      </div>

      <h2 id="your-draft" className="section-heading">
        Your draft
      </h2>
      <p className="draft-note">
        You can edit these. Your changes stay on this page. Check everything
        before you send anything to the client.
      </p>
      <div className="draft-card">
        {BLOCKS.map(({ key, title }) => (
          <div key={key} className="block draft-block">
            <div className="draft-head">
              <label htmlFor={`block-${key}`}>{title}</label>
              <button
                type="button"
                className={isCopied(key) ? 'copy-button copied' : 'copy-button'}
                onClick={() => copy(key, blocks[key])}
              >
                {buttonLabel(key, 'Copy')}
              </button>
            </div>
            <DraftTextarea
              id={`block-${key}`}
              value={blocks[key]}
              onChange={(event) => setBlocks({ ...blocks, [key]: event.target.value })}
            />
            {failureNote(key)}
            {key === 'questions' && (
              <p className="draft-note after-questions">
                Sent these questions? Paste the client's answer in the reply box below.
              </p>
            )}
          </div>
        ))}
        <div className="block copy-all">
          <button
            type="button"
            className={isCopied('all') ? 'copy-button copied' : 'copy-button'}
            onClick={() => copy('all', buildCopyAll(blocks))}
          >
            {buttonLabel('all', 'Copy all')}
          </button>
          {failureNote('all')}
        </div>
      </div>

      <h2 id="client-reply" className="section-heading">
        When the client answers, paste the reply here
      </h2>
      {replyLimitReached ? (
        <p className="draft-note">
          That is the most replies I can add ({MAX_REPLIES}). Press Start over to begin a new
          request.
        </p>
      ) : (
        <div className="input-card reply-card">
          <p className="draft-note">
            Paste what the client wrote back. I match it to the decisions that are still open.{' '}
            {REPLY_NOTE}
          </p>
          <label htmlFor="reply">Client's reply</label>
          <textarea
            id="reply"
            rows={5}
            value={replyText}
            placeholder="Paste the client's reply here."
            onChange={(event) => setReplyText(event.target.value)}
          />
          <p className={replyTooLong ? 'counter counter-error' : 'counter'}>
            {replyText.length.toLocaleString('en-US')} / {MAX_CHARS.toLocaleString('en-US')}
            {replyTooLong && ' (too long)'}
          </p>
          <div className="buttons button-row">
            <button
              type="button"
              className="primary-button"
              onClick={handleReply}
              disabled={!canReply}
              ref={addReplyRef}
            >
              Add reply
            </button>
          </div>
          {replyRunning && (
            <div className="status-message" role="status">
              <p className="status-title">
                {replyWaking
                  ? 'The server was asleep and is waking up. This can take up to 30 seconds.'
                  : "Reading the client's reply..."}
              </p>
              <div className="progress-bar">
                <span className="progress-segment" />
              </div>
              <p className="status-note">You can leave this page open. Your text is safe in the box.</p>
            </div>
          )}
          {replyError && (
            <p className="reply-error" role="alert">
              {replyError} Your reply is still in the box. Press Add reply to try again.
            </p>
          )}
        </div>
      )}
    </section>
  )
}
