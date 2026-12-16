"""policy module (Rasikh WS0): scoped, audited policy settings.

Atif's rule (6 Dec 2026): policy choices belong to the authority, schools and teachers, not to
Rasikh, so every policy choice is a registered setting with a safe default, never an `if` on a
school name. See docs/architecture/ADR/0003-rasikh.md.

- registry.py: how a module declares a setting (class, levels, range, lock, effect timing)
- resolve.py: the effective value for a scope chain, honouring locks and ranges from above
- store.py: the storage and audit interface WS3 implements
- stamp.py: the "locally configured" export stamp and the effective-settings record on reports
- catalogue.py: the cross-cutting settings WS0 owns (language, wellbeing)
"""
