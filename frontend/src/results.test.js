import { describe, expect, it, vi } from 'vitest'
import {
  answeredByReply,
  blocksEdited,
  blocksFromResult,
  buildCopyAll,
  categoryName,
  groupPoints,
  markQuotes,
  projectTypeLabel,
  replyNote,
  scopesenseCard,
  sourceCards,
  sourceLabel,
  sourceOf,
  sourceTag,
  tryCopy,
} from './results.js'

const point = (label, category, status, quote = 'q') => ({ label, category, status, quote })

describe('groupPoints', () => {
  it('splits points into confirmed and unclear, keeping their order', () => {
    const points = [
      point('A', 'goal', 'unclear'),
      point('B', 'budget', 'confirmed'),
      point('C', 'deadline', 'unclear'),
      point('D', 'content', 'confirmed'),
    ]
    const groups = groupPoints(points)
    expect(groups.confirmed.map((p) => p.label)).toEqual(['B', 'D'])
    expect(groups.unclear.map((p) => p.label)).toEqual(['A', 'C'])
  })

  it('gives empty groups when there are no points', () => {
    expect(groupPoints([])).toEqual({ confirmed: [], unclear: [] })
    expect(groupPoints(undefined)).toEqual({ confirmed: [], unclear: [] })
  })

  it('gives an empty group when every point has the other status', () => {
    const groups = groupPoints([point('A', 'goal', 'unclear')])
    expect(groups.confirmed).toEqual([])
    expect(groups.unclear).toHaveLength(1)
  })

  it('leaves out a point with any other status', () => {
    const groups = groupPoints([point('A', 'goal', 'missing'), point('B', 'goal', 'confirmed')])
    expect(groups.confirmed).toHaveLength(1)
    expect(groups.unclear).toHaveLength(0)
  })
})

describe('categoryName', () => {
  const brief = [
    { key: 'goal', name: 'Goal' },
    { key: 'pages_features', name: 'Pages or features' },
  ]

  it('finds the display name from the brief', () => {
    expect(categoryName('pages_features', brief)).toBe('Pages or features')
  })

  it('falls back to the key', () => {
    expect(categoryName('scope', brief)).toBe('scope')
    expect(categoryName('goal', undefined)).toBe('goal')
  })
})

describe('blocksFromResult', () => {
  it('takes the three blocks exactly as the back end sent them', () => {
    const result = { text: { brief: 'Draft brief\nGoal', checklist: 'List\n[ ] x', questions: 'Q\n1. y' } }
    expect(blocksFromResult(result)).toEqual({
      brief: 'Draft brief\nGoal',
      checklist: 'List\n[ ] x',
      questions: 'Q\n1. y',
    })
  })

  it('uses empty strings for anything missing', () => {
    expect(blocksFromResult({})).toEqual({ brief: '', checklist: '', questions: '' })
    expect(blocksFromResult({ text: { brief: 'B' } })).toEqual({
      brief: 'B', checklist: '', questions: '',
    })
  })
})

describe('buildCopyAll', () => {
  it('joins the three blocks in order with a blank line between them', () => {
    const blocks = { brief: 'Draft brief\nA', checklist: 'Checklist\nB', questions: 'Questions\nC' }
    expect(buildCopyAll(blocks)).toBe('Draft brief\nA\n\nChecklist\nB\n\nQuestions\nC')
  })

  it('uses the edited text', () => {
    const blocks = { brief: 'Draft brief\nMy own edit', checklist: 'c', questions: 'q' }
    expect(buildCopyAll(blocks).startsWith('Draft brief\nMy own edit\n\n')).toBe(true)
  })

  it('does not stack blank lines when a block ends with a line break', () => {
    const blocks = { brief: 'a\n\n', checklist: 'b\n', questions: 'c' }
    expect(buildCopyAll(blocks)).toBe('a\n\nb\n\nc')
  })
})

