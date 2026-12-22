# Rasikh 2031 design system (B12)

Owner: stream B12 (`b2031/b12-experience`). Plan: `docs/architecture/BUILD_2031.md`, sections
"Features from the future", "Tablet and pencil first" and "Fully digital, any device".

The test for every "future" feature: **it wins only if it saves teacher time or deepens
learning**. Never through more screen time, streaks, rankings, emotion or face analysis, or AI
that decides marks.

## 1. Principles

1. **Any device, any input.** Laptop, tablet with pencil, touch and phone are all first class.
   Every pupil task accepts pencil, keyboard and voice (the teacher picks per task); nobody
   depends on one input.
2. **Ink is the record.** Pupils' handwriting is kept as vector strokes so teachers see the
   working, not only the answer.
3. **Calm.** Today shows a few things, then folds the rest away. Quiet hours hide pupil work.
4. **Arabic first.** Right-to-left layout, Arabic line height, Hijri date beside the Gregorian.
5. **Preview before action.** The command bar shows exactly what will happen; nothing runs unseen.
6. **Private by default.** Pupils' ink and voice are recognised on the device or not at all.
7. **WCAG 2.2 AA** in Arabic and English, light and dark.

## 2. Tokens (`web/styles/tokens.css`)

| Group | Tokens | Notes |
|---|---|---|
| Themes | `data-theme="dark|light|system"` on `<html>` | Dark (poster) stays the default; light is warm paper. Contrast checked in `lib/b12.test.ts`. |
| Contrast | `data-contrast="more"`, or the OS setting | Muted text becomes full text, borders become heading colour, focus ring 4px. |
| Size | `data-size="large"` | 125% type and 56-60px targets. On by default up to grade `experience.large_type_max_grade` (2). |
| Input | `data-input="pen|touch|mouse|keyboard"` | Set from the last pointer or Tab key. Touch/pen: 48px targets; keyboard: 4px focus ring. |
| Targets | `--target-min`, utility `target` | 44px minimum everywhere (WCAG asks 24px). |
| Depth | `surface-1/2/3`, `glass`, `aurora`, `--glow` | One glowing card at a time: the thing happening now. |
| Motion | `--motion-*`, `--ease-*`, utility `ease-motion` | All zero with reduced motion. |
| Ink | `--ink-ink/blue/red/green/highlight`, `--paper`, `--paper-rule` | Ink colours are token names in the stroke format, so ink re-colours with the theme. |

## 3. Components

| Component | File | Use |
|---|---|---|
| `Btn`, `IconBtn`, `Surface`, `Kbd`, `Sheet`, `Segmented`, `LiveStatus` | `components/ui/primitives.tsx` | Build every new screen from these. `IconBtn` needs a `label`. `Sheet` is a native `<dialog>` (focus kept inside, Escape closes). |
| `PreferencesProvider`, `usePreferences`, `useShortcut`, `PreferencesPanel` | `components/ui/preferences.tsx` | Mounted in the signed-in layout. `?` opens shortcuts and display settings. |
| `InkCanvas`, `useInkDraft` | `components/ui/ink-canvas.tsx` | Pencil surface: pressure, tilt, palm rejection, pen-end eraser, lasso and move, undo/redo, pinch and Ctrl/Cmd+wheel zoom, offline drafts. |
| `InkAnswer` | `components/ui/ink-answer.tsx` | One answer by pencil, keyboard or voice, with "read my writing" and pupil confirmation. Use this for any pupil answer box. |
| `VoiceButton` | `components/voice-input.tsx` | Microphone for any field. Hidden for pupils unless recognition is on the device. |
| `CommandBar` | `components/command-bar.tsx` | Cmd/Ctrl+K or the "Ask Rasikh" button. |
| Today | `app/app/today/page.tsx` | `/app/today`; `?preview=1` shows labelled examples for design review. |

## 4. Ink format `rasikh.ink/v1` (`web/lib/ink.ts`)

Content type `application/vnd.rasikh.ink+json`, stored through `contracts.files`; personal data,
covered by the privacy export and erase hook of whichever module stores it.

- Document: `id`, `width`, `height`, `dir`, `lang`, `background` (blank, lines, arabicLines, grid,
  dots), optional `backgroundFileId` (a worksheet page), `strokes`, `erased`, timestamps.
- Stroke: `id`, `tool` (pen, highlighter), `colour` (token name), `width`, `input` (pen, touch,
  mouse), `start` (ms since the document began, for replay), points packed as
  `[x, y, pressure, t]` or `[x, y, pressure, t, tiltX, tiltY]`; 0.1px, 0.01 and 1ms precision.
