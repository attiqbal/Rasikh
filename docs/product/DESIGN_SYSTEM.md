# Design system and UX direction

Status: draft for review (2026-10-30). Brand name, logo and final colours need Atif's sign-off (section 10).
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
| Colour | Brand violet + lime/coral accents | Neutral greys; violet only for focus rings and selected state |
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

**Visual signature:** a bold violet, a lime "highlighter" accent used like marker on a page, warm off-white paper, near-black ink, rounded but not bubbly shapes, and a subtle grain/gradient blob on marketing pages only.

## 4. Design tokens
Defined once as CSS variables in `web/app/globals.css` and exposed to Tailwind v4 through `@theme`. Names follow the shadcn/ui convention so its components pick them up unchanged.

### 4.1 Colour
All text pairings below are checked against WCAG 2.2 AA (4.5:1 body text, 3:1 large text and UI parts).

| Token | Light | Dark | Use | Contrast |
| --- | --- | --- | --- | --- |
| `background` | `#FAFAF7` paper | `#0B0B10` ink | page | |
| `foreground` | `#0B0B10` | `#F7F7F2` | body text | 19:1 / 18:1 |
| `card` | `#FFFFFF` | `#16161D` | surfaces | |
| `muted-foreground` | `#5E5E6B` | `#A1A1AE` | secondary text | 6.1:1 / 7.7:1 |
| `primary` | `#5B3DF5` violet | `#A99BFF` | buttons, links, focus | white on violet 6.1:1; ink on light violet 8.3:1 |
| `accent` (lime) | `#C8F560` | `#C8F560` | highlights, streak badge, "new" chips. Always with ink text, never as text colour | ink on lime 15.6:1 |
| `energy` (coral) | `#FF7A66` | `#FF7A66` | streak flame, hot moments. Ink text only | 7.7:1 |
| `success` | `#047857` | `#34D399` | correct, mastered | 5.5:1 / 10.2:1 |
| `danger` | `#B91C1C` | `#FCA5A5` | errors, incorrect | 6.5:1 / 10.3:1 |
| `warning` | `#C2410C` | `#FDBA74` | 5-minute alert, offline | 5.2:1 |
| `border` | `#E7E7E0` | `#26262F` | dividers | decorative |
| `ring` | = primary | = primary | focus outline, 2px + 2px offset | ≥3:1 |

Rules: colour is never the only signal (correct/incorrect also gets an icon and a word); lime and coral are backgrounds, not text; focus mode uses only neutrals plus `primary` for selection and focus.

### 4.2 Typography
- **Display:** Bricolage Grotesque (variable, Google Fonts, OFL). Characterful, current, readable. Headings in study mode and marketing only.
- **UI and body:** Inter (variable, OFL). Used everywhere, and the only font in focus mode.
- **Maths:** KaTeX for rendering (fast, server-renderable); tabular numerals (`font-variant-numeric: tabular-nums`) on timers and scores.
- Loaded via `next/font` (self-hosted at build, no layout shift).
- Scale (mobile → desktop): 14 / 16 (body) / 18 / 20 / 24 / 32 / 40 → 56 (hero). Body line-height 1.5, headings 1.1, max reading width 68ch. R&W passages in focus mode at 17-18px, line-height 1.6.

### 4.3 Shape, space, elevation
- 4px spacing grid. Radius: 8 (inputs), 12 (buttons), 20 (cards), 28 (hero/bento), full (chips, avatars).
- Elevation: mostly borders; one soft shadow for floating sheets. Dark mode uses lighter surfaces instead of shadows.
- Tap targets ≥ 44×44px. Answer choices in focus mode are full-width rows ≥ 56px tall.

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
- Streak chip (coral) with a weekly dot row; **streak freeze** so a missed day doesn't wipe progress (reduces anxiety and churn).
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
| Primary colour | Violet `#5B3DF5` with lime + coral accents | Electric blue + orange; emerald + pink |
| Display font | Bricolage Grotesque | Space Grotesk (more techy), Clash Display (paid licence) |
| Default theme | Follow the system setting | Dark by default |
| Logo | Wordmark in the display font with a lime "highlighter" swipe; commission a designer once the name is final | Monogram "E" |
| Mascot | None at launch | Commission one later |
| Tone | Friendly and direct, light humour | More playful / more serious |
| Social share card | Yes, opt-in | Skip at launch |

## 11. Prototype
`web/` contains the design tokens (`app/globals.css`) and a landing page prototype (`app/page.tsx`) built with these rules. It is static: no auth, no API calls, placeholder copy marked for review.
