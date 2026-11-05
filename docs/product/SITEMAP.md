# Sitemap and navigation

How the web app is organised and how its parts link to each other (2026-11-04). Update this
file when you add a page or change a menu.

## Signed out (public site)

Shared header and footer: `web/components/marketing.tsx`. Header menu on laptops; the same links in
a drop-down (hamburger) on phones, plus a "Start free" bar in the thumb zone.

| Page | Path | What it is for |
| --- | --- | --- |
| Courses | `/courses` | Every live exam (and planned ones Atif chose to list), same Test, Learn, Practise, Re-test shape |
| Home | `/` | Testing-and-tuition pitch, "Look inside" demo, plans teaser, FAQ |
| Digital SAT course | `/courses/sat` | Test format, every skill with its lesson title, minutes and video count, getting-started videos |
| How it works | `/how-it-works` | Test, learn, practise, re-test loop; the five in-app tabs; our promises; devices |
| Study plans | `/plans` | Sprint, Prep, Mastery from the plan files; free vs plan table (no prices yet) |
| About | `/about` | How we work, where we are, disclaimers |
| Log in, Start free, Reset password | `/sign-in`, `/sign-up`, `/reset-password` | Account. Sign-up asks "I want to study" or "I'm a parent" (`?as=learner` / `?as=parent` skip the question); under-18s get a link to send a parent |

Header menu: Courses, How it works, Plans, About, Log in. Footer: Courses, Examutor, Your
account columns, plus the College Board disclaimer.

The course and plans pages read `web/lib/catalogue.json`, generated from `content/sat` by
`web/scripts/build-catalogue.mjs` (the web image only contains `web/`). `npm test` fails when the
file is stale; regenerate it after changing skills, lessons, videos, traps or plans.

## Signed in

Shell: `web/components/app-nav.tsx`. Five tabs, as a bottom bar on phones and in the top header
from tablet width up. The account button (top right) switches student and holds "Students and
settings", "How Examutor works" and "Sign out". Everything hides during a mock (focus mode).

Tabs always point into the current student's area: the student in the address, else the one last
opened on this device, else the only student (`web/lib/current-student.ts`). With several students
and none chosen yet, a tab opens a "which student?" page.

| Tab | Path | Sub-menu and pages |
| --- | --- | --- |
| Today | `/app/s/<id>` | Running mock (resume or end), Daily 10 and streak, today's plan tasks, "work on this next" skill, doors to everything |
| Learn | `/app/s/<id>/lessons` | Sub-menu: Lessons and videos, Trap guide (`/app/traps`). Lesson `/lessons/LESSON-<skill>` (Lesson and Videos tabs); trap page `/app/traps/<code>` |
| Practice | `/app/s/<id>/practice` | Sub-menu: Start (quick set + next skill), Skill map, Flashcards, My traps, Spot the trap. Running set `/app/practice/<set>` |
| Mock | `/app/s/<id>/mock` | Running mock, start mock or practice mode, test layout, before-you-start tips. Exam `/app/exam/<id>`, results `/app/exam/<id>/report` |
| Plan | `/app/s/<id>/plan` | Choose a plan, or today's tasks and catch-up |

`/app` is the family dashboard for parent accounts ("Your family": each child's streak and week, skills,
study plan, a door into their area and their AI tutor setting; add a child; add your own study
profile) and "Account and settings" for learner accounts, who land on their own Today page after
sign-in. The account menu also has a Course switcher (the student's enrolled exams).

## Cross-links

- Today: next skill to its lesson and to a practice set; plan tasks to the plan; doors to every hub.
- Lesson: breadcrumb to Learn; Videos tab with a practice set per video; "Keep going" card with the
  next lesson in the same section, the traps that show up on this skill, skill map and flashcards.
- Skill map: each skill to a practice set and to its lesson.
- Practice set done: per-skill results by name, "Read the lesson" for the weakest skill, another
  set, flashcards, skill map, Today.
- Mock results: breadcrumb to Mock; "What to work on next" (three weakest skills to their lessons);
  skill bars by name; links to skill map, Mock and Today.
- Trap page: breadcrumb to the trap guide; "Where it shows up" to each skill's lesson.
- Plan tasks: practice to the Practice hub, focus to the skill map, videos to the lesson's Videos
  tab, flashcards, Spot the trap, mocks to the Mock hub.
- Leaving or ending a mock returns to the Mock tab.
