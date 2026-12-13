import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import Results from './Results.jsx'

const RESULT = {
  project_type: 'website',
  provider_used: 'fake',
  points: [
    { label: 'Goal', category: 'goal', quote: 'modern website', status: 'unclear' },
    { label: 'Deadline', category: 'deadline', quote: 'by 15 Jan', status: 'confirmed' },
  ],
  dropped_count: 0,
  missing: [{ key: 'budget', name: 'Budget' }],
  score: { n: 1, m: 9, text: '1 of 9', colour: 'red' },
  brief: [
    { key: 'goal', name: 'Goal', state: 'unclear', text: 'Goal: “modern website” (To be confirmed)' },
    { key: 'deadline', name: 'Deadline', state: 'confirmed', text: 'Deadline: “by 15 Jan”' },
    { key: 'budget', name: 'Budget', state: 'missing', text: 'Budget: To be confirmed' },
  ],
  checklist: [{ key: 'goal', name: 'Goal', text: '[ ] Goal: To be confirmed' }],
  questions: [{ key: 'budget', name: 'Budget', kind: 'missing', text: 'What budget do you have in mind?' }],
  text: { brief: 'Draft brief', checklist: 'Deliverables checklist', questions: 'Questions for the client' },
}

const render = (result) =>
  renderToStaticMarkup(<Results result={result} texts={['Need a modern website by 15 Jan']} />)

// everything except the link note
const withoutNote = (html) => html.replace(/<div class="link-note".*?<\/ul><\/div>/s, '')

describe('link note on the results page', () => {
  it('shows the note only when the result has links', () => {
    expect(render({ ...RESULT, links: [] })).not.toContain('link-note')
    expect(render(RESULT)).not.toContain('link-note') // an older answer with no links field
    const html = render({ ...RESULT, links: ['https://example.com/a'] })
    expect(html).toContain('link-note')
    expect(html).toContain('This request has a link.')
    expect(html).toContain('https://example.com/a')
  })

  it('puts the note right after the Scopesense card', () => {
    const html = render({ ...RESULT, links: ['https://example.com/a'] })
    expect(html.indexOf('scopesense-card')).toBeLessThan(html.indexOf('link-note'))
  })

  it('leaves the score, the statuses and the chips the same with and without the note', () => {
    const plain = render({ ...RESULT, links: [] })
    const flagged = render({ ...RESULT, links: ['https://example.com/a'] })
    expect(flagged).toContain('Clarivue score: 1 of 9')
    expect(withoutNote(flagged)).toBe(plain)
  })
})

describe('focus after the results appear', () => {
  it('makes the results block focusable by code, so focus can move to it', () => {
    const html = render({ ...RESULT, links: [] })
    expect(html).toMatch(/<section class="results" id="results-top" tabindex="-1"/)
  })

  it('keeps the results block out of the Tab order', () => {
    expect(render({ ...RESULT, links: [] })).not.toMatch(/tabindex="0"/)
  })
})

describe('first-use wording', () => {
  const html = render({ ...RESULT, links: [] })

  it('has a jump link to the draft and one to the client reply, and the targets exist', () => {
    expect(html).toContain('href="#your-draft"')
    expect(html).toContain('href="#client-reply"')
    expect(html).toContain("Jump to the client&#x27;s reply")
    expect(html).toContain('id="client-reply"')
    expect(html).toContain('id="your-draft"')
  })

  it('explains the score and names the Scopesense card', () => {
    expect(html).toContain('How many key decisions the client has settled.')
    expect(html).toContain('Scopesense: decisions checked')
  })

  it('has the new reply heading and the line under the questions', () => {
    expect(html).toContain('When the client answers, paste the reply here')
    expect(html).toContain('Sent these questions? Paste the client&#x27;s answer in the reply box below.')
    expect(html.indexOf('block-questions')).toBeLessThan(html.indexOf('Sent these questions?'))
    expect(html.indexOf('Sent these questions?')).toBeLessThan(html.indexOf('id="client-reply"'))
  })

  it('keeps the order of the results', () => {
    const order = ['results-top', 'scopesense-card', 'marked-request-slot', 'What the client said', 'id="your-draft"', 'id="client-reply"']
    const at = order.map((x) => html.indexOf(x))
    expect(at).toEqual([...at].sort((a, b) => a - b))
    expect(at).not.toContain(-1)
  })
})
