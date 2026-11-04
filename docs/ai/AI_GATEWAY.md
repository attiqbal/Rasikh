# AI gateway (draft)

Provider adapters behind one interface; timeouts, bounded retries, fallback, quotas, budgets, prompt versions. The tutor receives only approved item data and the student's answer; never PII. Output is schema-validated and checked against the stored key; failure falls back to the stored human-written explanation. Gateway cannot import scoring, assessment or billing.

## Who answers "Ask tutor"

| Student situation | Who answers |
|---|---|
| No guardian consent yet | Nobody (403, "A guardian must confirm consent first.") |
| A mock exam is in progress | Nobody (409) |
| Otherwise, and the AI is not set up, not paid for (`EXAMUTOR_AI_TUTOR_ACCESS`), or the guardian has not ticked "Allow the AI tutor" | The **built-in tutor** (`builtin-v1`, `app/modules/ai_gateway/builtin.py`) |
| Otherwise | The AI (`tutor-v1` / `lesson-ask-v1` prompts); any failed check falls back to the built-in answer |

The built-in tutor uses no AI and no network. It only picks stored, human-written text: after a
practice answer it explains the student's choice from `distractor_rationales`, then the correct
answer, `explanation` and `solution_steps`, and answers "why not B?" or "show the steps"; in a
lesson it quotes the notes the student has reached that best match the question. Because nothing
is sent to an AI, it needs no AI consent and the student's words are not stored (only that a turn
happened). Its turns do not count towards the AI daily cap. Replies say `source: "builtin"`.

## Setting up a real AI

Only Claude (Anthropic) is wired in so far; another provider is one more adapter in
`provider.py`. In `deploy/.env` (or the shell for local dev):

```
EXAMUTOR_AI_PROVIDER=anthropic
EXAMUTOR_AI_API_KEY=<the key, from the provider's console>   # secret: never commit or log it
EXAMUTOR_AI_MODEL=                                             # empty = claude-opus-5-5
EXAMUTOR_AI_TUTOR_ACCESS=all                                   # private test; "paid" once billing exists
```

Then restart the API (`deploy/deploy.sh --no-pull` on the server). A missing key falls back to the
built-in tutor with a warning in the log rather than an error. Each student still needs the
guardian's "Allow the AI tutor" tick. Replies are requested as JSON matching
`{"reply", "stated_answer"}`; a refusal, cut-off reply or API error shows the built-in answer.
Before a public launch: sign the provider's data processing agreement, run the golden set
(`EVALUATION_POLICY.md`) and decide the daily cap (`EXAMUTOR_AI_TUTOR_DAILY_CAP`, default 30).