describe('tryCopy', () => {
  it('copies and returns true', async () => {
    const clipboard = { writeText: vi.fn().mockResolvedValue(undefined) }
    expect(await tryCopy('hello', clipboard)).toBe(true)
    expect(clipboard.writeText).toHaveBeenCalledWith('hello')
  })

  it('returns false when the browser blocks it', async () => {
    const clipboard = { writeText: vi.fn().mockRejectedValue(new Error('NotAllowedError')) }
    expect(await tryCopy('hello', clipboard)).toBe(false)
  })

  it('returns false when there is no clipboard', async () => {
    expect(await tryCopy('hello', undefined)).toBe(false)
    expect(await tryCopy('hello', {})).toBe(false)
  })

  it('returns false when writeText throws straight away', async () => {
    const clipboard = { writeText: () => { throw new Error('blocked') } }
    expect(await tryCopy('hello', clipboard)).toBe(false)
  })
})

describe('markQuotes', () => {
  const BAKERY =
    'Hi, I run a small bakery in Pune and need a modern website. It should have a menu page, an about page and a contact form. Budget is around Rs 40,000. I want it to look clean and be done quickly. You can reach me at priya@example.com or 98765 43210.'
  const BAKERY_POINTS = [
    point('Goal', 'goal', 'unclear', 'need a modern website'),
    point('Pages', 'pages_features', 'confirmed', 'It should have a menu page, an about page and a contact form'),
    point('Budget', 'budget', 'confirmed', 'Budget is around Rs 40,000'),
    point('Design', 'design', 'unclear', 'I want it to look clean and be done quickly'),
    point('quickly', 'deadline', 'unclear', 'quickly'),
  ]
  const join = (pieces) => pieces.map((p) => p.text).join('')
  const marked = (pieces) => pieces.filter((p) => p.kind).map((p) => [p.kind, p.text])

  it('marks a quote that is in the text', () => {
    const pieces = markQuotes('I need a logo today', [point('x', 'scope', 'confirmed', 'a logo')])
    expect(pieces).toEqual([
      { text: 'I need ', kind: null },
      { text: 'a logo', kind: 'confirmed' },
      { text: ' today', kind: null },
    ])
  })

  it('ignores capitals and keeps the original capitals in the piece', () => {
    const pieces = markQuotes('Budget IS around Rs 500', [point('b', 'budget', 'confirmed', 'budget is AROUND rs 500')])
    expect(marked(pieces)).toEqual([['confirmed', 'Budget IS around Rs 500']])
  })

  it('treats runs of spaces and tabs as equal', () => {
    const pieces = markQuotes('a  menu \t page here', [point('p', 'pages_features', 'confirmed', 'a menu page')])
    expect(marked(pieces)).toEqual([['confirmed', 'a  menu \t page']])
  })

  it('matches across line breaks', () => {
    const text = 'I need a menu\npage and\r\n\r\na form'
    const pieces = markQuotes(text, [point('p', 'pages_features', 'confirmed', 'menu page and a form')])
    expect(marked(pieces)).toEqual([['confirmed', 'menu\npage and\r\n\r\na form']])
    expect(join(pieces)).toBe(text)
  })

  it('treats curly and straight quotes and apostrophes as equal', () => {
    const text = 'It\u2019s a \u201Cmodern\u201D site'
    const a = markQuotes(text, [point('x', 'design', 'unclear', "It's a \"modern\" site")])
    expect(marked(a)).toEqual([['unclear', text]])
    const straight = 'It\'s a "modern" site'
    const b = markQuotes(straight, [point('x', 'design', 'unclear', 'It\u2019s a \u201Cmodern\u201D site')])
    expect(marked(b)).toEqual([['unclear', straight]])
  })

  it('does not match a quote inside a longer word', () => {
    const pieces = markQuotes('I need a website', [point('x', 'scope', 'confirmed', 'site')])
    expect(pieces).toEqual([{ text: 'I need a website', kind: null }])
  })

  it('skips the inside-a-word place and marks a later whole-word place', () => {
    const pieces = markQuotes('A website and a site', [point('x', 'scope', 'confirmed', 'site')])
    expect(marked(pieces)).toEqual([['confirmed', 'site']])
    expect(pieces[pieces.length - 1]).toEqual({ text: 'site', kind: 'confirmed' })
  })

  it('skips a quote that is not found', () => {
    const pieces = markQuotes('I need a logo', [point('x', 'scope', 'confirmed', 'a poster')])
    expect(pieces).toEqual([{ text: 'I need a logo', kind: null }])
  })

  it('marks only the first place when a quote appears twice', () => {
    const pieces = markQuotes('fast and fast', [point('x', 'deadline', 'unclear', 'fast')])
    expect(pieces).toEqual([
      { text: 'fast', kind: 'unclear' },
      { text: ' and fast', kind: null },
    ])
  })

  it('keeps marks apart when a space between them is in neither quote', () => {
    const pieces = markQuotes('abc def', [
      point('x', 'scope', 'confirmed', 'abc'),
      point('y', 'scope', 'confirmed', 'def'),
    ])
    expect(marked(pieces)).toEqual([['confirmed', 'abc'], ['confirmed', 'def']])
  })

  it('merges touching marks of the same kind into one stretch', () => {
    const pieces = markQuotes('abc,def', [
      point('x', 'scope', 'confirmed', 'abc,'),
      point('y', 'scope', 'confirmed', 'def'),
    ])
    expect(pieces).toEqual([{ text: 'abc,def', kind: 'confirmed' }])
  })

  it('keeps touching marks of different kinds as two pieces', () => {
    const pieces = markQuotes('abc,def', [
      point('x', 'scope', 'confirmed', 'abc,'),
      point('y', 'scope', 'unclear', 'def'),
    ])
    expect(pieces).toEqual([
      { text: 'abc,', kind: 'confirmed' },
      { text: 'def', kind: 'unclear' },
    ])
  })

  it('merges overlapping marks of the same kind into one stretch', () => {
    const pieces = markQuotes('one two three four', [
      point('x', 'scope', 'confirmed', 'one two three'),
      point('y', 'scope', 'confirmed', 'two three four'),
    ])
    expect(pieces).toEqual([{ text: 'one two three four', kind: 'confirmed' }])
  })

  it('makes the overlapping part Unclear when Confirmed and Unclear overlap', () => {
    const pieces = markQuotes('one two three four', [
      point('x', 'scope', 'confirmed', 'one two three'),
      point('y', 'scope', 'unclear', 'three four'),
    ])
    expect(pieces).toEqual([
      { text: 'one two ', kind: 'confirmed' },
      { text: 'three four', kind: 'unclear' },
    ])
  })

  it('gives the same answer whichever order the points come in', () => {
    const a = point('x', 'scope', 'confirmed', 'one two three')
    const b = point('y', 'scope', 'unclear', 'three four')
    expect(markQuotes('one two three four', [a, b])).toEqual(markQuotes('one two three four', [b, a]))
  })

  it('shows a quote inside a longer quote of the same kind as one mark', () => {
    const pieces = markQuotes('I want it quickly', [
      point('x', 'design', 'unclear', 'I want it quickly'),
      point('y', 'deadline', 'unclear', 'quickly'),
    ])
    expect(pieces).toEqual([{ text: 'I want it quickly', kind: 'unclear' }])
  })

  it('makes a Confirmed quote inside an Unclear quote Unclear', () => {
    const pieces = markQuotes('a clean and fast site', [
      point('x', 'design', 'unclear', 'a clean and fast site'),
      point('y', 'scope', 'confirmed', 'fast'),
    ])
    expect(pieces).toEqual([{ text: 'a clean and fast site', kind: 'unclear' }])
  })

  it('returns the whole text unmarked when there are no points', () => {
    expect(markQuotes('Hello there', [])).toEqual([{ text: 'Hello there', kind: null }])
    expect(markQuotes('Hello there', undefined)).toEqual([{ text: 'Hello there', kind: null }])
    expect(markQuotes('', [])).toEqual([])
  })

  it('ignores points with another status or no quote', () => {
    const pieces = markQuotes('Hello there', [
      { label: 'a', category: 'x', status: 'missing', quote: 'Hello' },
      { label: 'b', category: 'x', status: 'confirmed' },
    ])
    expect(pieces).toEqual([{ text: 'Hello there', kind: null }])
  })

  it('keeps < > & characters as plain text', () => {
    const text = 'Use <b>bold</b> & "quotes" > 5'
    const pieces = markQuotes(text, [point('x', 'scope', 'confirmed', '<b>bold</b> &')])
    expect(join(pieces)).toBe(text)
    expect(marked(pieces)).toEqual([['confirmed', '<b>bold</b> &']])
  })

  it('marks the bakery example', () => {
    const pieces = markQuotes(BAKERY, BAKERY_POINTS)
    expect(marked(pieces)).toEqual([
      ['unclear', 'need a modern website'],
      ['confirmed', 'It should have a menu page, an about page and a contact form'],
      ['confirmed', 'Budget is around Rs 40,000'],
      ['unclear', 'I want it to look clean and be done quickly'],
    ])
    expect(join(pieces)).toBe(BAKERY)
  })

  it('matches a quote that holds the restored email and phone', () => {
    const quote = 'reach me at priya@example.com or 98765 43210'
    const pieces = markQuotes(BAKERY, [point('c', 'goal', 'confirmed', quote)])
    expect(marked(pieces)).toEqual([['confirmed', quote]])
  })

  it('always joins back to the original text', () => {
    const cases = [
      ['', []],
      [BAKERY, BAKERY_POINTS],
      [BAKERY, [...BAKERY_POINTS].reverse()],
      ['Line one\n\n  Line two\t\tend', [point('x', 'scope', 'confirmed', 'one line two')]],
      ['It\u2019s "ok" <&>', [point('x', 'scope', 'unclear', "it's \"OK\"")]],
      ['aaa aaa aaa', [point('x', 'scope', 'confirmed', 'aaa'), point('y', 'scope', 'unclear', 'aaa aaa')]],
    ]
    for (const [text, points] of cases) {
      expect(join(markQuotes(text, points))).toBe(text)
    }
  })
})

