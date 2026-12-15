"""lessons module (Rasikh 2031, B2): teachers' lessons, tagged to Qatar standards, released to
classes.

A lesson is written once, published as an immutable version, and released to one or more classes
on a date (and, once B1 lands, a timetable slot). The Rosenshine template (review, small steps,
worked example, check everyone, guided and independent practice) is offered first because the
evidence for explicit teaching is strong, but it is optional: a teacher can use a free plan, and
a school decides whether the core parts are required (LIC-5: schools keep their methods).

- template.py: the templates (content/lessons/rosenshine-v1.json, free-v1), bilingual guidance
- models.py: lessons, versions, attached resources, class plans (migration r0015)
- service.py / api.py: the service and the HTTP API; `lesson_text` for B9's ask-this-lesson and
  `taught_standards` for B3's spaced retrieval
- privacy.py: staff authorship export and erase (B0 privacy hook)

Pupils see only the pupil text and attached resources of lessons released to their class;
teacher notes and check questions never reach them. Nothing here is a score.
"""