- Strokes are append-only; erasing adds a tombstone. `mergeInk` unions both, so two devices that
  worked offline never lose a stroke, and `bothChanged` tells the screen to say so.
- `parseInk` rejects unknown versions, bad colours, empty strokes and oversize files.
- No marks, scores or recognition inside an ink file.

### Ink kept on the server (B2, migration r0027)

`lessons_pupil_ink` (C3) holds where each pupil page lives in the file store; the page itself is
an ink file (purpose `b2.worksheet_ink` or `b2.letter_ink`). Two kinds:

- **Worksheet page**: one per pupil, lesson plan and section ("Write on this" under each section
  of a released lesson). Saved a moment after the pupil stops writing; the same page twice leaves
  the same page. Private notes (`useInkDraft`) stay on the device as before.
- **Letter practice** (KG to Grade 3; setting `lessons.letter_formation_max_grade`, -1 turns it
  off): the latest try per letter, with a try count. The pupil traces over the letter drawn in the
  system font; "Check" compares the ink with the letter's shape on the device (`web/lib/letters.ts`)
  and says one kind sentence. That guidance is never stored, marked or reported.

A teacher opening a pupil's page or letter is written to the pupil's access log
(`b2.pupil_ink`). Export and erasure go through the privacy registry (`lessons/privacy.py`).

**Live slide annotation**: a teacher picks a section to show (`PUT .../plans/{plan}/live`) and
writes on it; the marks are kept per plan and section in `lessons_live_ink` (C2, inline JSON, at
most 200 KB). Each change bumps the plan's `live_seq`; pupils' lesson screens poll with `since`
every 3 seconds while visible and get the full marks only when something changed.

## 5. Handwriting adapter (`web/lib/handwriting.ts`)

- `HandwritingAdapter.recognise` returns `Recognition`: candidate text only, `status: "unconfirmed"`.
- `chooseAdapter` gives pupils on-device adapters only; a staff cloud adapter would need a setting
  and a processor agreement and does not exist.
- The pupil (or teacher, in supervised checks) confirms or corrects; store the resulting
  `ConfirmedTranscript` beside the ink. `source` says whether the text was recognised unchanged,
  corrected or typed; the adapter id and version travel with it.
- The browser adapter wraps the on-device Handwriting Recognition API (Chrome on ChromeOS and
  Android). Elsewhere there is no adapter and pupils type what they wrote.

## 6. Command bar (`web/lib/commands.ts`)

Deterministic parsing in Arabic and English (digits, diacritics and letter variants folded):
`retrieval quiz on fractions for 7B Thursday` and `اختبار استرجاع عن الكسور لصف 7B يوم الخميس`
both give a draft with topic, class and date. Streams add commands with `registerCommand`, places
with `registerPlace` and the action with `registerRunner` (B3 owns assignments). `runConfirmed`
refuses to run anything the person has not confirmed or that has missing fields.

## 7. Today (`web/lib/today.ts`)

Streams add sources in `web/lib/today-sources.ts` (append-only). B12 orders items (now, then by
time, then kind), shows at most five, folds the rest, totals the minutes, hides pupil work in
quiet hours, and drops any item whose key mentions streaks, ranks, points, mood or emotion.

## 8. Layouts

Phone: one column. Tablet portrait: one column, ink full width. Tablet landscape and laptop: list
beside the work (`lg:` or `landscape:md:`). `lib/preferences.ts` `layoutFor` gives the same answer
in code where a screen needs it.

## 9. Keyboard

| Keys | Does |
|---|---|
| Cmd/Ctrl+K | Command bar |
| ? | Shortcuts and display settings |
| G | Today |
| P, H, E, L | Pen, highlighter, eraser, lasso (while the ink area has focus) |
| Cmd/Ctrl+Z, Cmd/Ctrl+Shift+Z | Undo, redo ink |
| Delete | Delete the lasso selection |

Single-letter shortcuts never fire while typing and can be switched off (WCAG 2.1.4).

## 10. Settings (`backend/app/modules/policy/catalogue_b12.py`)

`experience.handwriting_recognition` (on), `experience.voice_staff_cloud` (off, never for pupils),
`experience.large_type_max_grade` (2).

## 11. Not done yet (follow-ups)

- Today reads quiet hours from the `wellbeing.quiet_hours_*` settings once a settings read API
  for the web exists; it uses the defaults (20:00-07:00) until then.
- Wiring `experience.*` settings into `InkAnswer` and `VoiceButton` (props exist).
- Converting existing screens to the new components is each stream's job as it touches them.
