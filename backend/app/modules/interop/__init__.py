"""interop (Rasikh 2031, stream B10): open standards on every side.

- CASE 1.0 export of Rasikh's standards frameworks (`case.py`).
- QTI 3.0 item export from the exam engine's item bank and import into a school's staging area
  (`qti.py`); imported items are never published without review (invariant 4).
- LTI 1.3 tool launches from a school's LMS or Teams (`lti.py`); a launch never creates an
  account, it signs in a person the school has linked.
- Open Badges 3.0 credentials for standards secured by supervised or teacher evidence, never by
  practice (`badges.py`).
- A scoped, logged API for approved AI agents, with no access to personal data (`agents.py`).
"""
