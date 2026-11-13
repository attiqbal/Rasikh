# Security and Breach Response Commitments (DRAFT)

**Commitments we design for** (each maps to code or process; see `docs/security/THREAT_MODEL.md`):
- Encryption in transit (TLS) and at rest.
- Passwords hashed with Argon2id; 15-character minimum; breached-password check; no forced rotation.
- Session cookies HttpOnly, Secure, SameSite; server-side revocation; rate limits on sign-in, reset and consent emails.
- Ownership checked on every request (invariant 7); admin access least-privilege with audit events.
- No secrets, answers or personal data in logs or repositories (invariant 8); secret scanning in CI.
- Dependency and container scanning in CI; patches for critical issues within [7] days.
- Daily backups, [35]-day retention, restore tested at least quarterly.
- Separate dev, staging and production data; no real student data in staging.
- Staff and contractors sign confidentiality terms; only a minimal group can access production data.

**Breach response**
1. Detect and contain; preserve evidence.
2. Assess within 24 hours: what data, whose, risk.
3. Notify the legal contact; decide notifications. Regulators within the legal limit (for example 72 hours under GDPR/UK GDPR, state laws vary). Affected guardians and adults without undue delay.
4. Notice content: what happened, what data, what we've done, what they should do, contact.
5. Fix the cause, write a post-incident review within [14] days, update the threat model.

**Responsible disclosure:** support@examutor.com; we acknowledge within [3] days and will not take legal action against good-faith research.
