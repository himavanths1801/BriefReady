import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import { ScopesenseCard } from './Scopesense.jsx'
import { scopesenseCard } from './results.js'

const brief = (names) => names.map((name, index) => ({ key: `k${index}`, name }))
const render = (type, size, names) =>
  renderToStaticMarkup(<ScopesenseCard card={scopesenseCard(type, size, brief(names))} />)

// the text of every <li>, in order
const chips = (html) => [...html.matchAll(/<li[^>]*>(.*?)<\/li>/g)].map((m) => m[1])

describe('ScopesenseCard', () => {
  it('shows the heading, the type line and the count line', () => {
    const html = render('design', 8, ['Goal or use', 'Deadline'])
    expect(html).toContain('<h2 class="scopesense-heading">Scopesense</h2>')
    expect(html).toContain('Project type: Design project')
    expect(html).toContain('8 decisions checked')
  })

  it('renders one chip per decision, in the order the server sent', () => {
    const names = ['Goal', 'Platforms', 'Screens or features', 'Budget', 'Deadline']
    expect(chips(render('mobile app', 9, names))).toEqual(names)
  })

  it('renders the names as a list, so a screen reader reads a list', () => {
    const html = render('website', 9, ['Goal', 'Budget'])
    expect(html).toMatch(/<ul class="scopesense-list" role="list" aria-label="Decisions checked">/)
    expect(html.match(/<li /g)).toHaveLength(2)
    expect(html).toContain('<li class="scopesense-chip">Goal</li>')
  })

  it('renders 9, 8 and 5 chips for the three list sizes', () => {
    const nine = Array.from({ length: 9 }, (_, i) => `Decision ${i + 1}`)
    expect(chips(render('website', 9, nine))).toHaveLength(9)
    expect(chips(render('design', 8, nine.slice(0, 8)))).toHaveLength(8)
    expect(chips(render('other', 5, nine.slice(0, 5)))).toHaveLength(5)
  })

  it('shows only the type and count lines when there are no names', () => {
    for (const noBrief of [undefined, null, [], [{ key: 'a' }]]) {
      const html = renderToStaticMarkup(
        <ScopesenseCard card={scopesenseCard('design', 8, noBrief)} />,
      )
      expect(html).toContain('Project type: Design project')
      expect(html).toContain('8 decisions checked')
      expect(html).not.toContain('<ul')
      expect(html).not.toContain('<li')
    }
  })

  it('says no specific type was found for the general list', () => {
    const html = render('other', 5, ['Scope', 'Deadline', 'Budget', 'Content', 'What "done" means'])
    expect(html).toContain('Project type: no specific type found, general checklist')
    expect(html).toContain('5 decisions checked')
    expect(chips(html)).toHaveLength(5)
  })

  it('draws nothing when the server sent no list size', () => {
    expect(renderToStaticMarkup(<ScopesenseCard card={scopesenseCard('website', undefined, [])} />)).toBe('')
  })

  it('gives the chips no status class, so they are never red, amber or green', () => {
    const html = render('website', 9, ['Goal', 'Budget'])
    expect(html).not.toMatch(/red|amber|green|score-/)
  })
})
