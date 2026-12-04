# Review notes for the legal documents (internal, not published)

On 2026-11-15 the eight public documents were made ready to show on the website (`/legal/...`, built
from these files by `web/scripts/build-legal.mjs`). The notes that used to sit inside the text as
**LAWYER** markers were moved here so the published pages carry only the terms themselves. Nothing
was dropped. The wording changes below were made by Claude before the lawyer's review.

Atif confirmed on 2026-11-17 that the lawyer has approved the documents. The version label is now
`1.0` in every published document and in the consent records
(`backend/app/modules/identity/service.py`), effective 17 November 2026. Consent records made during
private testing keep the label `draft-0.1` they were given at the time. Change the label in both
places together whenever the text changes.

## Wording changed on 2026-11-15
| Document | Change | Why |
| --- | --- | --- |
| Terms 1.1 | "practice service for the Digital SAT" now names the Digital SAT, the GRE and the GMAT, and lists lessons | The site sells all three courses |
| Terms 2.1, 2.2, 2.3 | Non-affiliation and "not an official score" now cover College Board, ETS and GMAC | Same |
| Terms 9 | Heading "Payments (when paid plans exist)" is now "Payments"; 9.3 says access comes from "the packages on your account", not "your subscription status" | Packages are on sale and are one-time purchases |
| Terms 9.2, 9.3 (version 1.1, 2026-12-03) | Access starts at payment; the buyer asks for it to start now and accepts losing the 14-day right to cancel (checkout tick box); refunds only while no more than 20% of the package is used, with "used" defined; faulty-content remedies kept. Old 9.3 and 9.4 become 9.4 and 9.5 | Atif's decisions on the 2026-12-03 site audit |
| Privacy 1, 3; Guardian consent; Student notice; AI tutor 5 | "SAT" replaced by "test" where the sentence is about any course | Same |
| Privacy 5 | "error monitoring" removed from the list of provider types | No error-monitoring provider is used |
| Privacy 17 | The unfilled ICO registration line was removed | Add it back with the number once the ICO fee is paid |
| Cookie notice | Table now lists the real names: `examutor_session` cookie; local storage for the form-protection token, the last student and course opened, and offline saving | Matches the code; there is no csrf cookie and no IndexedDB |
| Guardian consent | The template fields (student nickname, age band, guardian email) are worded generally | The public page is not filled in per student |
| Subprocessors | Internal to-do list and data-map pointer removed; Desmos row says "not enabled" | Published page |
| All | Proposed numbers in square brackets (30 days, 90 days and so on) are now plain numbers | Published page |

## Points for the reviewer (moved out of the documents)
- **Terms 1.5:** organisation (school, tutoring company) use needs a separate written agreement.
- **Terms 13.2:** localise the consumer-law carve-out.
- **Terms 14.2:** the liability cap (greater of 12 months' payments and USD 100): enforceability varies, and limits cannot apply to death, personal injury, fraud or where the law forbids.
- **Terms 15:** indemnities from consumers are restricted in some places; consider removing.
- **Terms 17:** US DMCA agent registration.
- **Privacy 5:** provider contracts must forbid training on student data.
- **Privacy 10:** add jurisdiction-specific notices (California, other US states, EU/UK representative if needed).
- **Privacy 11:** transfer safeguards (standard contractual clauses) for providers outside the UK.
- **Privacy 17:** ICO data protection fee registration number, once Maiz AI Ltd has registered.
- **Cookie notice:** confirm for each market that no consent banner is needed for strictly necessary storage.
- **Guardian consent:** confirm that an emailed confirmation link is acceptable for 13 to 17-year-olds in the intended markets, whether any feature needs stronger verification, and how this works with school use. Under-13 consent is out of scope.
- **AI tutor 3:** verify the provider contract (no training, retention of 30 days or less, processing only on our instructions, deletion on request).
- **AI tutor 5:** child-safety review of the self-harm and danger response; decide whether and how a guardian is told.
- **Data retention:** the timings were proposals; confirm them for each market. Since 2026-11-17 the product matches them (see `CLAIMS-TO-VERIFY.md` and `docs/operations/PRIVACY_OPERATIONS.md`).
- **Subprocessors:** for each provider we need a signed data processing agreement, a security review, instructions that forbid training on student data and secondary use, breach notice within 48 hours, deletion on termination, and their own sub-processor list. The data map is `docs/security/DATA_MAP.md`; keep both in step.
- **Content and score notice:** advertising and consumer-protection rules for marketing claims.
- **Reviewer agreement 8:** worker classification.

## Not published
`content-and-score-notice.md` (its text is shown in the product), `security-commitments.md` (internal;
several commitments are not yet verified), `reviewer-agreement.md`, this file, `README.md` and
`CLAIMS-TO-VERIFY.md`.
