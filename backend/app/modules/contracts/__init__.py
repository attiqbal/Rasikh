"""contracts (Rasikh 2031, stream B0): the shared interfaces every 2031 stream codes against.

Streams never import another stream's module internals. They call these signatures, and test
against the fakes in `contracts.testing`, so they never wait for each other
(docs/architecture/BUILD_2031.md). Changing a signature here is a breaking change for every
stream: add a new optional argument or a new function instead, and say so in the B0 PR.

Modules (each is small and imports no feature module at import time, so anything may import it):
- files: `FileStore.put/get/get_signed_url/delete`; Doha-region bucket, local disk in dev (B0).
- standards_tags: `StandardTag` and `tag_object/tags_for/objects_tagged` (B0).
- evidence: `EvidenceEvent`, `EvidenceSource`, `is_reported_evidence`; practice is never reported.
- notify: `Notifier.send(...)` honouring quiet hours and digests (B5 implements).
- safeguarding: `raise_flag(...)` (B6 implements the queue; B5 and B9 call it).
- meetings: the `MeetingProvider` adapter and the manual-link provider (B8 adds Zoom/Teams/Meet).
- ai_access: `ai_allowed(...)`, the one gate in front of every pupil-facing AI feature (D4).
- privacy: `register_personal_data(...)`, so PDPPL export and erase cover every new table.

Implementations are bound to a `Slot` (see `_binding.py`): the implementing stream binds its own
at import time of its module, tests override with a fake.
"""


def unbound() -> list[str]:
    """Contracts still running on their pre-merge placeholder (dropped notifications, AI
    refused, evidence not handed on) or with nothing bound (safeguarding). A production start
    should refuse to run while this is not empty."""
    from app.modules.contracts import ai_access, evidence, notify, safeguarding

    out = []
    if notify.NOTIFIER.get() is notify._NotYetBound:
        out.append("notify")
    if isinstance(ai_access.ACCESS.get(), ai_access._NotYetBound):
        out.append("ai_access")
    if isinstance(evidence.SINK.get(), evidence._Discard):
        out.append("evidence")
    if not safeguarding.QUEUE.is_bound():
        out.append("safeguarding")
    return out
