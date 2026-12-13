// Keeps a slow answer from landing on a page that has moved on.
//
// Each request takes a number with start(). Start over, a new Analyze and
// "Try an example" call cancel(), which makes every earlier number old.
// When an answer comes back, the page only uses it if isCurrent(number) is
// still true. No React in this file, so it can be tested on its own.
export function createRequestGuard() {
  let current = 0
  return {
    start() {
      current += 1
      return current
    },
    cancel() {
      current += 1
    },
    isCurrent(number) {
      return number === current
    },
  }
}
