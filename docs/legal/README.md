# Legal documents

**Status: version 1.0, approved by Examutor's lawyer (confirmed by Atif on 2026-11-17).** The eight public documents are published on the website under `/legal/` and the consent records store the same version label (`backend/app/modules/identity/service.py`). The first drafts were written by Claude for Atif on 2026-10-30. A material change to a published document needs a new version number in the document and in the code together, and people who accepted the old version are asked again where the change affects them. The three unpublished documents (content and score notice, security commitments, reviewer agreement) are still working drafts.

**Operator (2026-11-13):** Examutor is a trading name of Maiz AI Ltd, a company registered in England and Wales, company number 17579512 (Certificate of Incorporation, Companies House, 13 Nov 2026). Filled into the Terms, Privacy Policy, Guardian Consent, Reviewer Agreement and footer notice. Registered office: 20 Wenlock Road, London, N1 7GU, England. Still needed from Atif: ICO data protection fee registration number, and governing-law wording confirmed by the lawyer.

**Published (2026-11-15, version 1.0 from 2026-11-17):** documents 1 to 6, 8 and 9 are shown on the website under `/legal/` (Terms, Privacy, Guardian Consent, Student Notice, AI Tutor Terms, Data Retention, Subprocessors, Cookies). `web/scripts/build-legal.mjs` turns these files into `web/lib/legal.json`, and `npm test` fails if the two drift apart, so edit the text here and run `npm run legal` in `web/`. The reviewer's notes that used to be marked **LAWYER** inside the text are in [REVIEW-NOTES.md](REVIEW-NOTES.md). Atif reported on 2026-11-12 that his lawyer has checked the documents; the version label stays `draft-0.1` until he confirms the final wording.

In the unpublished documents, placeholders in `[SQUARE BRACKETS]` must still be filled in and anything marked **LAWYER** is a point where legal judgement is needed.

## Set of documents

| # | Document | Who accepts it | When |
| --- | --- | --- | --- |
| 1 | [Terms of Service](terms-of-service.md) | Guardian (for themselves and as the student's guardian) and any student 18+ | Account creation |
| 2 | [Privacy Policy](privacy-policy.md) | Published; linked everywhere; summary shown at consent | Always visible |
| 3 | [Guardian Consent Agreement](guardian-consent.md) | Guardian, by email confirmation link | Before a student under 18 saves any data |
| 4 | [Student Notice](student-notice.md) | Shown to the student (plain language) | Sign-up and settings |
| 5 | [AI Tutor Terms and Consent](ai-tutor-terms.md) | Guardian opts in; student 18+ opts in | Before the AI tutor is turned on |
| 6 | [Data Retention and Deletion Policy](data-retention-policy.md) | Internal and published in the Privacy Policy | Always |
| 7 | [Content, Score and Non-Affiliation Notice](content-and-score-notice.md) | Shown in the product and footer | Always |
| 8 | [Subprocessors and Data Map](subprocessors.md) | Published list | Always; updated before a new provider is used |
| 9 | [Cookie and Storage Notice](cookie-notice.md) | Published | Always |
| 10 | [Content Reviewer Agreement](reviewer-agreement.md) | Outside question reviewers | Before any review work |
| 11 | [Security and Breach Response Commitments](security-commitments.md) | Internal, summarised in the Privacy Policy | Always |

## How the consent flow maps to the product
1. Guardian creates the account (or a student 13 to 17 starts sign-up and names a guardian's email).
2. Guardian accepts the Terms and gives Guardian Consent through an emailed link; version of each document and the time are stored.
3. Only then can the student save progress, take a mock, or use optional features.
4. Optional consents are separate switches: AI tutor, product-improvement research use of de-identified responses, marketing email. Each can be withdrawn at any time.
5. When a document changes materially, accepted versions are compared and re-consent is requested.

## Facts the drafts rely on (verify)
- Examutor is an independent service, not affiliated with or endorsed by College Board. "SAT" is a registered trademark of College Board.
- Students are 13 or older. Under-13 users are not permitted in the first release.
- US-focused; some international users possible. GDPR / UK GDPR terms are included as a baseline (**LAWYER**).
- The AI tutor, email delivery, hosting, payments and error monitoring are provided by third parties not yet selected.
- Payment is handled by a payment processor; Examutor does not store card numbers.
- Research sources used for the privacy design are listed in `docs/architecture/BUILD_PLAN.md` section 1.6.

## Product requirements these documents create
Tracked here so the build matches the promises:
- Consent records table: user, document, version, accepted_at, method, withdrawn_at.
- Guardian email verification and a guardian dashboard (view, export, delete, withdraw consent, toggle AI tutor and research use).
- Export (machine-readable) and deletion workflow with the timelines in the retention policy.
- Data minimisation: no analytics trackers, no advertising identifiers, no precise location, no biometrics, no date of birth stored beyond an age band and the 18th-birthday date.
- Logs contain no answers, tokens or message bodies (invariant 8).
- Breach response runbook and notification templates.
