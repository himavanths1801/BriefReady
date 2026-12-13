import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import { LinkNote, ScopesenseCard } from './Scopesense.jsx'
import { scopesenseCard } from './results.js'

// a decision is {name, state}; a plain name is a decision that is not confirmed
const brief = (names) =>
  names.map((n, index) =>
    typeof n === 'string' ? { key: `k${index}`, name: n, state: 'missing' } : { key: `k${index}`, ...n },
  )
const render = (type, size, names) =>
  renderToStaticMarkup(<ScopesenseCard card={scopesenseCard(type, size, brief(names))} />)

// the text of every <li>, in order
// the visible name of every <li>, in order (check mark and hidden text removed)
const chips = (html) =>
  [...html.matchAll(/<li[^>]*>(.*?)<\/li>/g)].map((m) =>
    m[1].replace(/<svg.*?<\/svg>/g, '').replace(/<span class="visually-hidden">.*?<\/span>/g, ''),
  )
const items = (html) => [...html.matchAll(/<li[^>]*>(.*?)<\/li>/g)].map((m) => m[0])

describe('ScopesenseCard', () => {
  it('shows the heading, the type line and the count line', () => {
    const html = render('design', 8, ['Goal or use', 'Deadline'])
    expect(html).toContain('<h2 class="scopesense-heading">Scopesense: decisions checked</h2>')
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
    expect(html).toContain('<li class="scopesense-chip">Goal<span')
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

  it('renders the Video card with its label and 9 chips', () => {
    const names = ['Goal', 'Length and number of videos', 'Footage, script and music', 'Style direction',
      'Platform and format', 'Deadline', 'Budget', 'Revisions', 'What "done" means']
    const html = render('video', 9, names)
    expect(html).toContain('Project type: Video project')
    expect(html).toContain('9 decisions checked')
    expect(chips(html)).toHaveLength(9)
  })

  it('renders the Writing card with its label and 9 chips', () => {
    const names = ['Goal', 'Kind of piece and length', 'Topic and sources', 'Tone and audience',
      'Deadline', 'Budget', 'Revisions', 'What "done" means', 'What the client supplies']
    const html = render('writing', 9, names)
    expect(html).toContain('Project type: Writing project')
    expect(html).toContain('9 decisions checked')
    expect(chips(html)).toHaveLength(9)
  })

  it('falls back to General for a label it does not know', () => {
    const html = render('podcast', 5, ['Scope', 'Deadline', 'Budget', 'Content', 'What "done" means'])
    expect(html).toContain('Project type: no specific type found, general checklist')
    expect(html).not.toContain('podcast')
    expect(chips(html)).toHaveLength(5)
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

// Real checklist data: the same shape the server sends in `brief`.
const D = (name, state) => ({ name, state })
const runs = {
  none: [D('Goal', 'missing'), D('Deadline', 'unclear'), D('Budget', 'missing')],
  some: [D('Goal', 'confirmed'), D('Deadline', 'unclear'), D('Budget', 'confirmed'), D('Content', 'missing')],
  all: [D('Goal', 'confirmed'), D('Deadline', 'confirmed'), D('Budget', 'confirmed')],
}
const confirmedCount = (html) => items(html).filter((li) => li.includes('is-confirmed')).length
const draw = (decisions) =>
  renderToStaticMarkup(
    <ScopesenseCard card={scopesenseCard('website', decisions.length, decisions.map((d, i) => ({ key: `k${i}`, ...d })))} />,
  )
// N is what the score counts: decisions with a Confirmed point. The server
// puts exactly those decisions in state "confirmed" in the brief.
const nOfScore = (decisions) => decisions.filter((d) => d.state === 'confirmed').length

describe('ScopesenseCard confirmed chips', () => {
  it.each(Object.entries(runs))('fills as many chips as the score counts (%s)', (_, decisions) => {
    expect(confirmedCount(draw(decisions))).toBe(nOfScore(decisions))
  })

  it('has 0 filled chips when nothing is confirmed, and all filled when all are', () => {
    expect(confirmedCount(draw(runs.none))).toBe(0)
    expect(confirmedCount(draw(runs.all))).toBe(3)
  })

  it('does not fill a decision that has only Unclear points', () => {
    const html = draw([D('Deadline', 'unclear')])
    expect(confirmedCount(html)).toBe(0)
    expect(html).toContain(' not confirmed yet')
  })

  it('fills a decision that has a Confirmed point, even with an Unclear one too', () => {
    // the server says "confirmed" when a decision has any Confirmed point
    const html = draw([D('Budget', 'confirmed')])
    expect(confirmedCount(html)).toBe(1)
  })

  it('adds hidden text after each name: confirmed or not confirmed yet', () => {
    const lis = items(draw(runs.some))
    expect(lis[0]).toContain('<span class="visually-hidden"> confirmed</span>')
    expect(lis[1]).toContain('<span class="visually-hidden"> not confirmed yet</span>')
    expect(lis[2]).toContain('<span class="visually-hidden"> confirmed</span>')
    expect(lis[3]).toContain('<span class="visually-hidden"> not confirmed yet</span>')
  })

  it('puts the check mark on confirmed chips only', () => {
    const lis = items(draw(runs.some))
    expect(lis.map((li) => li.includes('<svg'))).toEqual([true, false, true, false])
  })

  it('keeps the visible names and their order, and the list structure', () => {
    const html = draw(runs.some)
    expect(chips(html)).toEqual(['Goal', 'Deadline', 'Budget', 'Content'])
    expect(html).toContain('<ul class="scopesense-list" role="list" aria-label="Decisions checked">')
  })

  it('shows the key line once, under the chips, and nothing else', () => {
    const html = draw(runs.some)
    expect(html.match(/scopesense-key/g)).toHaveLength(1)
    expect(html).toContain("Filled = confirmed from the client&#x27;s own words")
    expect(html.indexOf('</ul>')).toBeLessThan(html.indexOf('scopesense-key'))
  })

  it('shows no chips and no key line when the server sent no decisions', () => {
    const html = renderToStaticMarkup(<ScopesenseCard card={scopesenseCard('website', 9, [])} />)
    expect(html).toContain('9 decisions checked')
    expect(html).not.toContain('<ul')
    expect(html).not.toContain('scopesense-key')
  })
})

describe('LinkNote', () => {
  it('shows nothing when there are no links', () => {
    expect(renderToStaticMarkup(<LinkNote links={[]} />)).toBe('')
    expect(renderToStaticMarkup(<LinkNote links={undefined} />)).toBe('')
    expect(renderToStaticMarkup(<LinkNote links={null} />)).toBe('')
  })

  it('shows the note and the link text for one link', () => {
    const html = renderToStaticMarkup(<LinkNote links={['https://example.com/a']} />)
    expect(html).toContain(
      'This request has a link. BriefReady cannot read what is behind it. Ask the client to paste those details.',
    )
    expect(html).toContain('https://example.com/a')
  })

  it('shows every link and says links when there are several', () => {
    const html = renderToStaticMarkup(<LinkNote links={['https://a.example.com', 'www.b.example.com']} />)
    expect(html).toContain('This request has links.')
    expect(html).toContain('https://a.example.com')
    expect(html).toContain('www.b.example.com')
  })

  it('shows a link as plain text, not as something to click', () => {
    const html = renderToStaticMarkup(<LinkNote links={['https://example.com/a']} />)
    expect(html).not.toContain('<a ')
  })

  it('does not run a link that looks like html', () => {
    const html = renderToStaticMarkup(<LinkNote links={['https://x.com/<b>']} />)
    expect(html).not.toContain('<b>')
  })
})
