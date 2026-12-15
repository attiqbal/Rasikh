"""Safeguarding concern queue (Rasikh 2031, stream B6; design rule 10).

Any member of staff can record a worry about a pupil in under a minute. The school's welfare team
(the `welfare_team` role, Finland's protected student welfare group; in UK terms the designated
safeguarding lead and deputies) triages it, keeps a case chronology, escalates inside the school or
to an outside agency, and closes it with an outcome. Flags raised by other parts of Rasikh (the AI
tutor, logged messages, pupils' writing) enter the same queue and always go to a person: Rasikh
never acts on a pupil because of a flag.

Need to know: the person who raised a concern sees only that it was received and whether it is
still open. Other staff see a case only when the welfare team grants them access to that one case,
for a limited time. Every view is logged, and the case log is append-only. Authorities, parents
and pupils never see cases, and nothing here reaches an AI or a national figure (import-linter).
"""

from app.modules.safeguarding.wiring import bind as _bind

_bind()
