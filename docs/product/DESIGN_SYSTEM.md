# Design system and UX direction

Status: draft for review (2026-10-30; visual direction changed 2026-11-03, section 4). Brand name, logo and final colours need Atif's sign-off (section 10).
Scope: the student-facing web app in `web/`. The admin/content tools reuse the same components with a denser layout.

## 1. Who we are designing for
Gen Z students (roughly 15 to 18) preparing for the Digital SAT, mostly on phones between classes and on laptops for long sessions and mocks. What this group consistently responds to, and what we design for:

- **Zero friction.** They abandon anything that feels like a form or a school portal. Value in the first minute, sign-up after.
- **Honest, plain talk.** They spot fake hype and "how do you do, fellow kids" copy instantly. Friendly and direct beats slang.
- **Visible progress.** Short loops with clear feedback (a ring fills, a streak grows, a skill levels up) keep them coming back.
- **Phone-native patterns.** Bottom tab bar, swipe and tap targets, sheets instead of modals, dark mode.
- **Taste.** Bold type, big contrast, a few saturated accents on calm neutrals, bento-style cards. Not childish, not corporate.
- **Anxiety is real.** The SAT is stressful. The product should feel like a calm, competent friend, especially in the exam.

## 2. Two modes, one brand
The single most important design rule: **learning is energetic, the exam is calm.**

| | Study mode (home, practice, plan, results) | Focus mode (mock exam, timed module) |
| --- | --- | --- |
| Feel | Energetic, rewarding, personal | Quiet, neutral, test-day faithful |
| Colour | Sodium-yellow actions, one lime keyword at most | Neutrals; yellow only for focus rings and selected state |
| Type | Display font for headings | UI font only |
| Motion | Micro-celebrations, springy transitions | Almost none; no confetti, no streaks, no XP |
| Copy | Friendly second person | Short, literal instructions |
| Layout | Bento cards, bottom tabs on mobile | Fixed top bar (section, timer, tools) and bottom bar (Back, question menu, Next) per `test-day-simulation.md` 2.4 |

Focus mode must match the behaviour in `docs/product/test-day-simulation.md` (timer hide/show, 5-minute alert, question menu, mark for review, eliminator, highlights, line reader, Desmos, reference sheet). It uses our own layout, icons and wording, never College Board or Bluebook branding (invariant 9).

## 3. Brand direction (recommendation)
**Personality:** "the smart older friend who already crushed the SAT". Confident, warm, a bit witty, never mocking.

**Voice rules**
- Second person, short sentences, active verbs. "Nice, that's 3 days in a row." not "Congratulations on maintaining your streak!"
- Celebrate effort and specific progress, never just "Great job!".
- No slang that dates fast ("no cap", "slay"), no emoji in instructions, max one emoji in celebratory moments.
- Never imply an official score. Estimates say "Examutor estimate" (invariant 9).
- Wrong answers are information, not failure: "Not quite. Here's the trick." Never red-screen shame.

**Visual signature (2026-11-03):** a near-black carbon canvas, one sodium-yellow lamp for actions, ultra-light headlines, hairline-bordered rounded cards, mono uppercase labels, and no shadows or gradient blobs. Inspired by a third-party style reference; we use none of its name, logo or 3D imagery.

## 4. Design tokens
Defined once as CSS variables in `web/app/globals.css` and exposed to Tailwind v4 through `@theme`. Names follow the shadcn/ui convention so its components pick them up unchanged.

### 4.1 Colour ("Night shift", adopted 2026-11-03)
Atif chose a new direction on 2026-11-03: a dark "mission control under a sodium lamp" look. It replaces the violet/lime/coral palette from PR #14. The app is **dark only**: there is no light theme, and the page canvas is never white.

Rationing is the whole idea. The canvas and text are near-neutral, sodium yellow is the only filled action colour, and lime green appears as one keyword at most per screen.

