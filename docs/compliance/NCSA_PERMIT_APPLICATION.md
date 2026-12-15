# Draft: special-nature processing permission request (NCSA form PDPPL-02040402E v2.0)

Status: **draft answers, not filed.** Children's personal data is special-nature data (PDPPL
Art. 16) and may be processed only after the competent department's permission. Rasikh holds
real pupils off until a permit is recorded (`privacy_permits`; DATA-1).

**Who files.** The controller files. For pupils, the controller is the school (or, for a
government pilot, the ministry). Rasikh, as processor, prepares this pack for the controller and
can file a platform-level request if NCSA accepts one for a processor serving many schools. Ask
NCSA which it prefers before filing; the code supports a permit for the platform, one authority,
or one school.

## Details of the controller
To be completed by the school: name, CR or licence number, industry (private education), person
in charge of data privacy, website, contact.

## Details of the processing activity
- **Purpose.** Help pupils learn and teachers teach the Qatar curriculum: lessons, practice with
  feedback, teacher-marked work, short supervised check-ins, reports to parents, and school
  self-review. National figures leave a school only as aggregates with small numbers hidden.
- **Permitted reason (lawful purpose).** Contractual purpose: the school provides education to
  the pupil and uses Rasikh to do it. Consent is also collected (below).
- **Additional condition.** Parental consent: a linked parent gives explicit consent in the app
  before the pupil can sign in; consent can be withdrawn at any time, after which the pupil's
  data is erased at the next nightly run (PDPPL Art. 17.2 and 17.4).
- **Categories of special-nature data.** Children's data (names as first name and initial,
  grade, class, answers, marks, teacher feedback, reading-fluency counts). Where a school uses
  the welfare queue or support plans: notes that may relate to psychological condition; access
  is limited to the welfare team (need to know). No ethnic origin, religion, biometrics or
  criminal data is collected. Islamic education marks record attainment only, not belief.
- **Cross-border transfer.** None for stored data: database and files are in the Doha region
  (DATA_RESIDENCY.md). AI features, off by default, send minimal, de-identified text to a model
  provider only where the school and authority switch them on; each such provider is listed in
  the record of processing with its location and processor terms.
- **Necessity and proportionality.** Teaching and feedback need to know which pupil answered
  what. Rasikh keeps the minimum: no birth date, no email, no photo of the child, school-issued
  usernames, first name and initial only, short retention (90 days after leaving by default).
- **DPIA.** Attached (DPIA.md).

## Data privacy protection measures (evidence to attach)
- Personal data management: registry of every table with classification and retention
  (DATA_CLASSIFICATION.md), export and erase engine, job log (`privacy_jobs`).
- Breach response: BREACH_RUNBOOK.md and the breach register (`privacy_breaches`).
- Training: staff privacy training record (to be kept by Rasikh's data protection lead).
- Policies: privacy notice (PRIVACY_NOTICE.md), processor agreement (PROCESSOR_AGREEMENT.md).
- Retention and deletion: nightly job (`app/privacy/job.py`); records of erasure kept as ids.
- Security: TLS in transit, encryption at rest by the cloud provider, signed short-lived file
  links, server-side authorisation on every request, staff access logged in the access log,
  MFA for staff (B4), NIA gap assessment (NIA_GAP_ASSESSMENT.md).
- Individuals' rights: parent export and privacy view in the app; erase on consent withdrawal.

## Declaration
Signed by the controller's authorised signatory.
