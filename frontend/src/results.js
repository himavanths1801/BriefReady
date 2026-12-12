// The logic behind the results page. No React in this file, so it can be
// tested on its own.

// Split the points into the two groups the page shows, keeping the order
// the back end sent them in. A point with any other status is left out.
export function groupPoints(points) {
  const groups = { confirmed: [], unclear: [] }
  for (const point of points ?? []) {
    if (point.status === 'confirmed') groups.confirmed.push(point)
    else if (point.status === 'unclear') groups.unclear.push(point)
  }
  return groups
}

// ---------------------------------------------------------------------------
// Marking the quotes inside the analyzed text.
//
// This mirrors the rule in backend/quote_check.py, so the page marks the same
// place the back end verified. Both texts are tidied the same small ways:
//   1. a run of spaces, tabs and line breaks counts as one space
//   2. capitals count as lowercase
//   3. curly quotes and apostrophes count as straight ones
// A quote must also start and end at the edge of a word, so "site" is not
// found inside "website". If a quote appears more than once, the first
// place is marked. Nothing else is relaxed, and no regex is used.
// ---------------------------------------------------------------------------
const CURLY_TO_STRAIGHT = {
  '‘': "'",
  '’': "'",
  '“': '"',
  '”': '"',
}

const LETTER_OR_DIGIT = /[\p{L}\p{N}]/u

// Tidy a text. Returns the tidy text and, for each tidy character, where it
// came from in the original text.
function tidy(text) {
  let chars = ''
  const positions = []
  let inSpaceRun = false
  for (let i = 0; i < text.length; i++) {
    let ch = text[i]
    if (/\s/.test(ch)) {
      if (!inSpaceRun) {
        chars += ' '
        positions.push(i)
        inSpaceRun = true
      }
      continue
    }
    inSpaceRun = false
    ch = CURLY_TO_STRAIGHT[ch] ?? ch
    for (const small of ch.toLowerCase()) {
      chars += small
      positions.push(i)
    }
  }
  return { chars, positions }
}

function atWordEdge(chars, start, end) {
  if (LETTER_OR_DIGIT.test(chars[start]) && start > 0 && LETTER_OR_DIGIT.test(chars[start - 1])) {
    return false
  }
  if (LETTER_OR_DIGIT.test(chars[end - 1]) && end < chars.length && LETTER_OR_DIGIT.test(chars[end])) {
    return false
  }
  return true
}

// Where the quote sits in the original text: [start, end) or null.
function findRange(quote, tidyText) {
  if (typeof quote !== 'string') return null
  const wanted = tidy(quote).chars.trim()
  if (!wanted) return null
  let start = tidyText.chars.indexOf(wanted)
  while (start !== -1) {
    const end = start + wanted.length
    if (atWordEdge(tidyText.chars, start, end)) {
      return [tidyText.positions[start], tidyText.positions[end - 1] + 1]
    }
    start = tidyText.chars.indexOf(wanted, start + 1)
  }
  return null
}

// Cut the analyzed text into pieces: [{ text, kind }], kind is null,
// "confirmed" or "unclear". The pieces joined are always the original text.
// A quote that cannot be found is skipped. Marks of the same kind that touch
// or overlap become one piece. Where Confirmed and Unclear overlap, the
// overlapping part is Unclear.
export function markQuotes(text, points) {
  if (typeof text !== 'string' || text === '') return []
  const tidyText = tidy(text)
  // 0 = not marked, 1 = confirmed, 2 = unclear, one entry per character.
  const kinds = new Array(text.length).fill(0)
  for (const point of points ?? []) {
    if (point?.status !== 'confirmed' && point?.status !== 'unclear') continue
    const range = findRange(point.quote, tidyText)
    if (!range) continue
    for (let i = range[0]; i < range[1]; i++) {
      if (point.status === 'unclear') kinds[i] = 2
      else if (kinds[i] === 0) kinds[i] = 1
    }
  }
  const names = [null, 'confirmed', 'unclear']
  const pieces = []
  let from = 0
  for (let i = 1; i <= text.length; i++) {
    if (i === text.length || kinds[i] !== kinds[from]) {
      pieces.push({ text: text.slice(from, i), kind: names[kinds[from]] })
      from = i
    }
  }
  return pieces
}

// The display name for a category key, like "pages_features" -> "Pages or
// features". The back end's brief lists every decision with its key and
// name, so the page does not need its own copy of the names.
// If the key is not found, the key itself is shown.
export function categoryName(key, brief) {
  const entry = (brief ?? []).find((item) => item.key === key)
  return entry ? entry.name : key
}

