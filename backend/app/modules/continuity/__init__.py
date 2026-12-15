"""continuity module (Rasikh 2031, stream B8): school closure mode.

One switch, for a school leader, when the building cannot open (weather, health, security,
building problems): the class timetable becomes a remote timetable of short live lessons and
self-paced sessions; families are told at once; each day a light reachability check shows which
pupils the school has not heard from, so staff can phone them; printable and offline lesson packs
reach pupils with no device or weak internet; and on return the teacher sees which standards
were taught remotely and which pupils need catching up, to plan re-checks in the learning loop.

- ports.py: what continuity needs from the timetable (B1) and lessons (B2), as interfaces with
  slots B1 and B2 bind when they merge; until then a closure works from sessions teachers add
- settings.py: continuity.* (live minutes per day by stage, session length, default provider,
  check-in cut-off, days before a welfare flag)
- packs.py: pack-v1, a self-contained bilingual HTML pack that prints and works offline
- models.py / service.py / api.py: closures, remote sessions, reach checks, welfare flags and
  lesson packs (migration r0021, shared with `meetings`)

Deterministic code only: no AI decides who is unreachable, and a welfare flag goes to people
(B6's queue), never a label on the pupil.
"""
