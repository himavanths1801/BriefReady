import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import App from './App.jsx'

const html = renderToStaticMarkup(<App />)
const text = html.replace(/<[^>]+>/g, ' ').replace(/&#x27;/g, "'").replace(/\s+/g, ' ')

describe('first page', () => {
  it('shows four steps, ending with the client reply', () => {
    expect(html.match(/class="step-number"/g)).toHaveLength(4)
    expect(text).toContain('3 Review and copy')
    expect(text).toContain("4 Paste the client's reply")
  })

  it('does not show the example line before the example is used', () => {
    expect(html).not.toContain('Example added. Press Analyze.')
  })
})

describe('privacy notice', () => {
  it('keeps every fact', () => {
    expect(text).toContain('AI service (Google Gemini, or Groq if Gemini is busy)')
    expect(text).toContain('Emails, phone numbers, card numbers and account numbers are hidden first')
    expect(text).toContain('Names are not hidden, so please leave out private details')
    expect(text).toContain('I store nothing')
    expect(text).toContain("On Gemini's unpaid tier, Google may use submitted text to improve its products, and human reviewers may read it")
  })
})
