"""Sample data for every template, used by the preview script and the tests.

Every kind in CATALOG needs at least one sample (a test enforces it). Names and links are made up.
"""

from __future__ import annotations

from typing import Any

from app.core.mail.layout import ExamInfo

SAT = ExamInfo("sat", "Digital SAT", "SAT",
               "SAT is a trademark registered by the College Board, which is not affiliated with "
               "Examutor.")
GRE = ExamInfo("gre", "GRE General Test", "GRE",
               "GRE is a registered trademark of ETS, which is not affiliated with Examutor.")
GMAT = ExamInfo("gmat", "GMAT Focus Edition", "GMAT",
                "GMAT is a trademark of GMAC, which is not affiliated with Examutor.")
CFA = ExamInfo("cfa-l1", "CFA Level I", "CFA L1",
               "CFA and Chartered Financial Analyst are registered trademarks owned by CFA "
               "Institute. CFA Institute does not endorse, promote or warrant the accuracy or "
               "quality of Examutor.")

LINK = "https://examutor.com/verify-email?token=SAMPLE-TOKEN-NOT-REAL"

SAMPLES: list[tuple[str, str, dict[str, Any]]] = [
    ("verify_email", "", {"link": LINK}),
    ("welcome", "learner-sat", {"name": "Amina", "exam": SAT, "link": "https://examutor.com/app"}),
    ("welcome", "parent", {"name": "Priya", "exam": None, "is_parent": True,
                           "link": "https://examutor.com/app"}),
    ("reset_password", "", {"link": "https://examutor.com/reset-password?token=SAMPLE"}),
    ("password_changed", "", {"when": "12 November 2026, 19:54 UTC"}),
    ("account_exists", "", {}),
    ("account_exists", "closed", {"closed": True}),
    ("email_change", "", {"link": "https://examutor.com/verify-email?token=SAMPLE-EMAIL-CHANGE"}),
    ("email_changed", "", {"when": "12 November 2026, 19:54 UTC"}),
    ("guardian_consent_reminder", "", {"student": "Sam", "days_valid": 7,
                                       "link": "https://examutor.com/consent/SAMPLE?token=SAMPLE"}),
    ("account_handover", "learner", {"student": "Sam", "is_guardian": False}),
    ("account_handover", "guardian", {"student": "Sam", "is_guardian": True}),
    ("guardian_consent", "", {"student": "Sam", "exam": SAT, "days_valid": 7,
                              "link": "https://examutor.com/consent/SAMPLE?token=SAMPLE"}),
    ("guardian_consent_received", "", {"student": "Sam", "when": "12 November 2026, 19:54 UTC"}),
    ("child_invite", "", {"nickname": "Sam", "exam": SAT, "days_valid": 7,
                          "link": "https://examutor.com/join?token=SAMPLE"}),
    ("child_joined", "", {"student": "Sam"}),
    ("turning_18", "learner", {"student": "Sam", "is_guardian": False, "days": 30}),
    ("turning_18", "guardian", {"student": "Sam", "is_guardian": True, "days": 30}),
    ("access_granted", "voucher", {"name": "Amina", "plan": "Prep (3 months)",
                                   "ends": "12 March 2027", "source": "Voucher code",
                                   "exam": SAT}),
    ("purchase_receipt", "", {"name": "Amina", "plan": "Prep (3 months)", "amount": "USD 99.00",
                              "order_ref": "EX-100482", "paid_on": "12 November 2026",
                              "ends": "12 March 2027", "exam": GMAT}),
    ("refund_issued", "", {"name": "Amina", "plan": "Prep (3 months)", "amount": "USD 99.00",
                           "order_ref": "EX-100482"}),
    ("safety_alert", "", {"student": "Amina"}),
    ("safety_alert_notice", "", {"students": "Amina"}),
    ("order_needs_attention", "", {"order_ref": "EX-100482", "amount": "USD 99.00",
                                   "reason": "The amount Stripe took did not match the order."}),
    ("plan_ending_soon", "", {"name": "Amina", "plan": "Sprint (30 days)",
                              "ends": "20 November 2026", "days_left": 5, "exam": GRE}),
    ("study_reminder", "gre", {"name": "Amina", "exam": GRE, "minutes": 25,
                               "focus": "Text completion", "streak_days": 6}),
    ("study_reminder", "cfa", {"name": "Omar", "exam": CFA, "minutes": 40,
                               "focus": "Quantitative methods: time value of money"}),
    ("mock_report_ready", "", {"name": "Amina", "exam": SAT, "mock_name": "Mock exam 2",
                               "link": "https://examutor.com/app/exam/SAMPLE"}),
    ("exam_feedback", "", {"nickname": "Amina", "exam": GMAT,
                           "link": "https://examutor.com/app/results?exam=gmat"}),
    ("data_export_ready", "", {"link": "https://examutor.com/app"}),
    ("deletion_requested", "", {"link": "https://examutor.com/app"}),
    ("account_closed", "asked", {"delete_on": "1 December 2026"}),
    ("account_closed", "inactive", {"delete_on": "1 December 2026", "inactive": True}),
    ("inactivity_warning", "", {"close_on": "17 December 2026"}),
    ("deletion_complete", "", {}),
    ("support_reply", "", {"name": "Amina", "case_ref": "SUP-2041",
                           "reply": "Thank you for writing in.\n\nWe have added 10 extra "
                                    "minutes to your mock after the connection dropped. You can "
                                    "restart the section from the mock page."}),
]
