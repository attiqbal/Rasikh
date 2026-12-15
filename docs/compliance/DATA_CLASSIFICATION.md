# Data classification (NCSA C0-C3)

Rasikh uses the four-level schema of NCSA's National Data Classification and Labelling
Guidelines (aligned with NIA Policy v2). C1 is the default for anything unlabelled; C4
(national secrets) never applies.

| Level | Meaning | In Rasikh |
|---|---|---|
| C0 | May be freely disclosed | Published standards and curriculum content, public package list |
| C1 | Internal use | Configuration, settings, calendars, reference data, aggregates with small numbers hidden, method parameters |
| C2 | Sensitive; defined roles | Staff and parent personal data, school operations, question content with answer keys (server only), audit trails |
| C3 | Highly sensitive; a small defined set of users | Children's personal data (special nature, PDPPL Art. 16): answers, marks, feedback, files, reflections, reading counts; welfare and support notes; credentials, sessions and tokens; breach register; access log |

**Where it lives.** In code, not a spreadsheet: `classify(table, level, retention)` from
`app.modules.contracts.privacy`, next to each model (tables from before 2031 are classified in
`app/modules/privacy/existing.py`). `tests/test_privacy_registry.py` fails if any table has no
classification or retention rule, or if a table holding a pupil is not part of export and erase.

**What the level changes.** C3 tables are read only through role checks and their staff reads
are logged (`log_access`); C3 never appears in logs or prompts (invariant 8); C3 exports go only
to the pupil's linked parents or the school. Files about a pupil are C3.

To list the current classification of every table:

    cd backend && uv run python -c "import app.models; from app.modules.contracts.privacy import classified; [print(c.level, c.table, '-', c.retention) for c in sorted(classified(), key=lambda c: (c.level, c.table))]"
