"""essay_marking: practice marks for written (constructed-response) answers.

The mark is arithmetic over rubric points. Numbers are checked by code. Prose points are judged
by one or more markers (an AI behind `Marker`), each judgement must quote the learner's own words,
and code adds up the points. A mark is a labelled practice mark, never a gate (invariant 1 as
amended in docs/decisions/0001-practice-marks.md).
"""
