import { CheckIcon } from './icons.jsx'

// The Scopesense card: the project type, how many decisions were checked, and
// the decisions as chips. `card` comes from scopesenseCard() in results.js.
// A confirmed chip is filled and has a check mark. Colour is not the only
// signal: every chip also has hidden text for screen readers. The chips are
// list items, so a screen reader reads a list.
// With no decisions, only the type and count lines show.
export function ScopesenseCard({ card }) {
  if (!card) return null
  return (
    <div className="scopesense-card">
      <h2 className="scopesense-heading">Scopesense: decisions checked</h2>
      <p className="scopesense-type">{card.typeLine}</p>
      <p className="scopesense-count">{card.countLine}</p>
      {card.items.length > 0 && (
        <>
          <ul className="scopesense-list" role="list" aria-label="Decisions checked">
            {card.items.map((item, index) => (
              <li
                key={index}
                className={item.confirmed ? 'scopesense-chip is-confirmed' : 'scopesense-chip'}
              >
                {item.confirmed && <CheckIcon />}
                {item.name}
                <span className="visually-hidden">
                  {item.confirmed ? ' confirmed' : ' not confirmed yet'}
                </span>
              </li>
            ))}
          </ul>
          <p className="scopesense-key">Filled = confirmed from the client's own words</p>
        </>
      )}
    </div>
  )
}

// The link flag: a small note under the Scopesense card when the request has
// links. I cannot read what is behind a link, so the note tells the freelancer
// to ask for those details. The links are shown as plain text, not clickable.
// It changes no point, status or score. No links, no note.
export function LinkNote({ links }) {
  if (!Array.isArray(links) || links.length === 0) return null
  const many = links.length > 1
  return (
    <div className="link-note" role="note">
      <p>
        {many
          ? 'This request has links. BriefReady cannot read what is behind them. Ask the client to paste those details.'
          : 'This request has a link. BriefReady cannot read what is behind it. Ask the client to paste those details.'}
      </p>
      <ul className="link-note-list">
        {links.map((link, index) => (
          <li key={index}>{link}</li>
        ))}
      </ul>
    </div>
  )
}
