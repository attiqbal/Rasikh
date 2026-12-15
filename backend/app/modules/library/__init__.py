"""library module (Rasikh 2031, B2): the school's resource library.

Teachers keep worksheets, slides, links and short texts in folders (school-wide, one class, or
their own), each tagged to Qatar standards (design rule 1) and searchable in Arabic and English.
Every change makes a new version, so a lesson that pinned a version keeps showing what it was
published with.

- models.py: folders, resources, versions, standard links (migration r0015)
- search.py: search-v1, deterministic Arabic and English normalisation for full-text search
- ports.py: what the library needs from B0's contracts (file store, standard tags), with fakes
- service.py / api.py: the service and the HTTP API
- privacy.py: staff authorship export and erase for the B0 privacy hook

Pupil data: none. Pupils read only resources a teacher made visible to their class.
"""
