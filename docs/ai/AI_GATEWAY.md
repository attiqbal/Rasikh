# AI gateway (draft)

Provider adapters behind one interface; timeouts, bounded retries, fallback, quotas, budgets, prompt versions. The tutor receives only approved item data and the student's answer; never PII. Output is schema-validated and checked against the stored key; failure falls back to the stored human-written explanation. Gateway cannot import scoring, assessment or billing.

## Who answers "Ask tutor"

| Student situation | Who answers |
|---|---|
| No guardian consent yet | Nobody (403, "A guardian must confirm consent first.") |
| A mock exam is in progress | Nobody (409) |
| Otherwise, and the AI is not set up, not paid for (`EXAMUTOR_AI_TUTOR_ACCESS`), or the guardian has not ticked "Allow the AI tutor" | The **built-in tutor** (`builtin-v2`, `app/modules/ai_gateway/builtin.py`) |
| Otherwise | The AI (`tutor-v2` / `lesson-ask-v1` prompts); any failed check falls back to the built-in answer |

The built-in tutor uses no AI and no network. It only picks stored, written text, and is free
for every consented student. Since `builtin-v2` (2026-11-04) it coaches instead of repeating the
page:

- **Hints before answering** come from the item's own ladder, else the skill playbook
  (`content/sat/tutor/skill_playbooks.json`, one per skill: three hints, the method, a speed tip
  and a self-check), else generic wording. Reading and Writing items have no hints of their own,
  so they get the skill ladder. After the third hint the skill's lesson is linked. Nothing about
  traps or the answer is used before the answer is saved.
- **After answering** the opener says why the chosen option is wrong, names the trap it sets
  (and, if the trap profile shows it has caught this student at least 3 times, says so kindly),
  gives the trap's quick check, and offers taps: *Walk me through it* (one step per tap, the
  student tries each step first; item steps, else the playbook method ending with this item's
  explanation), *Why is X wrong / right*, *Why not the others*, *Show me the trap*, *Explain it
  simpler*, *How do I go faster*. Links: the trap page, the lesson (with its videos) and
  *Try 3 like this* (a 3-question set on the same skill). A right answer marked "guessing" gets
  the reason, so the point becomes a sure one.
- **Typed messages** are matched to the same intents (deterministic, `builtin.intent_of`); a
  message that matches nothing gets the best-matching sentence of the explanation.
- **Safety for minors**: harm and abuse wording (teen phrasings included) gets the caring reply
  with no model call; stress gets reassurance and one small next step; personal details or
  off-app contact (email, phone, social accounts, meeting up) get a fixed reminder and are
  never sent to an AI. The tutor stays off during a mock, as do hints and safety cards.

Because nothing is sent to an AI, it needs no AI consent and the student's words are not stored
(only that a turn happened). Its turns do not count towards the AI daily cap. Replies say
`source: "builtin"` and carry `suggestions` (taps) and `links`. Sample conversations:
`TUTOR_TRANSCRIPTS.md`.

The AI prompt `tutor-v2` gets the same skill method, hint ladder, trap names, the student's top
traps and their confidence, and is told to teach one step at a time in a warm, brief tone. Its
replies get the same taps. Re-run the golden set before launch (`EVALUATION_POLICY.md`).

## Setting up a real AI

Only Claude (Anthropic) is wired in so far; another provider is one more adapter in
`provider.py`. In `deploy/.env` (or the shell for local dev):

```
EXAMUTOR_AI_PROVIDER=anthropic
EXAMUTOR_AI_API_KEY=<the key, from the provider's console>   # secret: never commit or log it
EXAMUTOR_AI_MODEL=                                             # empty = claude-haiku-5-5 ($0.10/$0.50 per M tokens in/out); claude-sonnet-5-5 is $2/$10, 20x (list prices checked 22 Dec 2026)
EXAMUTOR_AI_TUTOR_ACCESS=off                                   # off = only students who bought or were given the AI tutor; all = everyone (private test)
```

Then restart the API: `cd /opt/examutor/deploy && sudo docker compose up -d --no-deps api` (or
`deploy/deploy.sh --no-pull`). A missing key falls back to the
built-in tutor with a warning in the log rather than an error. Each student still needs the
guardian's "Allow the AI tutor" tick. Replies are requested as JSON matching
`{"reply", "stated_answer"}`; a refusal, cut-off reply or API error shows the built-in answer.
Before a public launch: sign the provider's data processing agreement, run the golden set
(`EVALUATION_POLICY.md`) and decide the daily cap (`EXAMUTOR_AI_TUTOR_DAILY_CAP`, default 30).
