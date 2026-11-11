# ADR 0002: AI-judged practice marks for written answers

Status: accepted 2026-11-11 (owner decision, Atif: "you have my OK on everything").
Context: CFA Level III has essay (constructed-response) questions. CFA Institute grades them by
hand against guideline answers. Invariant 1 said an LLM never decides scores, which would leave
written answers unmarked.
Decision: invariant 1 stays in full for answer keys of objective items, timers, routing,
entitlements and readiness bands. A written-answer mark is a labelled **practice mark**: an AI
marker judges each rubric point and must quote the learner's own words as evidence, and code adds
the points (`app/modules/essay_marking`). Numbers are checked by code. Practice marks carry the
marking method, prompt and model versions (invariant 3), never affect entitlements, routing or
timers, and can be disputed by the learner. `ai_gateway` still imports no scoring code
(invariant 2, enforced by import-linter; a new contract also keeps it out of essay marking).
A marker may only be released if it passes the gates in `essay_marking/evaluation.py`.
Consequences: readiness bands that include essay marks say how much they rely on them. The tests
show the marker applies our rubric faithfully; they cannot show our rubric matches CFA
Institute's real grading, so results learners report in feedback emails are the first real check.
