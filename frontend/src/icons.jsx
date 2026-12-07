// Small inline icons. No icon library. All are decorative, so they are hidden
// from screen readers; the words next to them carry the meaning.

function Svg({ size = 20, children }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      focusable="false"
    >
      {children}
    </svg>
  )
}

// Indigo rounded square with a white check.
export function LogoMark() {
  return (
    <svg
      className="logo-mark"
      width="44"
      height="44"
      viewBox="0 0 44 44"
      aria-hidden="true"
      focusable="false"
    >
      <rect width="44" height="44" rx="10" fill="#3730A3" />
      <path
        d="M13 23l6 6 12-13"
        fill="none"
        stroke="#fff"
        strokeWidth="4"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  )
}

export function InfoIcon() {
  return (
    <Svg>
      <circle cx="12" cy="12" r="10" />
      <path d="M12 16v-5" />
      <path d="M12 8h.01" />
    </Svg>
  )
}

// Filled circle with an exclamation mark, for the error banner.
export function AlertIcon() {
  return (
    <svg width="20" height="20" viewBox="0 0 24 24" aria-hidden="true" focusable="false">
      <circle cx="12" cy="12" r="11" fill="currentColor" />
      <path d="M12 6.5v7" stroke="#fff" strokeWidth="2.4" strokeLinecap="round" />
      <circle cx="12" cy="17.2" r="1.4" fill="#fff" />
    </svg>
  )
}

// Circle with a check, for Confirmed.
export function CheckCircleIcon() {
  return (
    <svg width="20" height="20" viewBox="0 0 24 24" aria-hidden="true" focusable="false">
      <circle cx="12" cy="12" r="11" fill="currentColor" />
      <path
        d="M7 12.5l3.5 3.5L17 9"
        fill="none"
        stroke="#fff"
        strokeWidth="2.4"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  )
}

// Dashed circle with a question mark, for Unclear.
export function QuestionIcon() {
  return (
    <Svg>
      <circle cx="12" cy="12" r="10" strokeDasharray="3 3" />
      <path d="M9.5 9.5a2.5 2.5 0 1 1 3.6 2.2c-.7.4-1.1.9-1.1 1.8" />
      <path d="M12 17h.01" />
    </Svg>
  )
}

// Circle with a minus, for Missing.
export function MinusIcon() {
  return (
    <Svg>
      <circle cx="12" cy="12" r="10" />
      <path d="M8 12h8" />
    </Svg>
  )
}

export function CheckIcon() {
  return (
    <Svg size={16}>
      <path d="M5 12.5l4.5 4.5L19 7" />
    </Svg>
  )
}
