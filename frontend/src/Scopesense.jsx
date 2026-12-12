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
      <h2 className="scopesense-heading">Scopesense</h2>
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
