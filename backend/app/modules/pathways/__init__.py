"""pathways module (Rasikh learning outcomes): each pupil's learning pathway.

The eight outcomes this module joins up (docs/architecture/PATHWAYS.md):
personalised learning pathways, progress by individual mastery, interactive and adaptive
materials, continuous assessment, individualised exercises, real-time progress reports,
qualifications supported by skills, and integrated hybrid learning.

- method.py: mastery-progress-v1, pathway-v1 and activity-v1 (pure, deterministic, versioned)
- models.py: teachers' changes to one pupil's route (migration r0025); the pathway itself is
  worked out live from the evidence record on every read and never stored
- ports.py: classes and rosters (WS3), standards and prerequisites (WS2), the evidence record
  (B7), lessons released to the pupil (B2)
- service.py / api.py: pupil, parent and teacher views, route changes, one-click practice on
  each pupil's own next steps, the skills record
- settings.py: pathways.* (on/off, secure bar, results needed, next steps shown, parents)

Rules (each has a test): practice never makes a step secure; nothing ranks pupils; "later"
never locks a step; no AI decides anything here.
"""
