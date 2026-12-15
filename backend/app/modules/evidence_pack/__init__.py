"""Supervised in-class and oral evidence, the learner-profile evidence store, and the school
evidence pack (Rasikh 2031, B7). See docs/architecture/EVIDENCE_PACK.md.

Importing the package binds B0's evidence sink to B7's store. Tables are classified and registered
for PDPPL export and erase in `models.py`.
"""

from app.modules.evidence_pack import sink as _sink  # noqa: F401
