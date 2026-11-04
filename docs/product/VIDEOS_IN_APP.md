# Lecture videos in the app

The 102-video series (5 getting-started, 36 Reading and Writing, 61 Math) is wired to lessons.
The video files are not in the repo; the app shows each video as **Video coming** until its file
is hosted, and the practice set that goes with every video works either way.

## Where the data lives

| What | File | Owner |
| --- | --- | --- |
| Video list (label, skill, kind, title, length) | `content/sat/plans/video_catalogue.json` | curriculum |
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
