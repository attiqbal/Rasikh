# Subprocessors and Data Map (DRAFT; fill in when providers are chosen)

Published list. We update it before adding a provider and notify Guardians [30] days ahead.

| Purpose | Provider | Data they process | Location | Status |
| --- | --- | --- | --- | --- |
| Hosting and database | [TBD] | All service data, encrypted | [REGION] | Not chosen |
| Email delivery | [TBD] | Email address, message content | [REGION] | Not chosen |
| Payments | [TBD, for example a card processor] | Billing details (we do not see card numbers), plan | [REGION] | Not chosen |
| AI tutor (optional) | [TBD] | Tutor question text and approved question content, no identifiers | [REGION] | Not chosen; off by default |
| Error monitoring | [TBD] | Error traces with personal data scrubbed | [REGION] | Not chosen |
| Calculator | Desmos | Runs in the browser, only when a key is set; confirm what it sends before launch. The built-in calculator is the local fallback and sends nothing | Browser / [REGION] | Pending |

For each provider we need: a signed data processing agreement, security review, instructions that forbid training on student data and secondary use, breach notice within [48] hours, deletion on termination, and a sub-processor list of their own. (**LAWYER**)

## Data map
Where each data type lives and who can access it is tracked in `docs/security/DATA_MAP.md`; keep both in step.
