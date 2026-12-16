"""readiness module (Rasikh WS6): Grade 12 certificate readiness and STEM track awareness.

Readiness is guidance from supervised checks, never a prediction of a pupil's certificate
percentage. It says, per subject, which Grade 11 and 12 standards of the pupil's track the
pupil's supervised checks show as secure, which are still being worked on, and which no check has
covered yet, and it names the next few standards to work on. Practice never counts.

- pathways.py: the pathway catalogue in content/readiness/pathways.json (sourced entry bars,
  STEM pathways, bridge routes); unconfirmed rows never reach pupils or parents
- method.py: readiness-v1, deterministic and versioned (invariants 1 and 3)
- settings.py: readiness.* (who sees what, from which grade, how much evidence is enough)
- ports.py / models.py / service.py: interfaces, storage (migration r0012) and the service

What it never does (each has a test): predict or estimate a certificate score; compare a pupil's
numbers with a university bar; rank pupils; tell a pupil a track or pathway is closed to them.
The track choice belongs to the pupil and family (Poland's delayed-tracking lesson).
"""