| Token | Value | Use | Contrast |
| --- | --- | --- | --- |
| `background` (carbon) | `#1F1D01` | page canvas | |
| `card` (graphite) | `#282828` | cards, tab bar, panels | |
| `muted` (charcoal) | `#333333` | tracks, quiet fills | |
| `foreground` (frost) | `#D7D7D7` | body text | 11.8:1 on canvas, 10.2:1 on card |
| `heading` (cloud) | `#F2F2F2` | h1 to h3 | 15.2:1 / 13.2:1 |
| `muted-foreground` (ash) | `#A3A3A3` | helper text | 6.7:1 / 5.8:1 |
| `primary`, `accent`, `energy` (sodium yellow) | `#FFE900` | filled buttons, active tab, focus ring, links, tips, highlighter, streak | carbon text on yellow 13.7:1 |
| `pulse` (lime) | `#00FF1A` | one keyword per screen, as text only | 12.4:1 on canvas |
| `success` | `#4ADE80` | correct, mastered | 8.5:1 on card |
| `danger` | `#FF8578` | incorrect, errors | 6.2:1 on card |
| `warning` | `#FFB44D` | 5-minute alert, offline | 8.4:1 on card |
| `border` (slate) | `#7A7A7A` | card and input outlines | 3.4:1 on card (UI parts need 3:1) |
| `hairline` | `#3D3D3D` | quiet dividers | decorative |

Rules:
- Text on yellow is carbon `#1F1D01`, never white (white on yellow is 1.2:1).
- At most one or two yellow fills per phone screen. Secondary actions are outlined (`ghost`), and the old `accent` button is now a yellow outline.
- Lime is never a fill and never a button. It is for editorial emphasis on marketing pages.
- Success, danger and warning are functional colours that the reference palette does not have. They are kept because answer states need them, and are always paired with an icon and a word.
- Colour is never the only signal, as before. Focus mode uses neutrals plus yellow for selection and focus.

Two values differ from the style reference on purpose: ash is `#A3A3A3` instead of `#8D8D8D` (which is only 4.4:1 on graphite and fails AA), and slate is `#7A7A7A` instead of `#707070` (so input borders reach 3:1).

### 4.2 Typography
- **Display:** Archivo at light weights (300 for headings, 400 for small card titles), tight leading (1.0 to 1.1). Headings whisper; never bold.
- **UI and body:** Geist (400 body, 500 buttons and active nav). Also the only font in focus mode.
- **Labels:** Geist Mono, uppercase, letter-spaced, via the `eyebrow` utility (tags, streak chip, section eyebrows).
- All three are Google Fonts loaded via `next/font` (self-hosted at build, no layout shift).
- Scale: 14 / 16 (body) / 20 / 24 / 32 / 48 to 64 (hero). Body line-height 1.5. Maths and timers keep tabular numerals.

### 4.3 Shape, space, elevation
- 8px spacing rhythm, card padding 24 to 32px.
- Radius: 4 (tags), 8 (inputs, nav items, small controls), 16 (buttons, cards), 24 (large panels). No sharp corners on anything interactive.
- Elevation: **no shadows**. Layers separate by hairline borders and the carbon to graphite surface step. Floating panels (calculator) use a border, not a shadow.
- Tap targets stay at least 44×44px; buttons are 48px tall.

### 4.4 Motion
- Library: **Motion** (`motion/react`, the successor to Framer Motion) for component transitions; CSS for simple hover/press.
- Durations: 120ms (press), 200ms (UI), 400ms (page/celebration). Easing: spring for playful elements, `ease-out` for everything else.
- Celebrations: small and earned (ring completes, skill levels up, streak milestone). Confetti only for big moments (first mock finished, personal best), at most once per session.
- `prefers-reduced-motion`: replace movement with opacity fades, no confetti, no parallax. Also a manual "Reduce motion" setting.
- Focus mode: no decorative motion at all.

### 4.5 Iconography and illustration
- Icons: **Lucide** (ISC licence), 1.75px stroke, 20/24px.
- Illustration: simple abstract shapes, gradient blobs and "sticker" chips. No mascots for now (cheap mascots read childish; a good one is a separate brand project).
- No College Board, Bluebook or SAT logo marks anywhere.