// The project type shown on the page. The back end sends one of "website",
// "mobile app", "design", "video", "writing" or "other". Anything else is
// shown as General, the same list the back end uses for it.
const PROJECT_TYPE_LABELS = {
  website: 'Website',
  'mobile app': 'Mobile app',
  design: 'Design',
  video: 'Video',
  writing: 'Writing',
}

export function projectTypeLabel(type) {
  if (typeof type !== 'string') return 'General'
  return PROJECT_TYPE_LABELS[type.trim().toLowerCase()] ?? 'General'
}

// What the Scopesense card shows. It uses only what the server sent: the
// project type, the size of the checklist (the M in "N of M") and the
// decisions in the brief, which come in checklist order. Nothing is guessed
// or hardcoded here.
// A decision is confirmed when the server says so: its brief state is
// "confirmed", which is the rule the score counts (at least one Confirmed
// point). So the confirmed chips always add up to the N in "N of M".
// Returns null if the server sent no list size. If it sent no names, `items`
// is empty and the card shows only two lines.
export function scopesenseCard(type, decisions, brief) {
  if (!Number.isFinite(decisions)) return null
  const label = projectTypeLabel(type)
  const typeLine =
    label === 'General'
      ? 'Project type: no specific type found, general checklist'
      : `Project type: ${label} project`
  const items = (Array.isArray(brief) ? brief : [])
    .filter((item) => typeof item?.name === 'string' && item.name.trim() !== '')
    .map((item) => ({ name: item.name, confirmed: item.state === 'confirmed' }))
  return { typeLine, countLine: `${decisions} decisions checked`, items }
}

// ---------------------------------------------------------------------------
// Briefback: a client's reply
// ---------------------------------------------------------------------------

// Which text a point came from: 0 is the first request, 1 is the first reply,
// and so on. A point with no source (the first analysis) is from the request.
export function sourceOf(point) {
  const source = point?.source
  return Number.isInteger(source) && source >= 0 ? source : 0
}

export function sourceLabel(source) {
  return source === 0 ? 'The request' : `Reply ${source}`
}

// The tag beside a point, such as "From reply 2".
export function sourceTag(point) {
  const source = sourceOf(point)
  return source === 0 ? 'From the request' : `From reply ${source}`
}

// One card of text for each source, each marked with its own points.
// `texts` is the first request, then the replies. Returns
// [{ source, label, text, points }], in order.
export function sourceCards(texts, points) {
  return (texts ?? []).map((text, source) => ({
    source,
    label: sourceLabel(source),
    text,
    points: (points ?? []).filter((point) => sourceOf(point) === source),
  }))
}

// The decisions a reply settled: the names of the decisions that are
// confirmed in the new brief and were not in the old one. The state comes
// from the server (the same rule the score counts).
export function answeredByReply(oldBrief, newBrief) {
  const was = new Set(
    (Array.isArray(oldBrief) ? oldBrief : [])
      .filter((item) => item?.state === 'confirmed')
      .map((item) => item.key),
  )
  return (Array.isArray(newBrief) ? newBrief : [])
    .filter((item) => item?.state === 'confirmed' && !was.has(item.key))
    .map((item) => item.name)
}

// The line shown above the results after a reply.
export function replyNote(replyNumber, names) {
  if (names.length === 0) return `Reply ${replyNumber} did not answer any open decision.`
  const count = names.length === 1 ? '1 open decision' : `${names.length} open decisions`
  return `Reply ${replyNumber} answered ${count}: ${names.join(', ')}.`
}

// True if any of the three text boxes was changed from what the server sent.
export function blocksEdited(blocks, result) {
  const original = blocksFromResult(result)
  return Object.keys(original).some((key) => (blocks?.[key] ?? '') !== original[key])
}

// The starting text for the three editable blocks, exactly as the back end
// sent it. Anything missing becomes an empty string.
export function blocksFromResult(result) {
  const text = result?.text ?? {}
  return {
    brief: text.brief ?? '',
    checklist: text.checklist ?? '',
    questions: text.questions ?? '',
  }
}

// The text for "Copy all": the three blocks in order, with a blank line
// between them. Each block already starts with its own heading line.
// It uses the blocks as they are now, so edits are included.
export function buildCopyAll(blocks) {
  return [blocks.brief, blocks.checklist, blocks.questions]
    .map((block) => (block ?? '').trimEnd())
    .join('\n\n')
}

// Put text on the clipboard. Returns true if it worked, false if the
// browser blocked it or has no clipboard. It never throws.
export async function tryCopy(text, clipboard = globalThis.navigator?.clipboard) {
  if (!clipboard || typeof clipboard.writeText !== 'function') return false
  try {
    await clipboard.writeText(text)
    return true
  } catch {
    return false
  }
}
