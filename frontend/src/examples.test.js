import { describe, expect, it } from 'vitest'
import { EXAMPLES, EXAMPLE_REQUEST, createExamplePicker } from './examples.js'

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

// A random function that gives the same numbers every time.
function seeded(seed) {
  let state = seed
  return () => {
    state = (state * 1664525 + 1013904223) % 4294967296
    return state / 4294967296
  }
}

describe('EXAMPLES', () => {
  it('has 5 examples, with the bakery request unchanged as one of them', () => {
    expect(EXAMPLES).toHaveLength(5)
    expect(EXAMPLES).toContain(
      'Hi, I run a small bakery in Pune and need a modern website. It should have a menu page, an about page and a contact form. Budget is around Rs 40,000. I want it to look clean and be done quickly. You can reach me at priya@example.com or 98765 43210.',
    )
    expect(EXAMPLE_REQUEST).toBe(EXAMPLES[0])
  })

  it('has no duplicates and nothing empty', () => {
    expect(new Set(EXAMPLES).size).toBe(EXAMPLES.length)
    EXAMPLES.forEach((text) => expect(text.trim()).not.toBe(''))
  })

  it('keeps every example under the size limit', () => {
    EXAMPLES.forEach((text) => expect(text.length).toBeLessThan(MAX_CHARS))
  })

  it('has the other four examples as I wrote them', () => {
    expect(EXAMPLES[1]).toContain('yoga studio')
    expect(EXAMPLES[1]).toContain('\u20B91,50,000')
    expect(EXAMPLES[2]).toContain('https://example.com/portfolio')
    expect(EXAMPLES[3]).toContain('60-second promo video')
    expect(EXAMPLES[4]).toContain('\u20B93,000 per article')
  })
})

describe('createExamplePicker', () => {
  const press = (next, times) => Array.from({ length: times }, () => next())

  it('shows all 5 once each in the first 5 presses', () => {
    const next = createExamplePicker(seeded(1))
    const first = press(next, 5)
    expect(new Set(first).size).toBe(5)
    expect([...first].sort()).toEqual([...EXAMPLES].sort())
  })

  it('does not repeat inside a round, over many rounds and seeds', () => {
    for (let seed = 1; seed <= 50; seed += 1) {
      const next = createExamplePicker(seeded(seed))
      for (let round = 0; round < 6; round += 1) {
        expect(new Set(press(next, 5)).size).toBe(5)
      }
    }
  })

  it('never starts a new round with the example shown last', () => {
    for (let seed = 1; seed <= 200; seed += 1) {
      const next = createExamplePicker(seeded(seed))
      let last = press(next, 5)[4]
      for (let round = 0; round < 5; round += 1) {
        const roundShown = press(next, 5)
        expect(roundShown[0]).not.toBe(last)
        last = roundShown[4]
      }
    }
  })

  it('swaps the first example when the shuffle would repeat the last one', () => {
    // with two examples: the first shuffle gives [b, a] (random 0), the second
    // would give [a, b] (random 0.999), which starts with the last one shown (a)
    const numbers = [0, 0.999]
    const next = createExamplePicker(() => numbers.shift(), ['a', 'b'])
    expect(press(next, 2)).toEqual(['b', 'a'])
    expect(press(next, 2)).toEqual(['b', 'a'])
  })

  it('makes the first press random, not always the bakery', () => {
    const firsts = new Set()
    for (let seed = 1; seed <= 60; seed += 1) firsts.add(createExamplePicker(seeded(seed))())
    expect(firsts.size).toBeGreaterThan(1)
    expect([...firsts].some((text) => text !== EXAMPLES[0])).toBe(true)
  })

  it('uses the random function it is given, and Math.random by default', () => {
    const calls = []
    const next = createExamplePicker(() => {
      calls.push(1)
      return 0.5
    })
    next()
    expect(calls.length).toBeGreaterThan(0)
    const byDefault = createExamplePicker()
    expect(EXAMPLES).toContain(byDefault())
  })

  it('works with a list of one example', () => {
    const next = createExamplePicker(seeded(3), ['only'])
    expect(press(next, 3)).toEqual(['only', 'only', 'only'])
  })
})
