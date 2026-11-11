# Flashcards (study decks) for every exam

Status: built on branch `claude/project-thread-97bz98`, no PR, not deployed. All deck content is
**draft** until a person reviews it.

## What a student gets

Flashcards sit under **Practice** (the existing "Flashcards" door, now with a due badge). No new
tab and no sub-menu: Practice → Flashcards → a deck, each with a back link.

1. **Flashcards hub** (`/app/s/<id>/cards`): exam chips (only exams the student is enrolled in),
   a "Today" card with how many cards are due and how long it should take, one button to review
   everything due, **Your misses** (the old miss-based cards, now at `/cards/misses`), and the
   decks grouped by kind: Words, Formulas and facts, Rules, Strategy, Traps. Each deck shows a
   bar of mastered (lime), learning (orange) and new.
2. **Deck page** (`/cards/<deck>`): progress, a difficulty filter (all, easy, medium, hard), and
   three ways to use the deck:
   - **Study**: due cards first, then up to 10 new ones. "Go through every card" crams the whole
     deck without waiting for due dates.
   - **Quiz**: 5, 10 or 20 multiple-choice questions, weakest cards first.
   - **Every card**: the whole deck as a searchable list with each card's stage (a study sheet).
3. **Study session** (`/cards/study`): tap to turn the card over, then rate it **Again, Hard,
   Good, Easy**. Each button shows when the card will come back ("10 min", "4 d"). Swipe right =
   Good, left = Again; keys Space and 1 to 4. "Again" puts the card at the back of the session.
   SAT cards link to the skill's lesson (and the tutor there) for "go deeper".
4. **Quiz** (`/cards/quiz/<id>`): four choices, marked on the server. After answering, every
   choice is explained (the right one, and which card each wrong one belongs to). Vocab decks
   also ask the other way round (meaning → word). The score screen lists the misses and offers
   "Study the misses". A quiz is a study check, never a test score.

## Content

`content/<exam>/flashcards/<deck>.json`, one file per deck. Original writing only
(`"source": "original"` is required by the loader).

| Exam | Decks | Cards |
| --- | --- | --- |
| SAT | Words in context, Math formulas and facts, Grammar and punctuation rules, Transition words, Answer traps | 107 |
| GRE | High-value GRE words, Quant facts and formulas, Question-type moves | 76 |
| GMAT | Quant facts and shortcuts, Data sufficiency rules, Critical reasoning moves, Data Insights moves | 55 |

CFA Level I has no decks yet; the hub shows an empty state for any exam without decks.

Each card: `id` (stable), `v` (bumped on any edit after review, invariant 4), `level`, `skill`
(must exist in the exam's `blueprint/skills.json`), `front`, `back`, optional `example`.
The loader rejects unknown kinds, unknown skills, duplicate ids, two cards with the same answer
(a quiz could not tell them apart), and an `approved` deck without `review.reviewed_by`.

**Review and release.** Decks are served only when `status` is `approved`. For a private review,
set `EXAMUTOR_SHOW_DRAFT_DECKS=true` on the API; drafts then appear with a Draft tag. To approve a
deck after checking it: set `status` to `approved` and fill `review.reviewed_by` and
`review.reviewed_at`. Math notation is plain text (x^a) for now.

## How it works (backend)

- `learn/decks.py`: loads and checks deck files; builds quizzes (the right option is the card's
  own answer; distractors are other cards' answers, nearest skill and level first).
- `learn/spaced.py`, schedule `spaced-v1` (pure): ratings change an interval and an ease.
  New card: Hard/Good 1 day, Easy 4 days. Later: Hard ×1.2, Good ×ease, Easy ×ease×1.3; Again
  = 10 minutes and ease −0.2. Ease stays between 1.3 and 3.0, intervals cap at 180 days. A card
  21 days or more out is "mastered".
- Tables (migration 0018): `learn_deck_card_state` (one row per student and card, with the card
  version and schedule version) and `learn_deck_quizzes` (questions with keys, answers, score,
  `deck-quiz-v1`).
- API: `GET /students/{id}/decks`, `GET /students/{id}/decks/{deck}`, `GET /students/{id}/study`,
  `POST /students/{id}/decks/{deck}/cards/{card}/review` (Idempotency-Key),
  `POST /students/{id}/decks/{deck}/quizzes` (Idempotency-Key), `GET /deck-quizzes/{id}`,
  `POST /deck-quizzes/{id}/answers` (first answer stands).
- Rules: ownership on every call; only enrolled exams; writes need guardian consent (as for
  practice); no study or quizzes while a mock exam is open; nothing reaches scoring.

## Ideas taken from NotebookLM's learning tools

NotebookLM (Google) generates flashcards, quizzes, study guides, mind maps and audio or video
overviews from a user's own sources. What we took and what we left:

| NotebookLM | Examutor |
| --- | --- |
| Flashcards you flip, with an "Explain" button | Taken: flip cards, and "Go deeper" links to the lesson and tutor (SAT). No AI writes card text. |
| Quizzes with an explanation for every choice | Taken: every option explained after answering, marked on the server. |
| Choose fewer or more cards, easier or harder, a topic focus | Taken: 5/10/20 quiz size, difficulty filter, decks per topic and skill. |
| Study guide / briefing doc | Taken in a simple form: "Every card" searchable list per deck. |
| Track which cards you know | Taken and extended: real spaced repetition with due dates and mastered/learning/new. |
| Cards and quizzes generated by AI from any upload | Left out: content is original, written and human-reviewed, so answers are always right and nothing is copied. |
| Audio and video overviews | Left out here: Examutor already has its own lecture videos per lesson. |
| Mind maps | Left out for now: the Learn path and skill map already show how topics connect. |
| Sharing decks | Left out: no student-made content yet. |

Possible next steps: approve decks after review; proper maths rendering on cards; "make cards
from this lesson" buttons; decks for CFA Level I; a daily flashcards line on Home.
