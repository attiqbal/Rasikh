// The Rasikh logo. راسخ means firmly rooted: three bars widen towards the ground, like courses of
// stone, and hold up a lime dot, the learner. It is symmetrical, so it reads the same beside
// Arabic and English. The same mark is the browser icon (app/icon.svg), the home-screen icons
// (scripts/make-icons.mjs) and the email logo. Colours stay in the Poster palette: cream, pitch
// black and one touch of lime.

export function LogoMark({ className = "size-10" }: { className?: string }) {
  return (
    <svg viewBox="0 0 40 40" className={className} aria-hidden focusable="false">
      <rect width="40" height="40" rx="11" fill="#fdf9f0" />
      <circle cx="20" cy="10.5" r="3.5" fill="#c7ff69" stroke="#141414" strokeWidth="1.6" />
      <rect x="15.5" y="16.5" width="9" height="4.5" rx="2.25" fill="#141414" />
      <rect x="12" y="22.5" width="16" height="4.5" rx="2.25" fill="#141414" />
      <rect x="8.5" y="28.5" width="23" height="4.5" rx="2.25" fill="#141414" />
    </svg>
  );
}

// Both names are always shown, whatever the page language, so they are not messages.
const NAME = { ar: "راسخ", en: "Rasikh" };

/** Mark and name in both scripts. `wordmark="sm"` hides the name on the narrowest phones. */
export function Logo({ wordmark = "always" }: { wordmark?: "always" | "sm" }) {
  return (
    <span className="flex items-center gap-2.5">
      <LogoMark />
      <span aria-hidden className={`items-baseline gap-2 leading-none ${wordmark === "sm" ? "hidden sm:inline-flex" : "inline-flex"}`}>
        <span lang="ar" dir="rtl" className="text-[1.3rem] font-bold">{NAME.ar}</span>
        {/* A real space between the two names. The gap above is only spacing, so without it the
            text reads as one word, "راسخRasikh", to anything that reads the page's text, and a
            link's name ("راسخ Rasikh home") no longer contains what the link shows (WCAG 2.5.3).
            A space alone inside a flex row is not drawn, so the layout is unchanged. */}
        {" "}
        <span lang="en" dir="ltr" className="font-display text-[1.05rem] uppercase tracking-[-0.02em]">{NAME.en}</span>
      </span>
    </span>
  );
}
