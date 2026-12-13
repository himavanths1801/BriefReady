// Talks to the BriefReady back end. No React in this file, so it can be
// tested on its own with a fake fetch.

// ---------------------------------------------------------------------------
// SETTINGS I MAY WANT TO TWEAK
// ---------------------------------------------------------------------------
// Where the back end lives. Set VITE_API_URL in frontend/.env to change it.
export const DEFAULT_API_URL = 'http://127.0.0.1:8001'

// What the page shows when the back end cannot be reached at all.
export const UNREACHABLE_MESSAGE =
  'I could not reach the server. Please try again in a minute.'

// How long the page waits for an answer before it gives up. The server needs
// up to about 90 seconds in the worst case, and a sleeping free server up to
// about 50 more, so this is longer than both.
export const REQUEST_TIMEOUT_MS = 150000

// What the page shows when the server did not answer in that time.
export const TIMEOUT_MESSAGE =
  'The server is taking too long to answer. Please try again in a minute.'

// What the page shows for an error that does not have a message from me.
export const FALLBACK_MESSAGE =
  'Something went wrong. Please try again in a minute.'
// ---------------------------------------------------------------------------

export const API_URL = import.meta.env?.VITE_API_URL || DEFAULT_API_URL

// An error with a message that is safe and friendly to show on the page.
export class ApiError extends Error {
  constructor(message, code = 'unknown') {
    super(message)
    this.name = 'ApiError'
    this.code = code
  }
}

// Send JSON to the back end and return the answer. Throws ApiError, always
// with a message ready to show.
async function postJson(path, payload, { fetchFn, baseUrl, timeoutMs = REQUEST_TIMEOUT_MS }) {
  // Without a limit, a server that never answers would keep the page waiting
  // for ever, with every button switched off.
  const controller = new AbortController()
  let timedOut = false
  const timer = setTimeout(() => {
    timedOut = true
    controller.abort()
  }, timeoutMs)

  try {
    let response
    try {
      response = await fetchFn(`${baseUrl}${path}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
        signal: controller.signal,
      })
    } catch {
      throw timedOut
        ? new ApiError(TIMEOUT_MESSAGE, 'timeout')
        : new ApiError(UNREACHABLE_MESSAGE, 'unreachable')
    }

    let data = null
    try {
      data = await response.json()
    } catch {
      data = null
    }
    if (timedOut) throw new ApiError(TIMEOUT_MESSAGE, 'timeout')

    if (!response.ok) {
      const message = typeof data?.message === 'string' ? data.message : FALLBACK_MESSAGE
      const code = typeof data?.error === 'string' ? data.error : 'unknown'
      throw new ApiError(message, code)
    }
    if (data === null || typeof data !== 'object') {
      throw new ApiError(FALLBACK_MESSAGE, 'bad_response')
    }
    return data
  } finally {
    clearTimeout(timer)
  }
}

// Send the pasted text. Returns the result from the back end.
// Throws ApiError, always with a message ready to show.
export async function analyzeText(
  text,
  { fetchFn = (...args) => fetch(...args), baseUrl = API_URL, timeoutMs } = {},
) {
  return postJson('/api/analyze', { text }, { fetchFn, baseUrl, timeoutMs })
}

// Send a client's reply. `texts` is the first request, the earlier replies,
// then the new reply last. `points` are the points of the result on the page;
// the back end checks them again against the texts. Returns the new result.
// Throws ApiError, always with a message ready to show.
export async function replyTo(
  { projectType, texts, points },
  { fetchFn = (...args) => fetch(...args), baseUrl = API_URL, timeoutMs } = {},
) {
  return postJson(
    '/api/reply',
    { project_type: projectType, texts, points },
    { fetchFn, baseUrl, timeoutMs },
  )
}

// The silent wake-up call. The result and any error are ignored on purpose.
export async function wakeUp(
  { fetchFn = (...args) => fetch(...args), baseUrl = API_URL } = {},
) {
  try {
    await fetchFn(`${baseUrl}/api/health`)
  } catch {
    // Nothing to do. This call is only there to wake the server up.
  }
}
