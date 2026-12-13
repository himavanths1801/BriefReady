import { describe, expect, it } from 'vitest'
import { createRequestGuard } from './requestGuard.js'

describe('createRequestGuard', () => {
  it('says the latest request is current', () => {
    const guard = createRequestGuard()
    const id = guard.start()
    expect(guard.isCurrent(id)).toBe(true)
  })

  it('makes a request old when the page starts over', () => {
    const guard = createRequestGuard()
    const id = guard.start()
    guard.cancel()
    expect(guard.isCurrent(id)).toBe(false)
  })

  it('makes an earlier request old when a new one starts', () => {
    const guard = createRequestGuard()
    const first = guard.start()
    const second = guard.start()
    expect(guard.isCurrent(first)).toBe(false)
    expect(guard.isCurrent(second)).toBe(true)
  })

  it('does not make a request current again after cancel and a new start', () => {
    const guard = createRequestGuard()
    const first = guard.start()
    guard.cancel()
    const second = guard.start()
    expect(guard.isCurrent(first)).toBe(false)
    expect(guard.isCurrent(second)).toBe(true)
  })

  it('keeps separate guards apart', () => {
    const a = createRequestGuard()
    const b = createRequestGuard()
    const id = a.start()
    b.cancel()
    expect(a.isCurrent(id)).toBe(true)
  })
})