## 5. Tech stack for the front end
| Choice | Pick | Why |
| --- | --- | --- |
| Framework | Next.js App Router (already in `web/`) | SSR for fast first paint and SEO on marketing pages |
| Styling | **Tailwind CSS v4** | Tokens in CSS, tiny output, fast iteration |
| Components | **shadcn/ui** (Radix primitives, copied into `web/components/ui`) | Accessible by default (focus, ARIA, keyboard), fully ours to restyle, no runtime lock-in |
| Icons | Lucide | Matches shadcn, consistent stroke |
| Motion | Motion (`motion/react`) | Springs, layout animations, honours reduced motion |
| Charts | Recharts (via shadcn charts) | Progress, skill radar, time per question |
| Maths | KaTeX | Fast, accessible MathML output |
| Calculator | Desmos API (decided) | Loaded only on Math screens |
| Forms | react-hook-form + zod | Validation shared with API schemas |
| Data | TanStack Query | Caching, optimistic answer saves, offline queue for exam autosave |
| Theme | `next-themes` | System/light/dark with no flash |
| Testing | Playwright + axe-core | Visual and accessibility checks on key screens in CI |

Not chosen: heavy UI kits (MUI, Chakra) look generic and are harder to make feel premium; CSS-in-JS adds runtime cost.

## 6. Key screens
Designed mobile first, then adapted per device as set out in section 6A. Full mocks run on tablets and laptops (the devices the real test allows); on a phone the Mock tab offers a "send to my laptop/tablet" link and a timed single-module drill instead.

