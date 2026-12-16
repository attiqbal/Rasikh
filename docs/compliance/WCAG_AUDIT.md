# WCAG 2.2 AA audit (B0, 15 Dec 2026)

Scope: the web app as it stands on `rasikh-2031` after B0, in English (LTR) and Arabic (RTL), on a
phone-sized screen (Pixel 5 profile) and at desktop width. This is the baseline every later stream
holds to: new screens must pass the same checks in both languages ("Done means" in
`docs/architecture/BUILD_2031.md`).

An automated scan cannot prove a page is accessible. It catches the common failures (contrast,
missing names, bad roles, small targets). The manual items below are the ones a scan cannot judge.

## How it is checked

- `web/e2e/helpers.ts` `accessible()` runs axe on every page the browser suite visits, now with the
  WCAG 2.2 tags (`wcag2a`, `wcag2aa`, `wcag21a`, `wcag21aa`, `wcag22aa`). Before B0 it ran only the
  2.0 and 2.1 AA sets, so the 2.1 Level A rule for label in name (2.5.3) and the 2.2 rule for target
  size (2.5.8) were not checked. Serious or critical findings fail CI.
- `web/e2e/rtl.spec.ts` runs the same scan on the Arabic pages and checks the layout mirrors.
- `npm run lint:i18n` keeps physical `left`/`right` classes out, so RTL mirrors by construction.
- Set `AXE_DEBUG=1` to print the failing elements when a scan fails.

## Findings and fixes

| # | Criterion | Where | Finding | Fix |
|---|---|---|---|---|
| 1 | 2.5.3 Label in Name (A) | Skill map tiles (30 per page) | The button's spoken name ("Percentages: open essay practice.") did not contain the visible text in order, so a voice-control user saying what they see could miss it. | Removed the `aria-label`; the visible text is the name, and the action is added after it as screen-reader text. |
| 2 | 2.5.3 Label in Name (A) | Calculator angle button | Visible "Deg", name "Angles in degrees. Tap to change." | Same pattern: visible text first, explanation as screen-reader text. |
| 3 | 2.5.3 Label in Name (A) | Sign-in and sign-up logo link, Arabic | "الصفحة الرئيسية لـExamutor" fused the prefix to the brand, so the visible word was not found. | Arabic string reordered to "{name}، الصفحة الرئيسية". |
| 4 | 2.4.11 Focus Not Obscured (AA, new in 2.2) | Every signed-in page | The sticky header and the phone tab bar could cover a control that keyboard focus scrolls to. | `scroll-padding-top` and `scroll-padding-bottom` on `html`. |

After the fixes the browser suite passes the 2.2 scan on every page it visits, in both languages.
One existing test (`rtl.spec.ts` "practice question in Arabic") is flaky because the seeded first
question is sometimes a typed answer instead of a choice; it passes on rerun and is not an
accessibility failure.

## The criteria new in WCAG 2.2 (AA)

| Criterion | Status | Notes |
|---|---|---|
| 2.4.11 Focus Not Obscured (Minimum) | Met after fix 4 | Recheck when B12 changes the header or tab bar. |
| 2.5.7 Dragging Movements | Met | No drag-only interaction today. B12's ink canvas and any reorder lists must offer a tap or keyboard alternative. |
| 2.5.8 Target Size (Minimum) | Met | Buttons and links are 40 to 44 px tall (`min-h-10`, `min-h-11`); axe's `target-size` rule now runs. |
| 3.2.6 Consistent Help | Partly met | Public pages have Contact in the same place in the footer. Signed-in pages have no help link in a fixed place. Handed to B12: one help entry in the same spot of the app shell on every screen. |
| 3.3.7 Redundant Entry | Met | No flow asks for the same information twice in one process. B4 (SSO) and B5 (forms) must keep it so. |
| 3.3.8 Accessible Authentication (Minimum) | Met | Email and password fields allow paste and password managers (`autoComplete`); no puzzle or CAPTCHA. Pupils sign in with a school-issued username and secret that can be pasted; B4 adds SSO, which removes the memory test entirely. |

4.1.1 Parsing is obsolete in 2.2 and is not checked.

## The B0 screens

- **Privacy view** (`/app/privacy/pupil/[id]`): one `h1`, `h2` per card; the "who saw this" table has
  a caption and column headers with `scope`; the export link has a visible name and a 44 px target;
  dates use the reader's locale. Open item: the "what" column shows the API's short code (for
  example `reports.view`); it needs a translated label once streams register their view names.
- **School compliance status** (`/app/school/privacy/[org]`): each check states its status in words
  ("met", "action needed"), not by colour alone (1.4.1), with a one-line explanation under it.

Neither screen is reachable by the seeded e2e user (it needs a linked parent or a school leader),
so they were reviewed by hand. A browser test for them comes with B12's design system, when the
screens move onto the shared components.

## Not covered here

- Screen-reader passes with VoiceOver (iOS) and TalkBack (Android) in Arabic. Automated tools do
  not judge Arabic pronunciation or reading order inside mixed-direction text. Book a session with
  a native Arabic screen-reader user before the first school pilot.
- Captions and transcripts for video (1.2.x): videos are listed as coming; B2 owns them.
- Uploaded files (PDFs, Office documents): accessibility of teacher uploads is the author's; B2's
  library should prompt for alt text and flag untagged PDFs.
