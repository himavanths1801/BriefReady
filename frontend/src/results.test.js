import { describe, expect, it, vi } from 'vitest'
import {
  blocksFromResult,
  buildCopyAll,
  categoryName,
  groupPoints,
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
