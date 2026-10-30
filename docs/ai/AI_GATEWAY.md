# AI gateway (draft)

Provider adapters behind one interface; timeouts, bounded retries, fallback, quotas, budgets, prompt versions. The tutor receives only approved item data and the student's answer; never PII. Output is schema-validated and checked against the stored key; failure falls back to the stored human-written explanation. Gateway cannot import scoring, assessment or billing.
