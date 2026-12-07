"""National and regional view (WS10). Read docs/architecture/NATIONAL.md first.

The ministry sees how the compulsory-subject policy is landing: where results rise or stay flat,
which standards are weak everywhere, and which gaps between groups are large. It never sees a
pupil, a pupil id, a name or a teacher's results.

- inputs.py: what leaves a school. Only WS5 snapshot cells with `tier_scope = 'national'` (results
  of locked, supervised national check-ins), at school and grade level. Never per-pupil rows,
  support plans or wellbeing data.
- aggregate.py: national-v1. Pools school aggregates with schools as clusters, hides any cell
  under the minimum number of pupils or schools, then hides a second cell wherever the hidden
  one could be worked out by subtraction.
- gaps.py: ranks gaps, not schools. Each gap carries its size, range, pupils covered, pointers
  to likely causes and the levers the ministry already holds.
- synthetic.py: generated data for the demo (fictional schools). A release is either all
  generated or all real; the two never mix, and generated releases say so everywhere.
"""
