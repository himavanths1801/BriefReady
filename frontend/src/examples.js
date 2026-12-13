// The example requests for the "Try an example" button.
// ---------------------------------------------------------------------------
// SETTINGS I MAY WANT TO TWEAK
// ---------------------------------------------------------------------------
// To add an example, add one more string to this list. Keep each one under
// the 6,000 character limit. No real names, phone numbers or emails.
// The bakery example has an email address and a phone number on purpose, so
// that the privacy filter on the back end gets used. The logo example has a
// link on purpose, for the link flag.
export const EXAMPLES = [
  // 1. website
  'Hi, I run a small bakery in Pune and need a modern website. It should have a menu page, an about page and a contact form. Budget is around Rs 40,000. I want it to look clean and be done quickly. You can reach me at priya@example.com or 98765 43210.',
  // 2. mobile app
  "I run a small yoga studio and want a mobile app for both Android and iOS where members can book classes and see the weekly timetable. Members should be able to pay inside the app. I'd like it to feel calm and clean. My budget is around ₹1,50,000 and I need the first version by 15 March. Ideally we could also add a class-reminder feature, but that's optional.",
  // 3. logo and branding
  "I'm launching a small coffee roastery and need a logo and a simple brand sheet. I'd like two or three concepts to choose from, delivered as PNG and SVG files. The look should be modern and friendly. My budget is $300 and I need it within two weeks. Revisions until I'm happy with it. Please share your past branding work: https://example.com/portfolio",
  // 4. video
  "I need a 60-second promo video for my online language course, for Instagram Reels, in vertical format. I will send the footage and the script. I'd like a clean, punchy style. Budget is flexible, and I'd like it quickly. Two rounds of revisions are fine.",
  // 5. writing
  "I need a writer for my accounting software company. I want four blog articles of about 1,000 words each, aimed at small business owners. The tone should be professional but not stiff. I will give you the topics and a few reference links. I can pay ₹3,000 per article and I need all four by 10 January. One round of edits is included.",
]
// ---------------------------------------------------------------------------

// The bakery request, kept under its old name.
export const EXAMPLE_REQUEST = EXAMPLES[0]

// Shuffle a copy of the list (Fisher-Yates) with the given random function.
function shuffled(list, random) {
  const items = [...list]
  for (let i = items.length - 1; i > 0; i -= 1) {
    const j = Math.floor(random() * (i + 1))
    ;[items[i], items[j]] = [items[j], items[i]]
  }
  return items
}

// Gives one example per call, in a random order, with no repeat until every
// example has been shown. Then it reshuffles, and the first example of the new
// round is never the one shown last. `random` is a function that returns a
// number from 0 up to (not including) 1. Tests pass a fixed one.
export function createExamplePicker(random = Math.random, examples = EXAMPLES) {
  let queue = []
  let last = null
  return function nextExample() {
    if (queue.length === 0) {
      queue = shuffled(examples, random)
      if (examples.length > 1 && queue[0] === last) {
        // swap it with the second one, so the same example never comes twice in a row
        ;[queue[0], queue[1]] = [queue[1], queue[0]]
      }
    }
    last = queue.shift()
    return last
  }
}
