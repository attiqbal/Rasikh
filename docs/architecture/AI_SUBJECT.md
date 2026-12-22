# AI as a subject, KG to Grade 12 (Rasikh 2031, stream B11)

Atif (15 Dec 2026): pupils learn what AI is, how to use it well and safely, how to build it,
and how to get the most out of it. This document explains what B11 ships, where it comes from
and the safety rules it is built to.

## Why Rasikh drafts these standards

Qatar's Ministry of Education and Higher Education has not published AI standards or an AI
syllabus (checked 15 Dec 2026). For 2026-27 it announced a stronger AI emphasis across the
stages, AI and data-science self-learning material for high school (with Injaz Qatar and Cisco
Academy), and the AI Skills programme in government schools, built by the Raspberry Pi
Foundation with Google DeepMind. Sources are in the standards file's `source.qatar_context`.

So B11 drafts a framework from public international frameworks and labels it honestly:

- **Provenance `placeholder`** (Drafted by Rasikh, not official). Every screen shows the label,
  and `standards.provenance.require_official` keeps it out of reported evidence.
- **Subject status `rasikh_authored`** (`app/modules/standards/subjects.py`): the importer accepts
  its standards, but the subject is **not in the learning loop**, readiness or national figures.
  Putting AI in the loop later is a product decision, not a code change hidden in this stream.
- **Ministry hook.** Every standard has `alignment.moehe: []`. When the ministry publishes AI
  standards, load them as an official framework and fill these lists (or switch the subject's
  framework), the same way the other subjects use the 2018 national standards.

## Sources (cited; only the UNESCO block names are reused, under CC BY-SA 3.0 IGO)

| Framework | How it is used |
|---|---|
| UNESCO AI competency framework for students (2024) | `alignment.unesco_2024`: its 12 blocks (4 aspects x understand, apply, create). Rasikh's mapping: understand from Grade 4, apply from Grade 7, create from Grade 9-10. A test checks every block is covered. |
| EC and OECD, *Empowering Learners for the Age of AI* (AILit, final June 2026) | Its four domains (Engage with AI, Create with AI, Manage AI, Shape AI) are B2's shared competency tags `ai_engaging`, `ai_creating`, `ai_managing`, `ai_shaping` (plus `data_science`). All rights reserved: cited, not copied. |
| PISA 2029 Media and AI Literacy (first draft) | `alignment.pisa_2029_mail`: its five competence areas, so Grade 9-10 work lines up with what 15-year-olds will be assessed on. |
| AI4K12 Five Big Ideas | `alignment.ai4k12`: perception, representation and reasoning, learning, natural interaction, societal impact. |
| Qatar: MCIT AI ethics guidelines, PDPPL, QNV 2030 | Ethics and governance standards (G9, G11), the Grade 12 capstone on a QNV 2030 challenge, Islamic values of amanah and justice in the principles work. |

## What is in the repository

