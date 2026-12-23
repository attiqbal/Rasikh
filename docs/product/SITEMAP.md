# Sitemap and navigation

How the web app is organised and how its parts link to each other (2026-11-04). Update this
file when you add a page or change a menu.

## Signed out (public site)

Rasikh has two public sites since 23 Dec 2026, both drawn by `web/components/marketing.tsx`.

**The school site** has a small header (Help, the other language, Sign in) and a small footer. Every
string is in Arabic and English.

| Page | Path | What it is for |
| --- | --- | --- |
| Home | `/` | What each person gets, the promises no school can switch off, and how each person gets in. Names no exam and no price |
| Help | `/help` | Who to ask: cannot sign in, cannot see a child or a class, a worry about a child, data, a fault. The Help link on every signed-in school screen |
| Contact, Legal, Not found | `/contact`, `/legal`, any other address | As below, in the school site's frame |

**Exam preparation** (SAT, GRE, GMAT) is one link away in the school site's footer and keeps the
pages and menu below. Header menu on laptops; the same links in
a drop-down (hamburger) on phones, plus a "Start free" bar in the thumb zone.

| Page | Path | What it is for |
| --- | --- | --- |
| Courses | `/courses` | Every live exam (and planned ones Atif chose to list), same Test, Learn, Practise, Re-test shape |
| Exam preparation | `/exam-prep` (was `/`) | Short and routing (2026-11-05): hero, Pick your course (score-scale cards), one merged "What you get · How it works" strip (Test, Learn, Practise, Re-test, each tool marked Plan or Add-on when not free, each linking to its page), "Look inside" demo, learner/parent ways in. No prices or FAQ here |
| Digital SAT course | `/courses/sat` | Test format, every skill with its lesson title, minutes and video count, getting-started videos |
| GRE and GMAT courses | `/courses/gre`, `/courses/gmat` | One page per live course other than the SAT (`web/app/courses/[exam]`), built from that course's outline in the catalogue: format, sections, every skill with its lesson. "Start free" carries the course to sign-up (`/sign-up?course=gre`) |
| How it works | `/how-it-works` | Test, learn, practise, re-test loop; the four in-app tabs; our promises; devices; the general FAQ (`#faq`) |
| Why Rasikh | `/why-examutor` | Common complaints about test prep (renewals, guarantee fine print, video hours, unclear explanations) and what we do; ends with what we do not have yet. No rival is named (2026-12-03) |
| Packages | `/packages` (`/plans` redirects) | Free starter, Sprint, Prep, Mastery cards with prices from the API (Admin edits them), voucher code box, add-ons, free vs plan table, FAQ |
| About | `/about` | How we work, where we are, disclaimers |
| Financial calculator | `/tools/financial-calculator` | Free tool, no sign-up: time value of money, NPV/IRR, bonds, loans, statistics. Linked from the footer ("Free") and listed in the sitemap and `llms.txt` since 2026-12-03 (it was public but linked from nowhere) |
| Log in, Start free, Reset password | `/sign-in`, `/sign-up`, `/reset-password` | Account. Sign-up asks "I am with a school", "I am preparing for an exam" or "My child is preparing for an exam" (`?as=school`, `?as=learner`, `?as=parent` skip the question); under-18s get a link to send a parent. A learner picks their course (`?course=` preselects it). `?package=` (from a package card) is remembered on the device, so the first sign-in opens Packages and codes with that package chosen |
| Legal | `/legal`, `/legal/<slug>` | Terms, Privacy, Cookies, Guardian Consent, Student Notice, AI Tutor Terms, Data Retention, Subprocessors. Generated from `docs/legal/*.md` by `web/scripts/build-legal.mjs` into `web/lib/legal.json` (`npm run legal`; `npm test` fails when stale). Linked from sign-up, the child invite, the footer and email footers |
| Not found | any other address | `web/app/not-found.tsx`: branded 404 with links to Home, the courses, Packages and the account |

Header menu (laid out like Mock Test Room's, 2026-11-05; "Digital SAT" became "Courses" 2026-11-13): logo as Home, Courses, Try free,
Packages, How it works, About, then Sign in and Start free (2026-11-10: the separate "Sign up" link
went, it was the same page as Start free). Phones and tablets keep every link in a bottom tab bar
(no hidden menu; signed in, its last slot reads "My area" instead of "Start free"). Footer: Courses (every live course), Free, Account, Rasikh and Legal columns with one link per destination
(2026-11-10: duplicates removed), the giant wordmark and the small print. Logo: `web/components/logo.tsx` (also `app/icon.svg`).

## Signed in through a school

`web/lib/school-nav.ts` gives four tabs at most: staff get Today, School, Timetable, Messages; an
authority gets Today and School; pupils get Today, My learning, Timetable, I need help; parents get
Today, My child, Messages, Notices. The exam preparation tabs, its tutor chat and Packages show only
to accounts with an exam student, or while inside exam preparation. An adult no school has linked
yet sees what to give the school before anything about exams (`web/app/app/page.tsx`).

## Search and exam preparation details

Search engines and AI agents: every public page sets its own title, description, canonical link
and share card; `/robots.txt`, `/sitemap.xml` and `/llms.txt` are built from `web/lib/site.ts`. A new
public page goes into `PUBLIC_PAGES` there. Public pages now include `/blog` (study guides, 15 posts, footer link, bands on the courses pages), `/blog/<slug>`, `/blog/feed.xml` and `/tools/financial-calculator`. See docs/product/SEO.md and SEO_KEYWORD_PLAN.md.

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
button is a small round button on phones; it moves up above a page's sticky action bar (any
element marked `data-action-bar`: Check answer, Continue) so it never covers the next button.

**Courses (2026-11-15).** A student can hold several courses (SAT, GRE, GMAT). The account menu
lists them: tap one to switch, or "Add <course>" to enrol in another live course. The four tabs,
Skill map, Flashcards and the Daily 10 all show the current course (`web/components/course.tsx`,
`web/lib/courses.ts`). The course is taken from the address when it names one (a lesson or video
id such as `LESSON-GRE-...`, or `?course=gre`), otherwise the one last opened on this device,
otherwise the student's first course. Courses other than the SAT get their learning path from
the catalogue outline (a subject per section, a unit per domain); unit checks, the trap tools, the
exam guide videos and study plans are SAT-only for now and are hidden elsewhere. Each page names
its browser tab ("Practice \| Rasikh").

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

## Setting up (staff, authorities, joining)

- `/app/admin/schools`: Rasikh staff add ministries, regions, groups and schools, and name who runs each. `/app/admin/privacy`: permits for children's data and the data incident register.
- `/app/school` for an authority: its settings, questions, checks, national figures (`/app/national`) and its schools with counts only.
- `/app/school/settings/{level}/{id}`: every setting by group, named and explained in both languages (`backend/app/modules/policy/labels.json`), with its history. A ministry or region can lock a value.
- `/class-code`: a pupil joins a class with the teacher's code; `/pupil-sign-in` links to it.
