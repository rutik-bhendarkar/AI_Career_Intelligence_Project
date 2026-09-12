export function AiBrandIcon({ size = 24 }: { size?: number }) {
  return (
    <svg
      aria-hidden="true"
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.7"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d="M9 4a3 3 0 0 0-3 3v1a3 3 0 0 0 0 6v1a3 3 0 0 0 3 3" />
      <path d="M15 4a3 3 0 0 1 3 3v1a3 3 0 0 1 0 6v1a3 3 0 0 1-3 3" />
      <path d="M9 4v16M15 4v16M9 8h6M9 12h6M9 16h6" />
      <path d="M6 8H3M18 8h3M6 16H3M18 16h3" />
      <circle cx="3" cy="8" r="1" fill="currentColor" stroke="none" />
      <circle cx="21" cy="8" r="1" fill="currentColor" stroke="none" />
      <circle cx="3" cy="16" r="1" fill="currentColor" stroke="none" />
      <circle cx="21" cy="16" r="1" fill="currentColor" stroke="none" />
    </svg>
  );
}
