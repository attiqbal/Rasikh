"""Settings owned by B5 (families and messages: notifications, notices, logged parent-teacher
messages, the weekly parent message, the KG-6 portfolio). Each asked "is it needed?" first
(ADR 0003). Defaults are the safe choice.

Never settings (kept by code, each with a test):
- an unapproved weekly message is never sent to a family (design rule 6: AI or template drafts,
  the teacher decides);
- parent-teacher messages are logged and cannot be edited or deleted by either side;
- messages that may disclose harm always go to the welfare queue (safeguarding is not optional);
- photos, audio and video of a child need a parent's recorded consent (`legal_privacy`);
- there is no direct staff-to-pupil private messaging.
"""

from app.modules.policy.registry import SettingClass, SettingDef, register
from app.modules.tenancy.scopes import Level

A = frozenset({Level.NATION, Level.REGION})
AS = A | {Level.SCHOOL}
ASC = AS | {Level.CLASS}
WEEKDAYS = ("sunday", "monday", "tuesday", "wednesday", "thursday")

# ---- notifications and quiet hours -----------------------------------------------------------

ADULT_QUIET_START = register(SettingDef(
    key="comms.adult_quiet_hours_start", type=int, default=19, minimum=17, maximum=23,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B5",
    description="Hour (school-local) after which messages and notifications to parents and "
                "staff are held until the morning. Pupils keep wellbeing.quiet_hours_*."))

ADULT_QUIET_END = register(SettingDef(
    key="comms.adult_quiet_hours_end", type=int, default=7, minimum=5, maximum=9,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B5",
    description="Hour (school-local) before which messages and notifications to parents and "
                "staff are held."))

QUIET_WEEKEND = register(SettingDef(
    key="comms.quiet_weekend", type=bool, default=True,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B5",
    description="Hold messages and routine notifications over the weekend (Friday and "
                "Saturday) until Sunday morning. Urgent closure and safety notices still go."))

DIGEST = register(SettingDef(
    key="comms.routine_digest", type=str, default="daily", choices=("off", "daily", "weekly"),
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B5",
    description="Routine notifications (new notice, portfolio item, reply received) reach "
                "parents bundled in one daily or weekly digest instead of one by one. Off sends "
                "each on its own, still respecting quiet hours."))

# ---- logged parent-teacher messages ----------------------------------------------------------

PARENT_MESSAGING = register(SettingDef(
    key="comms.parent_messaging", type=bool, default=True,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B5",
    description="Parents and their child's teachers can write to each other in logged "
                "threads inside Rasikh. Every message is kept; nobody can edit or delete one."))

LEADERS_SEE_THREADS = register(SettingDef(
    key="comms.leaders_see_threads", type=bool, default=True,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B5",
    description="School leaders can open any parent-teacher thread in their school, for "
                "oversight and safeguarding. Each time they do it is recorded."))

REPLY_DAYS = register(SettingDef(
    key="comms.reply_within_school_days", type=int, default=2, minimum=1, maximum=5,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B5",
    description="The reply time parents are told to expect, in school days. Shown to parents "
                "and teachers; teachers are not nagged before it passes."))

# ---- weekly teacher-approved parent message (design rule 9) ---------------------------------

WEEKLY_MESSAGE = register(SettingDef(
    key="comms.weekly_message", type=bool, default=True,
    setting_class=SettingClass.DISPLAY, levels=ASC, owner="B5",
    description="Each week Rasikh drafts a short message for every family about what their "
                "child learned and one next step to help with at home. Nothing goes until the "
                "teacher approves it."))

WEEKLY_SEND_DAY = register(SettingDef(
    key="comms.weekly_message_send_day", type=str, default="thursday", choices=WEEKDAYS,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B5",
    description="School day on which approved weekly messages are sent (after quiet hours)."))

# ---- KG-6 portfolio -------------------------------------------------------------------------

PORTFOLIO = register(SettingDef(
    key="portfolio.enabled", type=bool, default=True,
    setting_class=SettingClass.DISPLAY, levels=ASC, owner="B5",
    description="Teachers keep a learning portfolio for each pupil (work, photos, recordings, "
                "notes tagged to standards) that the family can see."))

PORTFOLIO_MAX_GRADE = register(SettingDef(
    key="portfolio.max_grade", type=int, default=6, minimum=0, maximum=12,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B5",
    description="Highest grade with a portfolio (0 = KG). The design covers KG to Grade 6."))

PORTFOLIO_PUPIL_ADDS = register(SettingDef(
    key="portfolio.pupils_can_add", type=bool, default=False,
    setting_class=SettingClass.DISPLAY, levels=ASC, owner="B5",
    description="Pupils may add their own work to their portfolio. The teacher reviews each "
                "item before the family sees it."))

PORTFOLIO_FAMILY_NOTES = register(SettingDef(
    key="portfolio.family_notes", type=bool, default=True,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B5",
    description="Parents can add a short note to an item (for example what their child did at "
                "home). Teachers of the class see it."))

# ---- anonymous surveys for rating criteria 4.2 and 4.4 -----------------------------------------
# Off by default. The authority must allow them before a school can turn them on. Answers are
# counts only, never rows about a person; no free text; results hidden below a minimum group.

SURVEYS_ALLOWED = register(SettingDef(
    key="feedback.surveys_allowed", type=bool, default=False,
    setting_class=SettingClass.DISPLAY, levels=A, owner="B5",
    description="The authority allows its schools to run anonymous parent and pupil surveys "
                "(evidence for rating criteria 4.2 and 4.4). Off until the authority decides."))

SURVEYS = register(SettingDef(
    key="feedback.surveys", type=bool, default=False,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B5",
    description="This school runs anonymous parent and pupil surveys. Works only where the "
                "authority allows them."))

SURVEY_MIN_GROUP = register(SettingDef(
    key="feedback.min_group", type=int, default=10, minimum=5, maximum=50,
    setting_class=SettingClass.DISPLAY, levels=A, owner="B5",
    description="Survey results stay hidden until at least this many people have answered, so "
                "no answer can be traced to a person."))

SURVEY_PUPIL_MIN_GRADE = register(SettingDef(
    key="feedback.pupil_min_grade", type=int, default=4, minimum=3, maximum=12,
    setting_class=SettingClass.DISPLAY, levels=AS, owner="B5",
    description="The youngest grade asked to answer pupil surveys. Pupils in grade 7 or below "
                "also need a parent's consent (fixed, not a setting)."))
