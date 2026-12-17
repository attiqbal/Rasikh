"""adaptive module (Rasikh learning outcomes): which practice item a pupil gets next.

- method.py: adaptive-pick-v1, a deterministic two-up, one-down staircase over the pupil's own
  practice answers on one standard. Two right in a row moves the target difficulty up a step,
  one wrong moves it down. That settles where the pupil gets about seven in ten right: hard
  enough to learn from, easy enough not to give up ("desirable difficulty").

Pure functions only: no database, no AI (invariant 1). The learning loop calls it when it builds
a practice session and stores the method and target on each item (invariant 3). Practice is
never reported evidence, so nothing here can change a mark, a report or a rating.
"""
