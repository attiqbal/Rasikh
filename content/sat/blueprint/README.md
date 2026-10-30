# SAT test-design database

Structured description of how the current Digital SAT is designed. It is the basis for authoring new, original questions. It contains no College Board question text.

| File | What it holds |
| --- | --- |
| `test_structure.json` | Verified section/module structure, adaptivity, tools; plus a clearly separated paper-form reference |
| `skills.json` | 30 skill families (11 Reading and Writing, 19 Math rows grouped by 4 domains), each with official difficulty bands (paraphrased) and Examutor authoring notes |
| `question.schema.json` | JSON Schema for an Examutor question item (handover minimum fields, plus answer type, accepted answers, figure alt text, calculator flag, passage id, second reviewer) |
| `source_register.json` | Every outside source considered, its status, and why |

## Provenance
- Skill names, groupings and band notes paraphrase the official *Skills Insight* document (cited per skill). Grouping into skill families is Examutor's own.
- `authoring` fields (item shape, distractor patterns, difficulty levers) are Examutor guidance, not official.
- Practice-test PDFs supplied by the owner are College Board copyright. They were used only to read the form structure; none of their text is stored here. Keep them out of this repo.

## Format note
The adaptive Digital SAT is 98 questions in 134 minutes (32 and 35 minute modules). The "digital SAT in nondigital format" practice tests are a longer, non-adaptive paper form (33 and 27 questions per module, 39 and 43 minutes). Build the simulator for the adaptive format only.
