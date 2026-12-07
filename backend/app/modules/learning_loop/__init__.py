"""learning_loop module (Rasikh WS4): the five-step learning loop, in every subject that has
official standards loaded (Arabic first; English, maths, science and computing from Phase 3).
Islamic education and Qatar history are refused until their official standards are found
(`standards.subjects`).

Assignments, sittings and focus standards carry their subject (r0008): a diagnostic in one
subject suggests focus in that subject only, and a teacher's focus in one subject never blocks
Rasikh's suggestions in another. The practice session cap and the break after it count all
subjects together, because they protect the pupil, not the subject.

Check (a short start-of-period diagnostic), plan (a few focus standards per pupil, small-group
suggestions for the teacher), practise (short sessions with hints and feedback), feedback, and
re-check (a short parallel form for pupils still below the minimum).

Evidence rule (red-team C1, ADR 0003): practice signals are never reported evidence. Results are
reported evidence only from supervised windows; national evidence only from supervised windows an
authority pushed and locked; and never while any input is placeholder data (`evidence.py`).

- settings.py: WS4's registered policy settings
- evidence.py: evidence tiers and the "reportable" rule
- windows.py: assessment windows, who may push, lock and edit them
- bands.py: attainment band profiles (measurement profiles; placeholder until a partner sets them)
- integrity.py: rapid-guess and implausible-change flags
- attainment.py: deterministic, versioned per-standard scoring with N and an uncertainty range
- forms.py: two parallel diagnostic forms with anchor items and per-pupil order
- planning.py: focus standards, small-group suggestions and who needs a re-check
- wellbeing.py: practice session cap and quiet hours (WS0 wellbeing settings)
- tracks.py: Arabic track (native or additional language) with who set it, when and why
- models.py / service.py: storage (migration r0003) and the service other modules call

Semesters and terms come from WS3's calendar (`Schools.term_on`), not from this module.
"""
