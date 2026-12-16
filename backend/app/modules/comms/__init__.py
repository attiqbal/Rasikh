"""comms (Rasikh 2031, B5): notifications with quiet hours and digests (the contracts.notify
implementation), school notices, logged parent-teacher messages, and the weekly
teacher-approved family message. Tables `comms_*`, migration r0018.

Importing the package binds B5's notifier to contracts.notify.
"""

from app.modules.comms.notifier import bind

bind()
