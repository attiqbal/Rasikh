# Lecture videos in the app

204 videos are wired in: series 1 (102: 5 getting-started, 36 Reading and Writing, 61 Math) and
series 2 and 3 (102 more: extra concept lessons, word banks, 11 hard walkthroughs, 12 basics,
9 test-day and strategy, 34 trap shorts, 14 app guides, 3 promos).
The video files are not in the repo; the app shows each video as **Video coming** until its file
is hosted, and the practice set that goes with every video works either way.

## Where the data lives

| What | File | Owner |
| --- | --- | --- |
| Series 1 list (label, skill, kind, title, length). The study plans read only this file | `content/sat/plans/video_catalogue.json` | curriculum |
| Series 2 and 3 list, with `group` and `draft` | `content/sat/videos/video_catalogue_extra.json` | curriculum |
| Practice set per video (skill, questions, difficulty band) | `content/sat/exercises/video-exercises.json` | curriculum |
| Lesson per skill (30) | `content/sat/lessons/*.json` | learn |

`app/modules/curriculum/videos.py` reads both video files. A lesson shows the videos whose
`skill_id` matches its own, in the order concept, worked, traps. The five getting-started videos
are on the Learn page.

## Video practice sets

`POST /students/{id}/practice-sets` with `{"exercise_id": "EXSET-..."}`. The server takes the
skill, number of questions and difficulty band from the exercise file (the client's other fields
are ignored), prefers unseen questions inside the band and tops up from the rest of the skill.
Marking, approval gating and mastery are the normal practice engine's. The set records
`exercise_id` and the band in its `selection`.

## Hosting

| Setting | Meaning |
| --- | --- |
| `EXAMUTOR_VIDEO_BASE_URL` | Where the browser fetches `<label>.mp4` and `<label>.vtt`. Empty = all videos "coming". |
| `EXAMUTOR_VIDEO_DIR` | Optional local folder; only labels whose `.mp4` is there count as ready. |

Dev box: `scripts/videos/import.sh <render folder>` copies `examutor_<label>_720p.mp4` and
`examutor_<label>.vtt` into `web/public/videos/<label>.mp4|.vtt` (git-ignored), and
`scripts/dev.sh` points the two settings there. For a real launch, upload the same names to the
chosen video host (decision pending) and set `EXAMUTOR_VIDEO_BASE_URL` to it.

The player is the browser's own `<video>` with English captions on by default. If a file fails to
load, the card falls back to "Video coming".

## Where each group shows up

| Group | Where |
| --- | --- |
| skill (concept, words, worked, hard, traps) | the lesson for its skill, in that order |
| start (5 orientation) | Learn page, "Getting started" |
| basics, test_day, app | Learn page sections, collapsed |
| trap (34 shorts, `TRAP-<code>_short-01`) | the matching Trap guide page (`/app/traps/<code>`) |
| promo | not in the app; for the public site and social |

Every series 2 and 3 video has `"draft": true` and shows a Draft tag until the audio spot-listen
and the final 1080p/480p renders are signed off. Remove the flag per video in the extra file.
The vertical 9:16 cuts are for YouTube Shorts and social; they are not uploaded to the app server.
