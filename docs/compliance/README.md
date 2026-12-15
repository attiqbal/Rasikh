# Rasikh compliance pack (B0, Rasikh 2031)

Drafts written by the build team on 15 Dec 2026 against Qatar's PDPPL (Law 13 of 2016), the NCSA
guidelines for regulated entities, the NCSA data classification guidelines and the National
Information Assurance (NIA) Policy v2. **Every document here is a draft until a Qatar-qualified
lawyer and the school (as data controller) have reviewed it.** Sources are in the project's
Qatar library (`qatar-library/business/data-digital/`).

| Document | Requirement | Status |
|---|---|---|
| [NCSA_PERMIT_APPLICATION.md](NCSA_PERMIT_APPLICATION.md) | DATA-1, PDPPL Art. 16 | Draft answers for form PDPPL-02040402E; not filed |
| [DPIA.md](DPIA.md) | DATA-4 | Draft, attach to the permit application |
| [RECORD_OF_PROCESSING.md](RECORD_OF_PROCESSING.md) | DATA-4 | Draft |
| [PRIVACY_NOTICE.md](PRIVACY_NOTICE.md) | DATA-2, DATA-4, PDPPL Arts. 9 and 17 | Draft, Arabic and English, child version included |
| [PROCESSOR_AGREEMENT.md](PROCESSOR_AGREEMENT.md) | DATA-5 | Template |
| [BREACH_RUNBOOK.md](BREACH_RUNBOOK.md) | DATA-3, PDPPL Arts. 13-14 | Runbook and notice templates in both languages; register built |
| [DATA_CLASSIFICATION.md](DATA_CLASSIFICATION.md) | DATA-6 | Every table classified in code; test enforces it |
| [DATA_RESIDENCY.md](DATA_RESIDENCY.md) | DATA-6 | Doha region enforced in code |
| [NIA_GAP_ASSESSMENT.md](NIA_GAP_ASSESSMENT.md) | DATA-7 | First assessment |
| [WCAG_AUDIT.md](WCAG_AUDIT.md) | DATA-16 | Audit of existing screens and fixes |

What the code enforces (so these documents describe real behaviour):
- No real pupil is enrolled or signs in unless a recorded, valid NCSA permit covers the school
  (`app/modules/privacy/permits.py`, tested).
- Every table carries an NCSA classification and a retention rule; every table holding a
  pupil's data is part of export and erase (`tests/test_privacy_registry.py`).
- Parents and school leaders can see who viewed a child's data, where it is stored, and download
  a full copy (`/api/v1/privacy/pupils/{id}/view` and `/export`).
- Files are stored only in the Doha region outside development (`app/modules/files/backends.py`).
- Breaches are logged with a 72-hour clock; the nightly job reports any that need action.
