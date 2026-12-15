# Data protection impact assessment (DPIA): Rasikh for schools

Status: **draft for the school (controller) and a Qatar-qualified lawyer to review.** Follows the
structure of NCSA's DPIA template for regulated entities. Owner: Rasikh data protection lead.
Review: before the first real pupil, then yearly and whenever a new kind of processing is added
(each 2031 stream adds a row to section 4 when it lands).

## 1. Why a DPIA is needed
Rasikh processes children's personal data (special nature, PDPPL Art. 16) at scale, including
school-age children under 13, and offers optional AI features. Both are high-risk processing.

## 2. Description of the processing
| | |
|---|---|
| Controller | The school (or the ministry for a government pilot) |
| Processor | Rasikh (operator named in the processor agreement) |
| Data subjects | Pupils KG-Grade 12, their parents, school staff |
| Purposes | Teaching and learning (lessons, practice with feedback, marked work), parent communication, school self-review, aggregate national figures |
| Data (pupils) | First name and initial, grade, class, school-issued username, answers, marks, teacher feedback, reading-fluency counts, files the pupil or teacher uploads, consent records. Optional and school-switched: welfare notes (welfare team only), AI help logs |
| Not collected | Birth date, email, phone, photo of the child's face, location, nationality, religion, biometrics, emotion or face analysis |
| Storage | PostgreSQL and file bucket in the Doha region (DATA_RESIDENCY.md) |
| Retention | Erased 90 days after the pupil leaves (school setting, 30-730), at the next nightly run after consent is withdrawn, 30 days after creation if consent never comes |
| Recipients | School staff by role; linked parents; aggregates only to authorities; AI providers only where switched on, with minimal de-identified text |

## 3. Necessity and proportionality
- Lawful purpose: education under the school's contract with the family; explicit parental
  consent recorded in the app before a pupil can sign in (Art. 17.2).
- Data minimisation is designed in (see "Not collected"); names are first name and initial.
- Individuals' rights: privacy view, export (Art. 6, 17.3), erase on consent withdrawal (Art.
  5, 17.4), correction through the school.
- Practice signals are never reported evidence; only aggregates leave a school.

## 4. Risks and measures
| # | Risk to pupils | Likelihood / severity before | Measures (built unless noted) | After |
|---|---|---|---|---|
| R1 | Processing children's data without the NCSA permit | High / high | Hard gate: no real pupil enrolled or signed in without a recorded valid permit (`privacy/permits.py`, tested) | Low |
| R2 | Staff see more pupils than they teach | Medium / high | Authorisation by ownership on every request (invariant 7); role scopes; access log of staff views shown to parents | Low |
| R3 | Data kept too long | Medium / medium | Nightly retention job; per-table retention rules; registry test | Low |
| R4 | Erasure misses a table or file | Medium / high | Registry of every pupil table; erase engine deletes rows and bucket files; test fails on unregistered tables | Low |
| R5 | Data leaves Qatar | Medium / high | Doha bucket enforced in code outside development; database in Doha (deployment) | Low |
| R6 | AI feature exposes a child's words or gives harmful output | Medium / high | AI off by default; `ai_allowed` gate (authority, school, teacher, grade floor, parent consent); minimal prompts; teacher approves what pupils and parents see; flags to people (B9, B6) | Low-medium |
| R7 | Breach not reported in time | Low / high | Breach register with 72-hour clock; runbook; nightly report | Low |
| R8 | Uploaded file used to attack users (stored XSS) | Medium / medium | Allow-list of file types (no HTML or SVG); sandboxed, attachment downloads; signed short-lived links | Low |
| R9 | Welfare notes seen by teachers who do not need them | Medium / high | Welfare queue access by need to know (B6); C3 classification | Low (B6) |
| R10 | Pupils ranked or labelled | Low / medium | No leaderboards or rankings (never a setting, ADR 0003) | Low |
| R11 | Account takeover of staff | Medium / high | MFA for staff and SSO (B4, planned in L1) | Low (B4) |

## 5. Sign-off
Measures approved by: ____ (Rasikh) · Residual risk accepted by: ____ (school) · Data protection
lead's advice: ____ · Date: ____
