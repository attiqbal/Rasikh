# Record of processing activities (Rasikh as processor)

Status: **draft.** Follows NCSA's record of processing guideline. Kept by Rasikh's data
protection lead; each 2031 stream adds its activity when it lands. Table-level detail
(classification and retention) is generated from code: `app/modules/privacy/existing.py` and
each module's `classify()` calls.

| Activity | Controller | Data subjects | Personal data | Purpose | Recipients | Location | Retention | Security |
|---|---|---|---|---|---|---|---|---|
| School accounts and rosters | School | Pupils, parents, staff | Names (pupils: first name and initial), roles, class, grade, school-issued username | Run classes | School staff by role | Doha | Pupils: 90 days after leaving; staff: while employed plus 90 days | C2/C3, MFA for staff (B4) |
| Parental consent | School | Parents, pupils | Consent given or withdrawn, method, time | Lawful basis (Art. 17) | School leaders | Doha | Kept as evidence (ids only) | C3, append-only |
| Learning loop and practice | School | Pupils | Answers, marks, attainment by standard | Teaching and feedback | Teacher, pupil, linked parent | Doha | With the pupil | C3 |
| Reports and support plans | School | Pupils | Period results, support plan notes | Teaching, parent reports | Teacher, leaders, parent | Doha | With the pupil | C3 |
| Files (2031) | School | Pupils, staff | Uploaded work, resources | Lessons and submissions | By owning feature | Doha bucket | Pupil files with the pupil; others per purpose | C2/C3, signed links |
| Access log (2031) | School | Pupils, staff | Which staff role viewed which pupil's data, when | Transparency to parents | Parents, leaders | Doha | 1 year | C3 |
| Privacy requests (2031) | School | Pupils | Export and erase job ids and counts | Evidence of rights handled | Rasikh, school | Doha | 3 years | C2 |
| Breach register (2031) | Rasikh and school | Any | Description, categories, counts (no names) | PDPPL Art. 13-14 | Rasikh, school, NCSA | Doha | 5 years after closing | C3 |
| National aggregates | Authority | None (aggregates) | Counts with small numbers hidden | Policy | Authority | Doha | As published | C1 |
| AI help (optional) | School | Pupils | Minimal de-identified text of the task | Hints and teacher drafts | Model provider (listed per school) | Provider region, see processor terms | Logs: per B9 | C3, off by default |
| Email (inherited) | Rasikh | Parents, staff | Email address, message | Sign-in and notices | Email provider | Provider region | Per provider terms | C2 |

Sub-processors (to list with location and terms before go-live): cloud provider (Doha region),
email provider, AI model provider (only if switched on), meeting providers (B8, per school).
