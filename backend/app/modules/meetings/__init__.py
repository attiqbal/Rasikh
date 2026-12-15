"""meetings module (Rasikh 2031, stream B8): live lessons through the school's own video provider.

Atif's decision D6 (15 Dec 2026): any provider connects through an API adapter (Zoom, Microsoft
Teams, Google Meet, or a plain link the teacher pastes). Rasikh never runs a video room of its own.

- provider.py: B0's `contracts.meetings` adapter interface, plus what the adapters share
- zoom.py, teams.py, google_meet.py: the API adapters; the pasted link is B0's
  `ManualLinkProvider`. Every HTTP call goes through an injectable `httpx.Client`, so tests use
  `httpx.MockTransport` and never reach a provider
- credentials.py: provider secrets are named by reference and read from the secret store, never
  stored in a table, a log or a prompt (invariant 8)
- settings.py: meetings.* (which providers a school may use, recording, attendance)
- reconcile.py: reconcile-v1, the proposed attendance list a teacher confirms
- models.py / service.py / api.py: connections (with processor terms), scheduled meetings, join
  clicks and attendance (migration r0021, shared with `continuity`)

Safe by default for children: lobby on, nobody joins before the host, no cloud recording unless
the authority allows it, providers never receive pupil names or emails, and attendance is a
proposal the teacher confirms, never a provider's word on its own.
"""