### 6.1 Landing page (marketing)
1. Hero: one line promise ("Your SAT glow-up starts here" style, final copy TBD), sub-line, primary CTA "Start free diagnostic", secondary "See how it works". A live-looking product preview card (a question with choices and a progress ring) instead of stock photos.
2. Proof strip: "Built for the Digital SAT format", "Adaptive modules", "Desmos built in", "Explanations for every question". No fake numbers or testimonials before we have real ones.
3. Bento grid of features: diagnostic, personal plan, practice with AI hints, full-length mock that feels like test day, results that tell you what to do next.
4. "How it works" in 3 steps.
5. FAQ (pricing, is this official? No, it's an independent simulation).
6. Footer with the non-affiliation notice.

### 6.2 Onboarding (≤ 60 seconds, one question per screen)
Goal score (slider with chips 1200/1300/1400/1500), test date (or "not sure yet"), hours per week (chips), strongest/weakest section (optional). Progress bar at the top, big tap targets, skip where possible. Ends with "Let's find your starting point" → diagnostic. Account creation is offered after the diagnostic result (value first), per MVP scope.

### 6.3 Home / dashboard
- Greeting + today's plan card ("15 min: Linear equations, 10 questions").
- Streak chip (yellow outline) with a weekly dot row; **streak freeze** so a missed day doesn't wipe progress (reduces anxiety and churn).
- Skill map: domains as cards with mastery rings (Not started, Building, Solid, Mastered); tap to practise.
- Next mock card with countdown to test date.
- Mobile: bottom tabs Home / Practice / Mock / Progress / Me. Desktop: left sidebar.

### 6.4 Practice
- One question per screen, thumb-reachable answer choices, "Check" button.
- Instant feedback: correct = green check + short micro-celebration; incorrect = "Not quite" + explanation and "Ask the tutor" (AI hint grounded in approved items, never decides correctness: invariant 1).
- Set summary: accuracy ring, time per question, skills moved, "Practise mistakes" CTA.

### 6.5 Mock exam (focus mode)
Exactly the flow and tools in `test-day-simulation.md`. Design specifics:
- Top bar: section and module, timer centred (tabular numerals, hide toggle, turns `warning` with a non-blocking banner at 5:00), Directions, tools (Calculator, Reference, Line reader, More).
- R&W: split view, passage left, question right, draggable divider. Math: single column, calculator as a docked/draggable panel.
- Answer choices: full-width rows with letter badges; eliminator as a strike-through toggle at the row end.
- Bottom bar: Back, "Question 7 of 27" button that opens the question grid (answered / unanswered / marked legend uses shapes as well as colour), Next.
- Break screen: calm full-screen countdown and a tip to stretch and drink water; "End break early" only in practice mode with the real-test notice.
- Disconnect banner: "You're offline. Your answers are saved and will sync. The clock keeps running." Resume screen with Continue / Start again.
- No gamification, no tutor, no explanations until the whole exam is submitted.

### 6.6 Results
- Hero card: raw correct per section, Module 2 route (labelled Examutor policy), no 400-1600 number until scoring is validated (`SCORING_POLICY.md`), later "Examutor estimate" with a range.
- "What to do next": top 3 skills to fix, each a one-tap practice set.
- Skill breakdown, time per question chart, marked-but-unanswered list, per-question review.
- Shareable "progress card" image (opt-in, shows improvement, never personal data) for social sharing: a strong Gen Z growth loop.

## 6A. Phone, tablet and laptop
Each device gets a layout designed for how students actually use it, not one layout squeezed or stretched.

### Breakpoints (Tailwind)
| Name | Width | Typical device | Layout |
| --- | --- | --- | --- |
| base | < 640px | phones (design target 360-430px) | single column, bottom tab bar, sheets |
| `sm` | ≥ 640px | large phones landscape | single column, wider cards |
| `md` | ≥ 768px | tablet portrait | two-column bento, bottom tabs kept |
| `lg` | ≥ 1024px | tablet landscape, small laptops | left icon rail, two/three columns, split exam view |
| `xl` | ≥ 1280px | laptops/desktops | full sidebar with labels, content max 1200px |

Layout decisions use container queries for cards (a card looks right wherever it is placed), and media queries only for page chrome (tabs vs sidebar).

### Phone (the most-used device: short sessions, one hand, on the go)
- **Thumb zone first.** Primary actions (Check, Next, Continue) sit in a sticky bottom action bar inside easy thumb reach; nothing important in the top corners.
- **Bottom tab bar** (Home, Practice, Mock, Progress, Me) with labels, 56px tall, plus `env(safe-area-inset-bottom)` for iPhone home indicators and notches.
- **Sheets, not modals:** explanations, tutor chat, filters and the question menu open as bottom sheets with a drag handle, swipe down to close.
- **One thing per screen:** one question, one onboarding step, one result card in focus at a time.
- **Short sessions:** "5-minute set" and "Daily 10" are the default practice entry points; sessions resume exactly where left off if the app is closed.
- **R&W on phone:** passage on top, question and choices below; a "Show passage" pinned header collapses while scrolling so the choices stay on screen. Long passages get a tap-to-expand.
- **Math on phone:** math rendered at readable size with horizontal scroll only inside wide equations, never the page; Desmos opens as a full-screen sheet.
- **Keyboard:** numeric keypad (`inputmode="decimal"`) for grid-ins, with the SPR preview pinned above the keyboard; the layout moves with the on-screen keyboard (`visualViewport`) so the input is never hidden.
- **Feel native:** installable PWA (home-screen icon, full-screen, splash), `100dvh` heights so the browser bar never cuts the UI, no 300ms tap delay, pressed states on every tap, optional haptic tick on correct answers (Vibration API where supported, off by default on iOS where it is unavailable), pull-to-refresh on Home.
- **Light on data:** no autoplay video, images sized per device, works on a 3G connection; answers queue offline and sync later.
- **Notifications (opt-in):** one daily study reminder at the student's chosen time, never more than one per day.

### Tablet (practice on the sofa, mocks at a desk)
- **Portrait (768-1023px):** two-column bento dashboard; practice uses a wider single column with the explanation as a side sheet; bottom tabs stay because the tablet is held like a big phone.
- **Landscape (≥ 1024px):** left icon rail replaces tabs; practice shows question and explanation side by side.
- **Mocks allowed** (iPads and Android tablets are supported devices on the real test): landscape required; portrait shows "rotate your tablet" with a picture. R&W split view with a draggable divider sized for fingers (24px handle).
- **Touch and keyboard:** every tool works by touch (long-press to highlight, tap to strike out a choice); if a hardware keyboard is attached, the laptop shortcuts work too. Apple Pencil/stylus works for highlighting.
- Pointer-aware sizing: `@media (pointer: coarse)` keeps 44px+ targets even on large screens.

### Laptop/desktop (long focused sessions and full mocks)
- Left sidebar with labels, content width capped at 1200px, reading width 68ch.
- **Mock exams look and behave closest to test day here**: fixed top and bottom bars, split view, draggable Desmos panel, full keyboard shortcuts, hover states.
- Command palette (Cmd/Ctrl+K) to jump to any skill or practice set, for power users.
- Dashboard uses three-column bento with charts visible without clicking.

### Moving between devices
- Progress, plans and in-progress practice sets sync across devices instantly (server is the source of truth).
- From a phone, "Take a mock" offers "Send to my laptop" (email/magic link) or a QR code to open the same mock on another device.
- A mock in progress can be open on one device at a time (newest takes over, per `test-day-simulation.md` 2.10).

### How we make sure it really works
- Design and review every key screen at 375×812 (iPhone), 393×873 (Android), 820×1180 (iPad portrait and landscape) and 1440×900 (laptop) before it ships.
- Playwright visual tests at those four sizes for every key screen, plus axe-core accessibility checks.
- Test on real devices before launch: a mid-range Android (the performance floor), an iPhone with Safari, an iPad, a Windows laptop with Chrome and a MacBook with Safari.
- Phone performance budget (section 9) is checked on a throttled mid-range Android profile in CI (Lighthouse).

## 7. Gamification that motivates without being childish
- **Do:** streaks with freezes, daily goal ring, skill mastery levels, personal bests, weekly recap, milestone badges with clean minimal design.
- **Don't:** leaderboards against strangers at launch (anxiety, cheating incentive), loot boxes, cartoon mascots, sounds by default, punishing streak loss.
- Rewards are earned by real learning signals from the server (e.g. mastery), never by just opening the app.
- Everything in this section is off in focus mode.

## 8. Accessibility (WCAG 2.2 AA)
- Contrast as in 4.1; visible 2px focus ring on every interactive element.
- Full keyboard use including the exam (shortcuts listed in More; A-D to choose, M to mark, arrow keys to navigate; shortcut keys can be turned off).
- Screen reader: semantic headings, labelled controls, live region for the timer at 5:00 and 1:00 (not every second), KaTeX MathML output.
- Respect `prefers-reduced-motion`, `prefers-color-scheme`, browser zoom up to 200% without horizontal scroll (except the exam split view, which stacks).
- Dyslexia-friendly option: increased letter and line spacing in passages.
- Never rely on colour alone; never use timers on non-exam screens.
- CI: axe-core checks on every key screen; zero serious violations to merge.

## 9. Performance budget
- Marketing pages: LCP < 2.0s on mid-range Android over 4G, CLS < 0.05, JS < 120KB gzipped on first load.
- App pages: interaction latency (INP) < 200ms; answer save is optimistic.
- Fonts via `next/font`, images via `next/image` (AVIF/WebP), Desmos and KaTeX loaded only where needed.

## 10. Choices that need Atif's taste
| Choice | Recommendation | Alternatives |
| --- | --- | --- |
| Brand name in UI | "Examutor" with "SAT" as a product tag | A shorter nickname for the student app |
| Primary colour | Decided 2026-11-03: sodium yellow `#FFE900` on a carbon canvas, lime keyword accent (section 4.1) | |
| Display font | Decided 2026-11-03: Archivo (light), Geist for UI, Geist Mono for labels | |
| Default theme | Decided 2026-11-03: dark only | A light "reading mode" for long passages, if students ask |
| Logo | Interim: lowercase "examutor" wordmark in light Archivo with a yellow full stop; commission a designer once the name is final | Monogram "E" |
| Mascot | None at launch | Commission one later |
| Tone | Friendly and direct, light humour | More playful / more serious |
| Social share card | Yes, opt-in | Skip at launch |

## 11. Prototype
`web/` contains the design tokens (`app/globals.css`) and a landing page prototype (`app/page.tsx`) built with these rules. It is static: no auth, no API calls, placeholder copy marked for review.
