# Supervised and oral evidence, and the school evidence pack (B7)

Module `app/modules/evidence_pack`, migration `r0020`, settings `policy/catalogue_b7.py`.

## Supervised in-class and oral checks
- A teacher of the class records a short check (1-5 standards) for some or all pupils: in class
  (written, practical, observed) or oral (spoken). The teacher confirms the pupils worked in
  their sight; unsupervised work is refused (it is practice and belongs in the learning loop).
- Each pupil is judged per standard: secure (1.0), developing (0.5), not yet (0.0) or absent (no
  evidence). Method `teacher-judgement-v1`, stored on every check.
- An oral check can point at a piece of the pupil's own work and record whether they could
  explain it (yes, partly, no): a prompt for a conversation, staff only.
- Optional next step (the pupil sees it) and staff note (never leaves the school, never in a pack
  or prompt).
- At most `evidence.max_checks_per_pupil_per_week` checks per pupil in seven days.
- Corrections within 14 days add a new row and stamp the old one superseded; withdrawing a check
  stops its results counting. Both retract the evidence events.
- Results on placeholder standards are kept for the teacher and never reported.

## Learner profile
B7 binds `contracts.evidence.SINK` to `evidence_profile_events`. Every stream's evidence events
land there. The profile (`learner_intelligence`) shows the latest reported evidence per standard
(`is_reported_evidence`; practice never) with the teacher's next step: to the teacher always, to
the pupil when `evidence.pupils_see_teacher_evidence` (on), to parents when
`evidence.parents_see_teacher_evidence` (off by default).

## School evidence pack (one click) and live tracker
School leaders build a pack for a school year: frozen JSON with a SHA-256, versioned per year,
downloadable as JSON or CSV (formula-safe, with a byte-order mark for Arabic). The live tracker
shows the same criteria view without storing anything. Nothing is sent to the ministry: the
school reviews and submits (LIC-8).

Contents, aggregates only (no pupil, class or teacher names or ids; figures from fewer than
`evidence.pack_min_pupils` pupils hidden):
- All 16 national identity rating criteria (`content/reports/rating-domains.json`) with the
  evidence Rasikh holds for each (WS5 reports, B7 sections, other streams' sections), gaps shown,
  and the school's own judgement and actions.
- The school's own 1-4 level per criterion and its average by domain and overall on the
  published scale (Very effective 3.50-4.00, Effective 3.00-3.49, Somewhat effective 2.00-2.99,
  Ineffective below 2.00), labelled as the school's self-assessment, never a prediction.
- B7 sections: supervised coverage of official standards by grade, latest supervised outcomes,
  gaps followed up, oral explanations, reported evidence by source.
- The 20 school educational plan sections (MoEHE template as used in 2024): Rasikh drafts facts
  for sections 8-12 in Arabic and English; the school writes its own text for every section.
- A regulatory self-review checklist (LIC-5), Rasikh's own and marked as a source gap until the
  guide's full text is in the library.

Mappings live in `content/evidence_pack/` and are always `unofficial_mapping`.

## Other streams' sections
A stream adds a section with `evidence_pack.sections.register(provider)` (key, criteria, and
`build(db, organisation_id, school_year, min_pupils)` returning aggregates only). Expected and not
yet registered: `b2.lessons`, `b3.gradebook`, `b5.parent_messages`, shown as "not connected".
