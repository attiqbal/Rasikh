"""Import every module's tables so Base.metadata (and Alembic) sees the whole schema."""

from app.core import models as core_models
from app.modules.admin_audit import models as audit_models
from app.modules.ai_gateway import models as ai_gateway_models
from app.modules.assessment import models as assessment_models
from app.modules.assignments import models as assignments_models  # b2031 B3
from app.modules.attendance import models as attendance_models  # B1
from app.modules.billing import models as billing_models
from app.modules.comms import models as comms_models
from app.modules.comms import survey_models as comms_survey_models
from app.modules.continuity import models as continuity_models
from app.modules.evidence_pack import models as evidence_pack_models
from app.modules.exam_prep import models as exam_prep_models
from app.modules.exemptions import models as exemptions_models
from app.modules.feedback import models as feedback_models
from app.modules.files import models as files_models
from app.modules.gradebook import models as gradebook_models  # b2031 B3
from app.modules.identity import class_sign_in_models as identity_class_sign_in_models
from app.modules.identity import models as identity_models
from app.modules.identity import passkey_models as identity_passkey_models
from app.modules.identity import sso_models as identity_sso_models
from app.modules.interop import models as interop_models
from app.modules.learn import models as learn_models
from app.modules.learner_intelligence import models as learner_intelligence_models
from app.modules.learning_loop import models as learning_loop_models
from app.modules.lessons import models as lessons_models
from app.modules.library import models as library_models
from app.modules.meetings import models as meetings_models
from app.modules.national import models as national_models
from app.modules.portfolio import models as portfolio_models
from app.modules.privacy import access as privacy_access_models
from app.modules.privacy import existing as privacy_existing
from app.modules.privacy import models as privacy_models
from app.modules.question_bank import models as question_bank_models
from app.modules.readiness import models as readiness_models
from app.modules.reading_fluency import models as reading_fluency_models
from app.modules.reports import models as reports_models
from app.modules.retrieval import models as retrieval_models  # b2031 B3
from app.modules.roster_import import models as roster_import_models
from app.modules.safeguarding import models as safeguarding_models  # B6
from app.modules.schools import models as schools_models
from app.modules.scoring import models as scoring_models
from app.modules.standards import models as standards_models
from app.modules.standards import object_tags as standards_object_tags
from app.modules.study_planner import models as study_planner_models
from app.modules.thinking_skills import models as thinking_skills_models
from app.modules.timetable import models as timetable_models

__all__ = [
    "ai_gateway_models",
    "assessment_models",
    "attendance_models",  # B1
    "audit_models",
    "billing_models",
    "comms_models",
    "comms_survey_models",
    "core_models",
    "evidence_pack_models",
    "feedback_models",
    "identity_models",
    "identity_sso_models",  # b2031/B4
    "identity_passkey_models",  # b2031/B4
    "identity_class_sign_in_models",  # b2031/B4
    "exam_prep_models",
    "interop_models",
    "learn_models",
    "learner_intelligence_models",
    "learning_loop_models",
    "national_models",
    "portfolio_models",
    "question_bank_models",
    "reports_models",
    "roster_import_models",  # b2031/B4
    "reading_fluency_models",
    "safeguarding_models",  # B6
    "readiness_models",
    "schools_models",
    "scoring_models",
    "standards_models",
    "study_planner_models",
    "thinking_skills_models",
    # B0
    "files_models",
    "privacy_access_models",
    "privacy_existing",
    "privacy_models",
    "standards_object_tags",
    "timetable_models",  # B1
    # --- B2 ---
    "exemptions_models",
    "lessons_models",
    "library_models",
    # --- end B2 ---
    # --- b2031 B3 ---
    "assignments_models",
    "gradebook_models",
    "retrieval_models",
    # --- end B3 ---
    # ---- B8 (Rasikh 2031): begin ----
    "continuity_models",
    "meetings_models",
    # ---- B8 (Rasikh 2031): end ----
]

# ---- B9 (Rasikh 2031 AI layer) ----
from app.modules.copilot import models as copilot_models  # noqa: E402
from app.modules.early_warning import models as early_warning_models  # noqa: E402

__all__ += ["copilot_models", "early_warning_models"]

# ---- Wellbeing check-in ----
from app.modules.wellbeing import models as wellbeing_models  # noqa: E402

__all__ += ["wellbeing_models"]
# ---- end B9 ----

# ---- Study space (notebook) ----
from app.modules.ai_lab import models as ai_lab_models  # noqa: E402
from app.modules.study_space import models as study_space_models  # noqa: E402

__all__ += ["study_space_models", "ai_lab_models"]
# ---- end study space ----

# ---- Learning outcomes: learner pathways ----
from app.modules.pathways import models as pathways_models  # noqa: E402

__all__ += ["pathways_models"]
# ---- end pathways ----
