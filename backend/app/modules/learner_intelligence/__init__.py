"""learner_intelligence module (Rasikh WS9): each pupil's learner profile and weekly focus.

Built from the pupil's own work only, never from an ability or IQ label, learning styles,
background data or wellbeing answers. Study aids: nothing here is reported evidence (red-team C1).

- mastery.py: rasikh-mastery-v1, per-standard study estimate with "based on N answers"
- signals.py: pacing (rushing, stuck, slow but sure) and help use, describing the work
- focus.py: weekly-focus-v1, scored candidates and a seeded, logged draw from the top five
- growth.py: similar-start-v1, growth beside classmates who started at the same level, with the
  minimum group applied to the group actually compared
- groups.py: groups-v1, class-level suggestions, optional small groups, "needs a conversation"
- settings.py: who sees what (percentiles off, middle marker on, minimum group 10, ...)
- ports.py / models.py / service.py: interfaces, storage (migration r0006) and the service

The focus it draws is written through the learning loop (WS4), which never lets Rasikh replace a
teacher-set focus. ai_gateway may not import this module, and this module may not import AI.
"""
