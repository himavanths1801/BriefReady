import { describe, expect, it } from 'vitest'
import { EXAMPLE_REQUEST } from './examples.js'

// This number must match MAX_CHARS in App.jsx. It is written out here so the
// test does not have to load the React page.
const MAX_CHARS = 6000

describe('EXAMPLE_REQUEST', () => {
  it('is not empty', () => {
    expect(typeof EXAMPLE_REQUEST).toBe('string')
    expect(EXAMPLE_REQUEST.trim()).not.toBe('')
  })

  it('is under the size limit', () => {
    expect(EXAMPLE_REQUEST.length).toBeLessThan(MAX_CHARS)
  })

  it('contains an email address, so the privacy filter is used', () => {
    expect(EXAMPLE_REQUEST).toContain('priya@example.com')
  })
})