describe('projectTypeLabel', () => {
  it('names the five project types and the general one', () => {
    expect(projectTypeLabel('website')).toBe('Website')
    expect(projectTypeLabel('mobile app')).toBe('Mobile app')
    expect(projectTypeLabel('design')).toBe('Design')
    expect(projectTypeLabel('video')).toBe('Video')
    expect(projectTypeLabel('writing')).toBe('Writing')
    expect(projectTypeLabel('other')).toBe('General')
  })

  it('ignores capitals and extra spaces', () => {
    expect(projectTypeLabel(' Mobile App ')).toBe('Mobile app')
    expect(projectTypeLabel('WEBSITE')).toBe('Website')
  })

  it('shows General for anything it does not know', () => {
    for (const value of ['banana', '', undefined, null, 42, ['design']]) {
      expect(projectTypeLabel(value)).toBe('General')
    }
  })
})

describe('scopesenseCard', () => {
  const names = (card) => card.items.map((item) => item.name)
  const brief = (names) => names.map((name, index) => ({ key: `k${index}`, name }))
  const WEBSITE = [
    'Goal',
    'Pages or features',
    'Content provider',
    'Design direction',
    'Deadline',
    'Budget',
    'Hosting and domain',
    'Revisions',
    'What "done" means',
  ]
  const APP = [
    'Goal',
    'Platforms',
    'Screens or features',
    'Design direction',
    'Deadline',
    'Budget',
    'Store publishing and accounts',
    'Revisions',
    'What "done" means',
  ]
  const DESIGN = [
    'Goal or use',
    'Deliverables and file formats',
    'Style direction',
    'Brand assets provided',
    'Deadline',
    'Budget',
    'Revisions',
    'What "done" means',
  ]
  const VIDEO = [
    'Goal',
    'Length and number of videos',
    'Footage, script and music',
    'Style direction',
    'Platform and format',
    'Deadline',
    'Budget',
    'Revisions',
    'What "done" means',
  ]
  const WRITING = [
    'Goal',
    'Kind of piece and length',
    'Topic and sources',
    'Tone and audience',
    'Deadline',
    'Budget',
    'Revisions',
    'What "done" means',
    'What the client supplies',
  ]
  const GENERAL = ['Scope', 'Deadline', 'Budget', 'Content', 'What "done" means']

  it('shows a website with 9 decisions, named in the order the server sent', () => {
    expect(scopesenseCard('website', 9, brief(WEBSITE))).toEqual({
      typeLine: 'Project type: Website project',
      countLine: '9 decisions checked',
      items: WEBSITE.map((name) => ({ name, confirmed: false })),
    })
  })

  it('shows a mobile app with 9 decisions', () => {
    const card = scopesenseCard('mobile app', 9, brief(APP))
    expect(card.typeLine).toBe('Project type: Mobile app project')
    expect(card.countLine).toBe('9 decisions checked')
    expect(names(card)).toEqual(APP)
  })

  it('shows a design request with 8 decisions', () => {
    const card = scopesenseCard('design', 8, brief(DESIGN))
    expect(card.typeLine).toBe('Project type: Design project')
    expect(card.countLine).toBe('8 decisions checked')
    expect(names(card)).toHaveLength(8)
    expect(names(card)[0]).toBe('Goal or use')
  })

  it('shows a video request with 9 decisions', () => {
    const card = scopesenseCard('video', 9, brief(VIDEO))
    expect(card.typeLine).toBe('Project type: Video project')
    expect(card.countLine).toBe('9 decisions checked')
    expect(names(card)).toEqual(VIDEO)
  })

  it('shows a writing request with 9 decisions', () => {
    const card = scopesenseCard('writing', 9, brief(WRITING))
    expect(card.typeLine).toBe('Project type: Writing project')
    expect(card.countLine).toBe('9 decisions checked')
    expect(names(card)).toEqual(WRITING)
  })

  it('ignores capitals and spaces in the video and writing types', () => {
    expect(scopesenseCard(' Video ', 9, brief(VIDEO)).typeLine).toBe('Project type: Video project')
    expect(scopesenseCard('WRITING', 9, brief(WRITING)).typeLine).toBe('Project type: Writing project')
  })

  it('says no specific type was found for the general list of 5', () => {
    const card = scopesenseCard('other', 5, brief(GENERAL))
    expect(card.typeLine).toBe('Project type: no specific type found, general checklist')
    expect(card.countLine).toBe('5 decisions checked')
    expect(names(card)).toEqual(GENERAL)
  })

  it('treats an unknown or missing type as the general list', () => {
    for (const type of ['banana', '', undefined, null, 42]) {
      const card = scopesenseCard(type, 5, brief(GENERAL))
      expect(card.typeLine).toBe('Project type: no specific type found, general checklist')
      expect(card.countLine).toBe('5 decisions checked')
    }
  })

  it('shows only the type and count when the server sent no decision names', () => {
    for (const noBrief of [undefined, null, [], 'x', [{ key: 'a' }, null, { name: '  ' }]]) {
      const card = scopesenseCard('design', 8, noBrief)
      expect(names(card)).toEqual([])
      expect(card.typeLine).toBe('Project type: Design project')
      expect(card.countLine).toBe('8 decisions checked')
    }
  })

  it('shows no card if the server sent no list size', () => {
    expect(scopesenseCard('website', undefined, brief(WEBSITE))).toBeNull()
    expect(scopesenseCard('website', null, brief(WEBSITE))).toBeNull()
  })

  it('ignores names that are not text but keeps the rest in order', () => {
    const card = scopesenseCard('website', 3, [{ name: 'Goal' }, { name: 5 }, { name: 'Budget' }])
    expect(names(card)).toEqual(['Goal', 'Budget'])
  })
})

