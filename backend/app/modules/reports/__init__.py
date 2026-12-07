"""reports module (Rasikh WS5): period-end snapshots and the school's own views built on them.

Goal: evidence a school can use to improve, and is rated on, without turning Rasikh into a
ranking or surveillance tool (ADR 0003).

- settings.py: WS5's registered policy settings (teacher-level results off by default)
- aggregate.py: snapshot-v1 rules: which results count, integrity counts, aggregate cells
- gains.py: progress between periods with a regression-to-the-mean adjustment (gain-v1)
- domains.py: rating domains and criteria from content/reports/rating-domains.json (unofficial)
- exports.py: CSV and print-ready pages (reported snapshots only)
- models.py / service.py: storage (migration r0004) and the service the API calls

Evidence rule (red-team C1): every report reads a snapshot built only from supervised check
results that WS4 marked reportable and whose standards are official. Practice is never evidence.
Wellbeing and support data never leave the school.
"""
