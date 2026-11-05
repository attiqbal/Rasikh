// The Examutor logo: a cream tile with an "E" drawn as three answer bars, the middle one ending
// in a lime progress dot (a test you are getting through), beside the EXAMUTOR wordmark in the
// display face. The same mark is the browser icon (app/icon.svg). Colours stay in the Poster
// palette: cream, pitch black and one touch of lime.

export function LogoMark({ className = "size-10" }: { className?: string }) {
  return (
    <svg viewBox="0 0 40 40" className={className} aria-hidden focusable="false">
      <rect width="40" height="40" rx="11" fill="#fdf9f0" />
      <rect x="10" y="10" width="20" height="5" rx="2.5" fill="#141414" />
      <rect x="10" y="17.5" width="12" height="5" rx="2.5" fill="#141414" />
      <circle cx="27.5" cy="20" r="3.5" fill="#c7ff69" stroke="#141414" strokeWidth="1.6" />
      <rect x="10" y="25" width="20" height="5" rx="2.5" fill="#141414" />
    </svg>
  );
}

/** Mark and wordmark. `wordmark="sm"` hides the word on the narrowest phones. */
export function Logo({ wordmark = "always" }: { wordmark?: "always" | "sm" }) {
  return (
    <span className="flex items-center gap-2.5">
      <LogoMark />
      <span
        aria-hidden
        className={`font-display text-[1.15rem] uppercase leading-none tracking-[-0.02em] ${wordmark === "sm" ? "hidden sm:inline" : ""}`}
      >
        Examutor
      </span>
    </span>
  );
}
