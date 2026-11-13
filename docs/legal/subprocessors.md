# Subprocessors and Data Map (DRAFT; fill in when providers are chosen)

Published list. We update it before adding a provider and notify Guardians [30] days ahead.

| Purpose | Provider | Data they process | Location | Status |
| --- | --- | --- | --- | --- |
| Hosting and database | Oracle Cloud Infrastructure | All service data, encrypted | London, UK | In use |
| Email delivery | Resend (sending); Cloudflare (receiving support mail) | Email address, message content | USA / global | In use |
| Payments | Stripe (Managed Payments) | Guardian email, billing details (we do not see card numbers), package bought | UK / EU / USA | In use |
| AI tutor (optional) | Anthropic | Tutor question text and approved question content, no identifiers | USA | In use; off unless a guardian turns it on |
| Error monitoring | None | None | n/a | Not used |
| Calculator | Desmos | Runs in the browser, only when a key is set; confirm what it sends before launch. The built-in calculator is the local fallback and sends nothing | Browser | Not enabled |

For each provider we need: a signed data processing agreement, security review, instructions that forbid training on student data and secondary use, breach notice within [48] hours, deletion on termination, and a sub-processor list of their own. (**LAWYER**)

## Data map
Where each data type lives and who can access it is tracked in `docs/security/DATA_MAP.md`; keep both in step.
