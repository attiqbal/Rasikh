# NIA gap assessment (first pass)

Status: **first internal assessment, 15 Dec 2026** (DATA-7). Against the National Information
Assurance Policy v2 domains (NIA Manual v2) and the NIA certification scoping standard v3.2.
Needed before Rasikh connects to ministry platforms (decision D2); certification scope to be
agreed with NCSA in stage L5. "Met" means built or documented in this repository; "Partly" means
some controls exist; "Gap" means nothing yet. Evidence is a path in this repo. Organisational
controls (governance, people, physical) belong to the Rasikh operating company and are gaps
until that company documents them.

## Security governance and processes (part B)
| Domain | Status | Evidence / what is missing |
|---|---|---|
| IG Governance structure | Gap | Name an information security owner and data protection lead; security policy approved by management |
| RM Risk management | Partly | DPIA.md covers privacy risk; need an information security risk register and yearly review |
| TM Third-party security | Partly | PROCESSOR_AGREEMENT.md; sub-processor list and their security evidence still to collect (cloud, email, AI, meeting providers) |
| DL Data labelling | Met | NCSA C0-C3 per table in code, test-enforced (DATA_CLASSIFICATION.md) |
| CM Change management | Partly | Pull requests, CI checks, review before merge; need a written change policy and production change log |
| PS Personnel security | Gap | Background checks, confidentiality agreements, leaver process |
| SA Security awareness | Gap | Yearly training record for staff |
| IM Incident management | Partly | BREACH_RUNBOOK.md, breach register with 72-hour clock; need a general security incident procedure and contact with Q-CERT |
| BC Business continuity | Partly | Backups offsite and restore test (deploy/, app/privacy/job.py `--redelete`); need RTO/RPO targets and a tested continuity plan |
| SM Logging and monitoring | Partly | Admin audit events, privacy access log, privacy job log; need central log collection, alerting and retention policy |
| DR Data retention and archival | Met | Nightly retention job, per-table retention rules, erase engine |
| DC Documentation | Partly | This compliance pack, ADRs; need an asset inventory |

## Security controls (part C)
| Domain | Status | Evidence / what is missing |
|---|---|---|
| CS Communications security | Partly | TLS via Caddy; need TLS configuration baseline recorded |
| NS Network security | Partly | Managed cloud networking; need network diagram, firewall rules, segmentation of database |
| GS Gateway security | Gap | Needed for the ministry link: gateway design, cross-domain risk review (NS/IE controls) |
| PR Product security | Partly | Dependencies pinned (uv.lock, package-lock); need vulnerability scanning in CI |
| SS Software security | Partly | Server-side authorisation on every request (invariant 7), idempotent writes, input validation, file-type allow-list, security headers, secret scan in CI; need SAST and a penetration test |
| SU System usage | Gap | Acceptable use policy for staff |
| MS Media security | Partly | No removable media in the service; cloud disposal by provider; document it |
| AM Access control | Partly | Role-based access, short-lived signed file links, staff access logged; MFA and SSO for staff in B4 |
| CY Cryptography | Partly | TLS, provider encryption at rest, Argon2 passwords, HMAC-signed links; need key management procedure and key rotation record |
| OS Portable devices | Gap | Policy for staff devices |
| PH Physical security | Met (inherited) | Cloud data centre in Doha region; obtain the provider's certifications |

## Next steps (owner: Rasikh operator)
1. Name the security owner and data protection lead (IG). 2. Write the security policy set
(SU, PS, SA, OS, CM). 3. Add vulnerability scanning and SAST to CI (PR, SS). 4. Agree RTO/RPO
and test restore (BC). 5. Central logging and alerting (SM). 6. Design the ministry gateway with
NCSA before D2 work starts (GS). 7. Penetration test before the first real pupil.