describe('sources of points', () => {
  it('treats a point with no source as from the request', () => {
    expect(sourceOf({ quote: 'x' })).toBe(0)
    expect(sourceOf({ source: 2 })).toBe(2)
    expect(sourceOf({ source: -1 })).toBe(0)
    expect(sourceOf({ source: '1' })).toBe(0)
    expect(sourceOf(null)).toBe(0)
  })

  it('names the sources', () => {
    expect(sourceLabel(0)).toBe('The request')
    expect(sourceLabel(2)).toBe('Reply 2')
    expect(sourceTag({})).toBe('From the request')
    expect(sourceTag({ source: 1 })).toBe('From reply 1')
  })

  it('makes one card per text, each with only its own points', () => {
    const points = [
      { quote: 'modern', source: 0 },
      { quote: 'quickly' },
      { quote: 'by 15 Jan', source: 1 },
      { quote: 'two rounds', source: 2 },
    ]
    const cards = sourceCards(['Build a modern website quickly', 'Need it by 15 Jan', 'Two rounds'], points)
    expect(cards.map((c) => [c.source, c.label])).toEqual([
      [0, 'The request'],
      [1, 'Reply 1'],
      [2, 'Reply 2'],
    ])
    expect(cards[0].points.map((p) => p.quote)).toEqual(['modern', 'quickly'])
    expect(cards[1].points.map((p) => p.quote)).toEqual(['by 15 Jan'])
    expect(cards[2].points.map((p) => p.quote)).toEqual(['two rounds'])
    expect(cards[1].text).toBe('Need it by 15 Jan')
  })

  it('marks a reply with its own points and does not mark the request with them', () => {
    const cards = sourceCards(['Build a website', 'Need it by 15 Jan'], [
      { quote: 'by 15 Jan', status: 'confirmed', source: 1 },
    ])
    const marked = (card) => markQuotes(card.text, card.points).filter((p) => p.kind)
    expect(marked(cards[0])).toEqual([])
    expect(marked(cards[1]).map((p) => p.text)).toEqual(['by 15 Jan'])
  })

  it('gives no cards when there is no text', () => {
    expect(sourceCards(undefined, [])).toEqual([])
  })
})

