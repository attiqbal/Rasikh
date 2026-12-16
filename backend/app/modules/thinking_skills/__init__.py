"""thinking_skills module (Rasikh WS12): sharper thinking taught inside the subjects.

Built from the evidence in docs/architecture/THINKING_SKILLS.md: metacognition (plan, monitor,
review), spaced retrieval, worked examples with self-explanation and structured classroom talk.
It never trains "general" thinking with brain-training drills, and never gives a child a thinking
score, an IQ or ability label, a learning style or a rank.

- framework.py: the bilingual thinking moves, teacher routines and reflection choices
  (content/thinking/framework.json), linked to the QNCF competencies on WS2 standards
- reflection.py: reflect-v1, the pupil's two-tap plan and review around practice
- calibration.py: calibration-v1, how well a pupil's "sure / think / guess" matches their results
- spacing.py: spacing-v1, spaced recall of standards the pupil has secured (1, 3, 7, 14, 30, 60
  days); practice crammed before the due day earns no step
- settings.py: who sees what and how often (all settings, nothing hard-coded)
- models.py / service.py / api.py: storage (migration r0010), the service and the HTTP API

Everything here is a study aid: nothing is reported evidence and nothing leaves the school. This
module may not import AI (import-linter), so pupils' reflections never reach a model.
"""
