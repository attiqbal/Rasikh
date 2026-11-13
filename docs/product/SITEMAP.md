# Sitemap and navigation

How the web app is organised and how its parts link to each other (2026-11-04). Update this
file when you add a page or change a menu.

## Signed out (public site)

Shared header and footer: `web/components/marketing.tsx`. Header menu on laptops; the same links in
a drop-down (hamburger) on phones, plus a "Start free" bar in the thumb zone.

| Page | Path | What it is for |
| --- | --- | --- |
| Courses | `/courses` | Every live exam (and planned ones Atif chose to list), same Test, Learn, Practise, Re-test shape |
| Home | `/` | Short and routing (2026-11-05): hero, Pick your course (score-scale cards), one merged "What you get · How it works" strip (Test, Learn, Practise, Re-test, each tool marked Plan or Add-on when not free, each linking to its page), "Look inside" demo, learner/parent ways in. No prices or FAQ here |
| Digital SAT course | `/courses/sat` | Test format, every skill with its lesson title, minutes and video count, getting-started videos |
| How it works | `/how-it-works` | Test, learn, practise, re-test loop; the five in-app tabs; our promises; devices; the general FAQ (`#faq`) |
| Packages | `/packages` (`/plans` redirects) | Free starter, Sprint, Prep, Mastery cards with prices from the API (Admin edits them), voucher code box, add-ons, free vs plan table, FAQ |
| About | `/about` | How we work, where we are, disclaimers |
| Log in, Start free, Reset password | `/sign-in`, `/sign-up`, `/reset-password` | Account. Sign-up asks "I want to study" or "I'm a parent" (`?as=learner` / `?as=parent` skip the question); under-18s get a link to send a parent |

Header menu (laid out like Mock Test Room's, 2026-11-05; "Digital SAT" became "Courses" 2026-11-13): logo as Home, Courses, Try free,
Packages, How it works, About, then Sign in and Start free (2026-11-10: the separate "Sign up" link
went, it was the same page as Start free). Phones and tablets keep every link in a bottom tab bar
(no hidden menu). Footer: Courses, Free, Account, Examutor columns with one link per destination
(2026-11-10: duplicates removed), the giant EXAMUTOR wordmark and the small print. Logo: `web/components/logo.tsx` (also `app/icon.svg`).

Search engines and AI agents: every public page sets its own title, description, canonical link
and share card; `/robots.txt`, `/sitemap.xml` and `/llms.txt` are built from `web/lib/site.ts`. A new
public page goes into `PUBLIC_PAGES` there. See docs/product/SEO.md.

The course and plans pages read `web/lib/catalogue.json`, generated from `content/sat` by
`web/scripts/build-catalogue.mjs` (the web image only contains `web/`). `npm test` fails when the
file is stale; regenerate it after changing skills, lessons, videos, traps or plans.

Signed in, from the account menu: **Packages and codes** (`/app/packages`: what each student has
and until when, and a box to use a voucher code) and, for the owner only, **Admin** (`/app/admin`:
overview, voucher codes, packages and prices, students, codes used). See docs/product/ADMIN.md.

## Signed in

Shell: `web/components/app-nav.tsx`. One level of menus only (simplified 2026-11-10): four tabs
(Home, Learn, Practice, Mock), as a bottom bar on phones and in the top header from tablet width up.
There are no sub-menus: a page one level down (Skill map, Flashcards, My traps, Spot the trap, Trap
guide, Study plan) shows a "← Practice" style back link in its title. The account button (top
right) switches student and holds Study plan, "Your family" or "Account and settings", Packages and
codes, Admin (owner), Help and Sign out. Everything hides during a mock (focus mode). The Tutor chat
button is a small round button on phones so it never covers a page's buttons.

Flashcards (`/app/s/<id>/cards`) go one level further, each with a back link: a deck
(`/cards/<deck>`), a study session (`/cards/study`), a deck quiz (`/cards/quiz/<id>`) and Your
misses (`/cards/misses`). See docs/product/FLASHCARDS.md.

Tabs always point into the current student's area: the student in the address, else the one last
opened on this device, else the only student (`web/lib/current-student.ts`). With several students
and none chosen yet, a tab opens a "which student?" page.

| Tab | Path | Sub-menu and pages |
| --- | --- | --- |
| Home | `/app/s/<id>` | Only what to do now: running mock (resume or end), Daily 10 and streak, "work on this next" skill, today's plan tasks (or "Choose a plan"). Study plan `/plan` sits under Home |
| Learn | `/app/s/<id>/lessons` | The path itself (no side tracker on the hub): units per subject, then a Traps section with the Trap guide (`/app/traps`) and trap shorts. Lesson `/lessons/LESSON-<skill>` (Lesson and Videos tabs, `#video-<label>` opens one video); watch page `/watch/<label>` for basics videos and trap shorts; trap page `/app/traps/<code>`. Learn, lesson and watch pages carry the topics tracker; Practice and Skill map carry the speed tracker; Mock carries the exam-guide tracker, with its videos at `/mock/watch/<label>` (docs/product/LEARNING_PATH.md) |
| Practice | `/app/s/<id>/practice` | Four tool doors at the top (Skill map, Flashcards with due count, My traps, Spot the trap), then quick set, speed, practise next, unit checks. Running set `/app/practice/<set>` |
| Mock | `/app/s/<id>/mock` | Running mock, then the full mock (start, or practice mode) first, before-you-start tips, then the exam guide videos. Exam `/app/exam/<id>`, results `/app/exam/<id>/report` |

`/app` is the family dashboard for parent accounts ("Your family": each child's streak and week, skills,
study plan, a door into their area and their AI tutor setting; add a child; add your own study
profile) and "Account and settings" for learner accounts, who land on their own Home page after
sign-in. The account menu also has a Course switcher (the student's enrolled exams).

## Cross-links

- Home: next skill to its lesson, to a practice set and to the skill map; plan tasks to the plan.
- Lesson: breadcrumb to Learn; Videos tab with a practice set per video; "Keep going" card with the
  next lesson in the same section, the traps that show up on this skill, skill map and flashcards.
- Skill map: each skill to a practice set and to its lesson.
- Practice set done: per-skill results by name, "Read the lesson" for the weakest skill, another
  set, flashcards, skill map, Home.
- Mock results: breadcrumb to Mock; "What to work on next" (three weakest skills to their lessons);
  skill bars by name; links to skill map, Mock and Home.
- Trap page: breadcrumb to the trap guide; "Where it shows up" to each skill's lesson.
- Plan tasks: practice to the Practice hub, focus to the skill map, videos to the lesson's Videos
  tab, flashcards, Spot the trap, mocks to the Mock hub.
- Leaving or ending a mock returns to the Mock tab.
