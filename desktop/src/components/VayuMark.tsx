/** Original Vayu wind mark. Decorative when the visible name is beside it. */
export function VayuMark() {
  return (
    <svg className="vayu-mark" viewBox="0 0 40 40" aria-hidden="true" focusable="false">
      <rect width="40" height="40" rx="12" fill="currentColor" opacity="0.16" />
      <path
        d="M8 14h10a4 4 0 1 0-4-4M7 20h21a4 4 0 1 0-4-4M9 26h11a4 4 0 1 1-4 4"
        fill="none"
        stroke="currentColor"
        strokeWidth="2.5"
        strokeLinecap="round"
      />
    </svg>
  );
}
