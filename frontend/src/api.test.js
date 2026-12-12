import { describe, expect, it, vi } from 'vitest'
import {
  ApiError,
  DEFAULT_API_URL,
  FALLBACK_MESSAGE,
  UNREACHABLE_MESSAGE,
  analyzeText,
  replyTo,
  wakeUp,
} from './api.js'

const BASE = 'http://test.invalid'

// A fake fetch answer. No network is used anywhere in these tests.
function reply(status, body) {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: async () => {
      if (body === undefined) throw new Error('not json')
      return body
    },
  }
}

describe('analyzeText', () => {
  it('sends the text and returns the result', async () => {
    const result = { project_type: 'website', score: { text: '0 of 9', colour: 'red' } }
    const fetchFn = vi.fn().mockResolvedValue(reply(200, result))

    const data = await analyzeText('Need a website', { fetchFn, baseUrl: BASE })

    expect(data).toEqual(result)
    expect(fetchFn).toHaveBeenCalledTimes(1)
    const [url, options] = fetchFn.mock.calls[0]
    expect(url).toBe(`${BASE}/api/analyze`)
    expect(options.method).toBe('POST')
    expect(options.headers['Content-Type']).toBe('application/json')
    expect(JSON.parse(options.body)).toEqual({ text: 'Need a website' })
  })

  it('throws the friendly message from the back end', async () => {
    const fetchFn = vi.fn().mockResolvedValue(
      reply(503, {
        error: 'ai_busy',
        message: 'The AI service is busy right now. Please try again in a minute.',
      }),
    )

    const error = await analyzeText('x', { fetchFn, baseUrl: BASE }).catch((e) => e)

    expect(error).toBeInstanceOf(ApiError)
    expect(error.message).toBe('The AI service is busy right now. Please try again in a minute.')
    expect(error.code).toBe('ai_busy')
  })

  it('says the server could not be reached when fetch fails', async () => {
    const fetchFn = vi.fn().mockRejectedValue(new TypeError('Failed to fetch'))

    const error = await analyzeText('x', { fetchFn, baseUrl: BASE }).catch((e) => e)

    expect(error).toBeInstanceOf(ApiError)
    expect(error.message).toBe(UNREACHABLE_MESSAGE)
    expect(error.message).toBe('I could not reach the server. Please try again in a minute.')
    expect(error.code).toBe('unreachable')
  })

  it('uses a fallback message for an error that is not in the back end format', async () => {
    const fetchFn = vi.fn().mockResolvedValue(reply(502, undefined))

    const error = await analyzeText('x', { fetchFn, baseUrl: BASE }).catch((e) => e)

    expect(error).toBeInstanceOf(ApiError)
    expect(error.message).toBe(FALLBACK_MESSAGE)
  })

  it('treats a success answer that is not JSON as an error', async () => {
    const fetchFn = vi.fn().mockResolvedValue(reply(200, undefined))

    const error = await analyzeText('x', { fetchFn, baseUrl: BASE }).catch((e) => e)

    expect(error).toBeInstanceOf(ApiError)
    expect(error.message).toBe(FALLBACK_MESSAGE)
  })
})

describe('wakeUp', () => {
  it('calls the health address', async () => {
    const fetchFn = vi.fn().mockResolvedValue(reply(200, { status: 'ok' }))
    await wakeUp({ fetchFn, baseUrl: BASE })
    expect(fetchFn).toHaveBeenCalledWith(`${BASE}/api/health`)
  })

  it('ignores any error', async () => {
    const fetchFn = vi.fn().mockRejectedValue(new TypeError('Failed to fetch'))
    await expect(wakeUp({ fetchFn, baseUrl: BASE })).resolves.toBeUndefined()
  })
})

describe('settings', () => {
  it('defaults to the back end on port 8001', () => {
    expect(DEFAULT_API_URL).toBe('http://127.0.0.1:8001')
  })
})

describe('replyTo', () => {
  const input = {
    projectType: 'website',
    texts: ['Build a website', 'Need it by 15 Jan.'],
    points: [{ label: 'x', category: 'design', quote: 'modern', source: 0 }],
  }

  it('sends the type, the texts and the points to /api/reply and returns the result', async () => {
    const result = { project_type: 'website', score: { text: '1 of 9', colour: 'red' } }
    const fetchFn = vi.fn().mockResolvedValue(reply(200, result))

    const data = await replyTo(input, { fetchFn, baseUrl: BASE })

    expect(data).toEqual(result)
    expect(fetchFn).toHaveBeenCalledTimes(1)
    const [url, options] = fetchFn.mock.calls[0]
    expect(url).toBe(`${BASE}/api/reply`)
    expect(options.method).toBe('POST')
    expect(options.headers['Content-Type']).toBe('application/json')
    expect(JSON.parse(options.body)).toEqual({
      project_type: 'website',
      texts: ['Build a website', 'Need it by 15 Jan.'],
      points: input.points,
    })
  })

  it('shows the message from the back end for a refused reply', async () => {
    const fetchFn = vi
      .fn()
      .mockResolvedValue(reply(400, { error: 'reply_empty', message: 'Please paste the reply.' }))
    const error = await replyTo(input, { fetchFn, baseUrl: BASE }).catch((e) => e)
    expect(error).toBeInstanceOf(ApiError)
    expect(error.message).toBe('Please paste the reply.')
    expect(error.code).toBe('reply_empty')
  })

  it('shows the busy message when every AI provider is busy', async () => {
    const fetchFn = vi
      .fn()
      .mockResolvedValue(reply(503, { error: 'ai_busy', message: 'The AI is busy.' }))
    const error = await replyTo(input, { fetchFn, baseUrl: BASE }).catch((e) => e)
    expect(error.message).toBe('The AI is busy.')
    expect(error.code).toBe('ai_busy')
  })

  it('shows the friendly message when the server cannot be reached', async () => {
    const fetchFn = vi.fn().mockRejectedValue(new TypeError('Failed to fetch'))
    const error = await replyTo(input, { fetchFn, baseUrl: BASE }).catch((e) => e)
    expect(error).toBeInstanceOf(ApiError)
    expect(error.message).toBe(UNREACHABLE_MESSAGE)
    expect(error.code).toBe('unreachable')
  })

  it('uses the fallback message when the error has no message of mine', async () => {
    const fetchFn = vi.fn().mockResolvedValue(reply(500, undefined))
    const error = await replyTo(input, { fetchFn, baseUrl: BASE }).catch((e) => e)
    expect(error.message).toBe(FALLBACK_MESSAGE)
  })

  it('rejects an answer that is not an object', async () => {
    const fetchFn = vi.fn().mockResolvedValue(reply(200, 'oops'))
    const error = await replyTo(input, { fetchFn, baseUrl: BASE }).catch((e) => e)
    expect(error.code).toBe('bad_response')
  })

  it('never puts the texts in the address', async () => {
    const fetchFn = vi.fn().mockResolvedValue(reply(200, {}))
    await replyTo(input, { fetchFn, baseUrl: BASE })
    expect(fetchFn.mock.calls[0][0]).toBe(`${BASE}/api/reply`)
  })
})