describe('what a reply answered', () => {
  const brief = (states) => states.map(([key, name, state]) => ({ key, name, state }))
  const before = brief([
    ['goal', 'Goal', 'missing'],
    ['pages_features', 'Pages or features', 'missing'],
    ['deadline', 'Deadline', 'unclear'],
    ['budget', 'Budget', 'confirmed'],
  ])

  it('lists the decisions that became confirmed, in checklist order', () => {
    const after = brief([
      ['goal', 'Goal', 'missing'],
      ['pages_features', 'Pages or features', 'confirmed'],
      ['deadline', 'Deadline', 'confirmed'],
      ['budget', 'Budget', 'confirmed'],
    ])
    expect(answeredByReply(before, after)).toEqual(['Pages or features', 'Deadline'])
  })

  it('does not list a decision that was already confirmed', () => {
    expect(answeredByReply(before, before)).toEqual([])
  })

  it('does not list a decision that is still unclear', () => {
    const after = brief([
      ['goal', 'Goal', 'unclear'],
      ['pages_features', 'Pages or features', 'missing'],
      ['deadline', 'Deadline', 'unclear'],
      ['budget', 'Budget', 'confirmed'],
    ])
    expect(answeredByReply(before, after)).toEqual([])
  })

  it('copes with a missing brief', () => {
    expect(answeredByReply(undefined, undefined)).toEqual([])
    expect(answeredByReply(null, brief([['goal', 'Goal', 'confirmed']]))).toEqual(['Goal'])
  })

  it('says what a reply answered', () => {
    expect(replyNote(1, ['Pages or features', 'Deadline'])).toBe(
      'Reply 1 answered 2 open decisions: Pages or features, Deadline.',
    )
    expect(replyNote(2, ['Deadline'])).toBe('Reply 2 answered 1 open decision: Deadline.')
  })

  it('says so when a reply answered nothing', () => {
    expect(replyNote(3, [])).toBe('Reply 3 did not answer any open decision.')
  })

  it('matches the score: the number answered is the rise in N', () => {
    const after = brief([
      ['goal', 'Goal', 'confirmed'],
      ['pages_features', 'Pages or features', 'confirmed'],
      ['deadline', 'Deadline', 'unclear'],
      ['budget', 'Budget', 'confirmed'],
    ])
    const n = (b) => b.filter((x) => x.state === 'confirmed').length
    expect(answeredByReply(before, after)).toHaveLength(n(after) - n(before))
  })
})

describe('blocksEdited', () => {
  const result = { text: { brief: 'B', checklist: 'C', questions: 'Q' } }

  it('is false when nothing was changed', () => {
    expect(blocksEdited({ brief: 'B', checklist: 'C', questions: 'Q' }, result)).toBe(false)
  })

  it('is true when any one of the three boxes was changed', () => {
    expect(blocksEdited({ brief: 'B!', checklist: 'C', questions: 'Q' }, result)).toBe(true)
    expect(blocksEdited({ brief: 'B', checklist: 'C2', questions: 'Q' }, result)).toBe(true)
    expect(blocksEdited({ brief: 'B', checklist: 'C', questions: '' }, result)).toBe(true)
  })

  it('is false again if the edit is undone', () => {
    expect(blocksEdited({ brief: 'B', checklist: 'C', questions: 'Q' }, result)).toBe(false)
  })

  it('counts a missing box as empty', () => {
    expect(blocksEdited({}, { text: {} })).toBe(false)
    expect(blocksEdited({}, result)).toBe(true)
  })
})