| File | What |
|---|---|
| `content/standards/qa-ai-rasikh-2031.json` | 89 standards and 178 outcomes, KG to Grade 12, Arabic and English. Codes `AI.<KG\|G01..G12>.<strand>.<n>[.<outcome>]`. Five strands: CON what AI is, USE using AI well, CRE creating with AI, BLD building AI and data, ETH AI, people and society. Prerequisites one grade down (unofficial mapping). Built by `content/standards/tools/build_ai_subject.py`. |
| `content/curriculum/ai/activities.json` | 68 hands-on activities, each tied to standards, with the lab it uses, who may use generative AI, inputs, minutes and an Arabic and English title and summary. |
| `content/curriculum/ai/scope_sequence.json` | 38 units (2-3 a grade) with big questions and suggested hours (6 a year in KG rising to 30 in Grade 12). AI is not a timetabled ministry subject, so a school runs it as a short course or teaches the units inside computing, science or life skills, tagged with B2's cross-subject tags. |
| `content/curriculum/ai/labs.json` | The AI lab tools: six built, five specified (bias lens, energy meter, Python notebook, agent sandbox, robot kit). |
| `web/lib/ai-lab/` and `web/app/app/ai-lab/` | The AI lab page: **Teach the machine** (draw examples with a pencil, finger or mouse, train a classifier that shows which of your own drawings it compared with, test it on held-back drawings, see what it mixes up), the **Next-word machine** (a tiny Arabic or English language model from the class's sentences, with next-word probabilities), the **Data studio** (a typed or pasted class table, Arabic-Indic digits read; mean, median, range and Tukey outliers on a dot plot, with a switch to leave the outliers out and see which average moves; two labelled made-up practice tables) and the **Truth detective** (four prepared "AI answers" with source cards; pupils mark each claim true, false or not settled by the sources and point to the card; no live AI; `lib/ai-lab/truth.ts`). Built on B12's ink canvas and components; reachable from the command bar ("AI lab"). `perceptron.ts` is the logic for the neuron explorer. |
| `backend/tests/test_ai_subject.py`, `web/lib/ai-lab.test.ts` | The checks below. |

Arabic wording is a first draft: every standard carries `review: ["arabic_needs_review"]` until a
Qatari teacher has read it.

## Prompt studio (the first lab that calls a model)

`/app/ai-lab/prompts/[class]`, code in `backend/app/modules/ai_lab/` (service, API, log table
`ai_lab_prompt_runs`, migration `r0029`) and `backend/app/modules/ai_gateway/prompt_studio.py`
(challenges, the school system prompt `prompt-studio-v2`, the checklist `prompt-checks-v2`).
A pupil picks a challenge (explain to a younger pupil, summarise a Qatar text, ask for a format,
make it say what it is unsure of), writes a prompt and sees a real model's answer. They keep their
tries side by side to compare. The checklist (who it is for, format, limit, example, asks what it
is unsure of) is worked out by code on the server, never by the model, and is not a score.

- Pupils: only where `ai_allowed(..., "ai_subject_genai")` says yes (authority, school, the
  class teacher's switch, the parent's yes, never below Grade 8), checked on every run.
- Staff: may run it on the class screen for any grade (teacher operated), under the copilot gate.
- Every pupil prompt passes the safety screen first: distress is never sent to a model, the pupil
  gets the safety reply and the welfare lead gets a flag. Prompts are masked (emails, links,
  numbers) before sending. Replies pass `quality.check_text` (no marks, right language, no
  contact requests); a reply that fails is not shown.
- Every run is logged with both versions, kept for `ai.pupil_log_days`; the class's teachers
  see their pupils' runs. A daily cap per person: `ai_lab.prompt_runs_per_day` (15).
- Runs are never evidence and never reach the learning loop or reports (import-linter).

## Safety rules (each one is a test)

1. **No pupil generative AI below Grade 8,** whatever the settings. Below that, generative AI is
   only `teacher_operated`: the teacher runs it on the class screen and pupils suggest and judge.
2. **From Grade 8, only with permission.** `pupil_permitted` activities call
   `contracts.ai_access.ai_allowed(db, class_id, pupil_id, "ai_subject_genai")` before every call
   (B9 implements it: authority, school, the class teacher's switch, parent consent, and a hard
   floor below Grade 8). When refused, the activity falls back to its `if_not_allowed` mode.
3. **Glass-box labs stay on the device.** Labs with no AI service run in the browser, send
   nothing and store nothing. The AI lab page makes no network calls.
4. **No biometrics.** No activity uses pupils' faces or voices as data; sound and image work uses
   drawings, objects and class-written sentences.
5. **Any device.** Every activity that uses the pencil also works with a mouse, finger or
   keyboard (Atif, 15 Dec: fully digital, any device).
6. **Practice is never reported evidence.** Activities produce teacher evidence only.
7. **Every standard is taught.** Each standard is covered by an activity and a unit in its grade.

## Signature feature: the AI lab

The future-feeling part is that pupils do not just hear about AI, they build and break it,
safely, from KG to Grade 12: a seven-year-old teaches a machine shapes on the class tablet; a
Grade 4 pupil trains a model on their own handwritten Arabic-Indic digits that never leaves the
tablet; a Grade 6 class builds a language model from its own sentences and catches it writing
fluent nonsense; a Grade 11 pupil gives an agent goals and limits in a pretend Doha and makes it
ask before acting. It earns its place because it deepens learning (understanding beats
warnings), and it costs teachers no set-up: everything runs in the browser.

## Open items

- Arabic proof-reading by a Qatari teacher; then drop `arabic_needs_review`.
- Data studio: add checked Qatar open datasets (each dataset's licence and figures checked first).
- The other specified labs, on B12's components and ink canvas; the agent sandbox reuses the
  prompt studio's gate, log and checks.
- Prompt studio: a real-model Arabic review with a Qatari teacher once the AI key is in use;
  more challenges per grade band.
- Whether AI joins the learning loop (practice checks) is Atif's call.
- Map to the ministry's AI standards when published.
