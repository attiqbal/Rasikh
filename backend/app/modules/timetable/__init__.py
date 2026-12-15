"""timetable module (Rasikh 2031 B1): the classroom's week.

- models.py: subjects, teacher allocations, periods, lesson slots, staff import records (r0014)
- service.py: who may do what, clash rules, the class overview and the staff CSV import
- api.py: the HTTP API under /api/v1/timetable

Settings live in `app/modules/policy/catalogue_b1.py` (school days, week cycle, whether families
see teacher names). No pupil data is stored here and nothing here reaches an AI.
"""
