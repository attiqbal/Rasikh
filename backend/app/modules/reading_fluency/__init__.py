"""Early reading fluency checks, KG to grade 3 (Phase 5, P5 in the goals plan).

A teacher listens to one pupil read a short vowelled probe for one minute and taps the words or
letters the pupil misreads. Rasikh times the minute on the server, counts what was read
correctly, compares it with a benchmark profile and tells the teacher what to practise next.

Rasikh complements Miqyas Al Dhad (Alef Education and MetaMetrics, launched 17 Nov 2026), which
places pupils in grades 1-12 on a reading proficiency and text complexity scale. Rasikh does not
build a competing scale: it covers the earlier skills that come before proficiency (letter
sounds, decoding vowelled words and made-up words, reading connected text aloud) and keeps a
place on each passage for an external text level a licensed school can record.

Audio is never needed. Recording is a separate setting an authority must permit, a school must
switch on and a parent must consent to; it is off by default, deleted on a short timer, and this
module cannot reach any AI (import-linter contract).
"""
