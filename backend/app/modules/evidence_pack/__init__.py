"""Supervised in-class and oral evidence, the learner-profile evidence store, and the school
evidence pack (Rasikh 2031, B7). See docs/architecture/EVIDENCE_PACK.md.

Importing the package binds B0's evidence sink to B7's store and registers B7's tables for
PDPPL export and erase.
"""

from app.modules.evidence_pack import privacy_hooks as _privacy  # noqa: F401
from app.modules.evidence_pack import sink as _sink  # noqa: F401
