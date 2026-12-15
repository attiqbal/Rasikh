"""retrieval_sets: class-level, no pupil column, so no PDPPL export or erase is needed."""

from app.modules.contracts.privacy import Classification, classify

classify("retrieval_sets", Classification.C1,
         "kept for the school year plus one as the class's teaching record; no pupil data")
