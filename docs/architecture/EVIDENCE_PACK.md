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

## What the pupil said in an oral check (item 33)

Code: `evidence_pack/oral.py`, table `evidence_oral_transcripts` (r0030), speech adapter
`app/modules/speech/engine.py`, screen: "What they said" under an oral check on the class's
supervised-checks page.

- The class teacher keeps what each pupil said: typed, or a draft from the server's speech
  engine that the teacher checks against what they heard, corrects and confirms. Nothing is kept
  until the teacher confirms; the transcript stores whether it was typed, drafted and confirmed, or
  drafted and corrected, with the engine and model (`oral-transcript-v1`).
- The speech engine is a swappable adapter set by the server operator, off by default:
  open-source Whisper (faster-whisper) running on Rasikh's own server, so no audio leaves it.
  A hosted engine would be another adapter, and would also need the authority's
  `feedback.ai_transfer_permitted`.
- A draft needs B9's gate for the class feature `oral_transcribe`, checked for every pupil every
  time: the authority's pupil-AI permission, the school's switch, the teacher's switch for the
  class, `ai.pupil_min_grade` (Grade 8 unless the authority lowers it, minimum Grade 4) and the
  parent's yes. Typing is always open to the teacher.
- Audio is recorded on the teacher's device, sent once for a draft (three minutes at most) and
  never stored: Whisper reads it from a private temporary file deleted when the call ends. No
  voiceprint, speaker identification, tone or emotion is ever worked out. Each draft is written to
  the pupil's access log ("who had whose voice transcribed").
- A transcript never changes a judgement, outcome or score. Staff of the class only: never in a
  pack, a report, a prompt or the pupil's profile. Erased with the pupil (C3).

Turning drafts on (operator, not a school): install the extra (`uv sync --extra speech`), set
`EXAMUTOR_SPEECH_ENGINE=whisper` and `EXAMUTOR_SPEECH_MODEL` (default `small`; Arabic is much
better with `large-v3-turbo` on a GPU), and let the server fetch the model once from Hugging Face
or point `EXAMUTOR_SPEECH_MODEL` at a local copy. If the engine cannot start, drafts are off and
teachers type.

Open: an Arabic accuracy check with a Qatari teacher (Gulf dialect, children's voices) before a
school relies on drafts; the model has not been run against real pupils' speech.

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
