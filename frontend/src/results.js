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

// The display name for a category key, like "pages_features" -> "Pages or
// features". The back end's brief lists every decision with its key and
// name, so the page does not need its own copy of the names.
// If the key is not found, the key itself is shown.
export function categoryName(key, brief) {
  const entry = (brief ?? []).find((item) => item.key === key)
  return entry ? entry.name : key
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
