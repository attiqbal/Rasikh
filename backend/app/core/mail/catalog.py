"""Every email Examutor sends or will send, as one builder per kind.

`status` says whether the app calls the builder today ("live") or the template is ready for a
feature that is not built yet ("ready"). Nothing here sends mail. Wording rules:
- Plain and formal, second person, no hype. Never promise a score gain.
- No scores in the body. Mock results emails say a report is ready and link to it.
- Mock results are labelled estimates, and students are never asked for an official score.
- One-time passes: nothing renews by itself, so there is no "your subscription renewed" email.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from app.config import Settings
from app.core.email import EmailMessage
from app.core.mail.layout import Brand, Button, ExamInfo, Spec, render_html, render_text


def clean(text: str) -> str:
    """Single-line, trimmed. Names go into subjects, so they must not carry line breaks."""
    return " ".join(text.split())


@dataclass(frozen=True)
class MailContext:
    brand: Brand

    @classmethod
    def from_settings(cls, s: Settings) -> MailContext:
        base = s.public_base_url.rstrip("/")
        return cls(Brand(
            base_url=base, support_email=s.support_email, privacy_email=s.privacy_email,
            legal_entity=s.legal_entity, company_number=s.company_number,
            legal_address=s.legal_address,
            # The site's own legal pages unless a setting points somewhere else.
            terms_url=s.terms_url or f"{base}/legal/terms",
            privacy_url=s.privacy_url or f"{base}/legal/privacy",
            preferences_url=f"{base}/app",
        ))

    def url(self, path: str) -> str:
        return f"{self.brand.base_url}{path}"


def _hi(name: str) -> str:
    n = clean(name)
    return f"Hi {n}," if n else "Hello,"


def _days(n: int) -> str:
    return f"{n} day" if n == 1 else f"{n} days"


# --- Account and sign-in ---------------------------------------------------------------------


def verify_email(ctx: MailContext, *, link: str, hours_valid: int = 48) -> Spec:
    return Spec(
        kind="verify_email", subject="Confirm your Rasikh email", category="account",
        icon="mail", preheader="One tap to finish creating your account.",
        heading="Confirm your email", greeting="Hello,",
        paragraphs=("Thank you for creating a Rasikh account. Please confirm that this is your "
                    "email address to finish setting it up.",),
        button=Button("Confirm my email", link),
        after=(f"This link works once and expires in {hours_valid} hours. If you did not create "
               "an account, you can ignore this email and nothing will happen.",),
    )


def welcome(ctx: MailContext, *, name: str, exam: ExamInfo | None, link: str,
            is_parent: bool = False) -> Spec:
    exam_name = exam.name if exam else "your exam"
    if is_parent:
        # A parent or teacher here through a school, or a parent of an exam student: we cannot tell
        # yet, so the school comes first and exam preparation second.
        first = ("If your school uses Rasikh, give it this email address. Your child or your "
                 "classes appear once the school links it.")
        steps = ("Ask your school to link this email address, if it has not already.",
                 "Open Rasikh to see your child's week, or your classes.",
                 "Preparing for the SAT, GRE or GMAT instead? Add your child from the first page. "
                 "We will email you to confirm consent before they can save any progress.")
        after: tuple[str, ...] = ()
    else:
        first = (f"Take the short starting check for {exam_name}. It shows which skills to work "
                 "on first and builds your study plan.")
        steps = ("Do the starting check.", "Learn each skill with a short lesson "
                 "and video, then practise it.", "Sit a timed mock exam when you feel ready. The "
                 "clock runs on our server, as in the real test.")
        after = ("Lessons, practice questions, flashcards and the built-in tutor are free.",)
    return Spec(
        kind="welcome", subject="Welcome to Rasikh", category="account", icon="spark",
        preheader="Your account is ready. Here is where to start.",
        heading="Welcome to Rasikh", greeting=_hi(name), exam=exam,
        paragraphs=("Your email is confirmed and your account is ready.", first),
        steps=steps, button=Button("Open Rasikh", link), after=after,
    )


def reset_password(ctx: MailContext, *, link: str, minutes_valid: int = 60) -> Spec:
    return Spec(
        kind="reset_password", subject="Reset your Rasikh password", category="security",
        icon="key", preheader="Choose a new password. The link works for one hour.",
        heading="Reset your password", greeting="Hello,",
        paragraphs=("We received a request to reset the password for your Rasikh account. "
                    "Use the button below to choose a new one.",),
        button=Button("Choose a new password", link),
        note=("Did not ask for this?", f"Ignore this email. The link works once and expires in "
              f"{minutes_valid} minutes, and your password stays the same until you use it."),
    )


def password_changed(ctx: MailContext, *, when: str) -> Spec:
    return Spec(
        kind="password_changed", subject="Your Rasikh password was changed",
        category="security", icon="shield", preheader="If this was not you, act now.",
        heading="Your password was changed", greeting="Hello,",
        paragraphs=("The password for your Rasikh account was changed. You have been signed "
                    "out on other devices.",),
        facts=(("When", when),),
        button=Button("Reset my password", ctx.url("/reset-password")),
        note=("Was this not you?", "Reset your password straight away using the button above, "
              f"then write to {ctx.brand.support_email} so we can check the account."),
    )


def account_exists(ctx: MailContext, *, closed: bool = False) -> Spec:
    if closed:
        return Spec(
            kind="account_exists", subject="Your Rasikh account is closed",
            category="security", icon="lock", preheader="Someone tried to sign up with your email.",
            heading="This account is closed", greeting="Hello,",
            paragraphs=("Someone tried to create a Rasikh account with this email address. "
                        "An account with this email was closed. For 14 days after closing its "
                        "data is still there, and we can reopen it.",),
            note=("Want it back?", f"Write to {ctx.brand.support_email} from this email "
                  "address within 14 days of closing and we reopen the account with everything "
                  "in it. After that the data is deleted and you can sign up again."),
            after=("If it was not you, you can ignore this message.",),
        )
    return Spec(
        kind="account_exists", subject="You already have a Rasikh account",
        category="security", icon="lock", preheader="Someone tried to sign up with your email.",
        heading="You already have an account", greeting="Hello,",
        paragraphs=("Someone tried to create a Rasikh account with this email address, but "
                    "an account already exists. If it was you, sign in, or reset your password "
                    "if you have forgotten it.",),
        button=Button("Sign in", ctx.url("/sign-in")),
        after=("If it was not you, you can ignore this message. Nothing has changed on your "
               "account.",),
    )


def email_change(ctx: MailContext, *, link: str, hours_valid: int = 24) -> Spec:
    return Spec(
        kind="email_change", subject="Confirm your new Rasikh email",
        category="security", icon="mail", preheader="One tap to make this your sign-in email.",
        heading="Confirm your new email", greeting="Hello,",
        paragraphs=("You asked to use this address to sign in to Rasikh. Use the button "
                    "below to confirm it. Until you do, your old email keeps working.",),
        facts=(("Link valid for", f"{hours_valid} hours"),),
        button=Button("Confirm this email", link),
        note=("Did not ask for this?", "Ignore this email and nothing changes."),
    )


def email_changed(ctx: MailContext, *, when: str) -> Spec:
    return Spec(
        kind="email_changed", subject="The email on your Rasikh account was changed",
        category="security", icon="shield", preheader="If this was not you, act now.",
        heading="Your sign-in email was changed", greeting="Hello,",
        paragraphs=("The sign-in email of your Rasikh account was changed. This address no "
                    "longer signs in. You have been signed out on every device.",),
        facts=(("When", when),),
        note=("Was this not you?", f"Write to {ctx.brand.support_email} straight away so we "
              "can check the account."),
    )


# --- Family and consent ----------------------------------------------------------------------


def guardian_consent(ctx: MailContext, *, student: str, link: str, days_valid: int = 7,
                     exam: ExamInfo | None = None) -> Spec:
    s = clean(student)
    return Spec(
        kind="guardian_consent", subject="Confirm consent for your student",
        category="account", icon="family", exam=exam,
        preheader=f"{s} cannot save progress until you confirm.",
        heading="Confirm consent for your student", greeting="Hello,",
        paragraphs=(f"You added {s} to Rasikh. Because they are under 18, we need a parent "
                    "or guardian to review what we collect and confirm consent before they can "
                    "save any progress.",
                    "Rasikh keeps a nickname, a login, and the answers and results from "
                    "practice. We do not sell personal information, show ads, or ask for an "
                    "official score, school, phone number or location."),
        facts=(("Student", s), ("Link valid for", _days(days_valid))),
        button=Button("Review and confirm", link),
        after=("You can see, export or delete the data, and withdraw consent, at any time from "
               "your family page. Withdrawing consent deletes the student's profile. The AI "
               "tutor and other optional choices stay off unless you turn them on.",),
        note=("Did not expect this?", "Do not click the link. Write to "
              f"{ctx.brand.privacy_email} and we will delete the pending account."),
    )


def guardian_consent_received(ctx: MailContext, *, student: str, when: str) -> Spec:
    s = clean(student)
    return Spec(
        kind="guardian_consent_received", subject=f"Consent recorded for {s}",
        category="account", icon="check", preheader=f"{s} can now save progress.",
        heading="Consent recorded", greeting="Hello,",
        paragraphs=(f"Thank you. We have recorded your consent for {s}, and they can now save "
                    "progress, take practice questions and sit mock exams.",),
        facts=(("Student", s), ("Recorded", when)),
        button=Button("Open the family page", ctx.url("/app")),
        after=("You can change optional choices or withdraw consent at any time from the family "
               "page. Withdrawing consent deletes the student's profile.",),
    )


def guardian_consent_reminder(ctx: MailContext, *, student: str, link: str,
                              days_valid: int = 7) -> Spec:
    s = clean(student)
    return Spec(
        kind="guardian_consent_reminder", subject=f"{s} is still waiting for your consent",
        category="account", icon="family",
        preheader="Without it the profile is removed in a few days.",
        heading="Please confirm consent", greeting="Hello,",
        paragraphs=(f"You added {s} to Rasikh, but we have not had your consent yet. Under 18s "
                    "cannot save progress until a parent or guardian confirms. If nothing "
                    f"happens, we delete {s}'s pending profile automatically.",),
        facts=(("Student", s), ("New link valid for", _days(days_valid))),
        button=Button("Review and confirm", link),
        note=("Did not expect this?", "Do not click the link. Write to "
              f"{ctx.brand.privacy_email} and we will delete the pending profile."),
    )


def child_invite(ctx: MailContext, *, nickname: str, link: str, days_valid: int = 7,
                 exam: ExamInfo | None = None) -> Spec:
    n = clean(nickname)
    return Spec(
        kind="child_invite", subject="Your Rasikh sign-in is ready", category="account",
        icon="spark", exam=exam, preheader="Choose how you sign in.",
        heading="Your sign-in is ready", greeting=_hi(n),
        paragraphs=(f"A parent or guardian set up Rasikh for you as {n}. Open the link below "
                    "to choose how you sign in: with a password, or with Continue with Google.",
                    "Your parent or guardian can see your progress and manage your account. "
                    "Practice results are Rasikh estimates, never official scores."),
        facts=(("Link valid for", _days(days_valid)),),
        button=Button("Set up my sign-in", link),
        after=("If you were not expecting this, you can ignore it.",),
    )


def child_joined(ctx: MailContext, *, student: str) -> Spec:
    s = clean(student)
    return Spec(
        kind="child_joined", subject=f"{s} has set up their sign-in", category="account",
        icon="check", preheader="Their account is ready.",
        heading=f"{s} is signed up", greeting="Hello,",
        paragraphs=(f"{s} has chosen how to sign in to Rasikh. You can follow their progress, "
                    "study plan and mock results from your family page.",),
        button=Button("Open the family page", ctx.url("/app")),
    )


def account_handover(ctx: MailContext, *, student: str, is_guardian: bool) -> Spec:
    s = clean(student)
    if is_guardian:
        paras = (f"{s} is now 18, so their Rasikh account is theirs. You no longer manage "
                 "their settings, and you can no longer see their progress.",)
        head, sub, hi = f"{s} now has their own account", f"{s}'s account is now theirs", _hi("")
    else:
        paras = ("You are now 18, so your Rasikh account is yours. Your parent or guardian "
                 "no longer manages it or sees your progress, unless you chose to keep them "
                 "linked. You can review your settings and privacy choices at any time.",)
        head, sub, hi = "Your account is now yours", "Your Rasikh account is now yours", _hi(s)
    return Spec(
        kind="account_handover", subject=sub, category="account", icon="family",
        preheader="Guardian control has ended.", heading=head, greeting=hi, paragraphs=paras,
        button=Button("Open Rasikh", ctx.url("/app")),
    )


def turning_18(ctx: MailContext, *, student: str, is_guardian: bool, days: int = 30) -> Spec:
    s = clean(student)
    who = f"{s} turns" if is_guardian else "You turn"
    return Spec(
        kind="turning_18", subject="Your Rasikh account is changing hands soon"
        if not is_guardian else f"{s} is turning 18",
        category="account", icon="family",
        preheader="At 18 the learner takes over their own account.",
        heading="A change at age 18", greeting=_hi("" if is_guardian else s),
        paragraphs=(f"{who} 18 {f'in about {_days(days)}' if days > 0 else 'this month'}. "
                    "At 18 the learner takes over their own "
                    "account and reviews its settings. Guardian control then ends unless the "
                    "learner asks to keep the guardian linked.",),
        button=Button("Review settings", ctx.url("/app")),
    )


# --- Billing and access ----------------------------------------------------------------------


def access_granted(ctx: MailContext, *, name: str, plan: str, ends: str, source: str,
                   exam: ExamInfo | None = None) -> Spec:
    return Spec(
        kind="access_granted", subject=f"{plan} is now active", category="billing",
        icon="ticket", exam=exam, preheader=f"Your {plan} access runs until {ends}.",
        heading=f"{plan} is active", greeting=_hi(name),
        paragraphs=(f"Your {plan} access is now active.",),
        facts=(("Plan", plan), ("Active until", ends), ("How you got it", source)),
        button=Button("Start studying", ctx.url("/app/plan")),
        after=("This is a one-time pass. It does not renew by itself and nothing more will be "
               "charged.",),
    )


def purchase_receipt(ctx: MailContext, *, name: str, plan: str, amount: str, order_ref: str,
                     paid_on: str, ends: str, exam: ExamInfo | None = None) -> Spec:
    return Spec(
        kind="purchase_receipt", subject=f"Your Rasikh receipt ({order_ref})",
        category="billing", icon="receipt", exam=exam,
        preheader=f"Thank you. {plan} is active until {ends}.",
        heading="Thank you for your purchase", greeting=_hi(name),
        paragraphs=(f"We have received your payment and {plan} is now active. This email is "
                    "your receipt; the payment provider also sends its own invoice.",),
        facts=(("Item", plan), ("Amount", amount), ("Paid on", paid_on),
               ("Order reference", order_ref), ("Active until", ends)),
        button=Button("Start studying", ctx.url("/app/plan")),
        after=("A plan is a one-time pass. It does not renew by itself. If something is wrong "
               f"with this order, write to {ctx.brand.support_email} and quote the reference.",),
    )


def refund_issued(ctx: MailContext, *, name: str, plan: str, amount: str, order_ref: str) -> Spec:
    return Spec(
        kind="refund_issued", subject=f"Your refund for {order_ref}", category="billing",
        icon="receipt", preheader=f"{amount} is on its way back to you.",
        heading="Your refund is on its way", greeting=_hi(name),
        paragraphs=(f"We have refunded your order for {plan}. The money returns to your original "
                    "payment method; your bank decides how long that takes, usually a few "
                    "working days.",),
        facts=(("Item", plan), ("Refunded", amount), ("Order reference", order_ref)),
        after=(f"Paid access for this order has ended. Questions? Write to "
               f"{ctx.brand.support_email}.",),
    )


def plan_ending_soon(ctx: MailContext, *, name: str, plan: str, ends: str, days_left: int,
                     exam: ExamInfo | None = None) -> Spec:
    return Spec(
        kind="plan_ending_soon", subject=f"{plan} ends in {_days(days_left)}",
        category="billing", icon="clock", exam=exam,
        preheader=f"Your access runs until {ends}.",
        heading=f"{plan} ends soon", greeting=_hi(name),
        paragraphs=(f"Your {plan} access ends on {ends}, in {_days(days_left)}. Nothing renews "
                    "by itself. Your progress, notes and history stay in your account, and the "
                    "free lessons, practice and flashcards remain available.",),
        button=Button("See options", ctx.url("/app/packages")),
    )


def order_needs_attention(ctx: MailContext, *, order_ref: str, reason: str, amount: str) -> Spec:
    """To the owner: a customer paid and no package was granted, so someone must act."""
    return Spec(
        kind="order_needs_attention", subject=f"Order {order_ref} needs your attention",
        category="billing", icon="receipt", preheader="A payment arrived with no package given.",
        heading="A paid order needs fixing", greeting="Hello,",
        paragraphs=("A customer paid, but Rasikh could not give them the package by itself.",),
        facts=(("Order reference", order_ref), ("Amount", amount), ("Why", reason)),
        button=Button("Open Admin orders", ctx.url("/app/admin")),
        after=("In Admin, open Orders. You can give the package by hand or refund the payment.",),
    )


def safety_alert(ctx: MailContext, *, student: str) -> Spec:
    """To a parent or guardian: the tutor showed their child a supportive safety message. No
    message text is sent, only that it happened."""
    return Spec(
        kind="safety_alert", subject=f"Please check in with {clean(student)}",
        category="security", icon="shield", preheader="A gentle heads-up from the Rasikh tutor.",
        heading="Please check in with your child", greeting="Hello,",
        paragraphs=(f"While using the study tutor, {clean(student)} wrote something that suggested "
                    "they may be having a hard time. The tutor replied kindly and pointed them to "
                    "a trusted adult and to free help lines.",
                    "We do not share what was written. This is only so you can check in with them "
                    "gently. It may be nothing, and the worry may not be about you or home."),
        facts=(("If someone is in danger", "Call your local emergency number"),
               ("UK helpline (free, any time)", "Samaritans, 116 123"),
               ("Other countries", "findahelpline.com")),
        after=(f"Questions? Write to {ctx.brand.support_email}.",),
    )


def safety_alert_notice(ctx: MailContext, *, students: str) -> Spec:
    """One-time notice to guardians who consented before the safety alert existed."""
    return Spec(
        kind="safety_alert_notice",
        subject="A change to how the Rasikh tutor looks after children",
        category="account", icon="shield",
        preheader="We will now tell you if the tutor shows a safety message.",
        heading="We will tell you if the tutor shows a safety message", greeting="Hello,",
        paragraphs=(f"You added {clean(students)} to Rasikh. If the study tutor ever shows them "
                    "its safety message, for example after they write about hurting themselves, we "
                    "will now email you so you can check in with them. The email will not include "
                    "what they wrote, and we send at most one a day.",
                    "We have also changed how long tutor questions are kept: after 90 days "
                    "they are "
                    "made anonymous (the link to your child is removed and names and numbers are "
                    "masked) and kept for up to 24 months to improve the tutor and the website."),
        button=Button("Read the updated Privacy Policy", ctx.url("/legal/privacy")),
        after=(f"If you have questions, or want the tutor switched off for your child, write to "
               f"{ctx.brand.support_email}.",),
    )


# --- Studying --------------------------------------------------------------------------------


def study_reminder(ctx: MailContext, *, name: str, exam: ExamInfo, minutes: int,
                   focus: str, streak_days: int = 0) -> Spec:
    facts = [("Exam", exam.name), ("Today", f"{minutes} minutes"), ("Focus", focus)]
    if streak_days > 1:
        facts.append(("Streak", f"{streak_days} days"))
    return Spec(
        kind="study_reminder", subject=f"Your {exam.short} study plan for today",
        category="learning", icon="clock", exam=exam,
        preheader=f"{minutes} minutes on {focus}.", heading="Today's study plan",
        greeting=_hi(name),
        paragraphs=("A short, regular session beats a long, rare one. Here is today's plan.",),
        facts=tuple(facts), button=Button("Start today's session", ctx.url("/app/plan")),
    )


def mock_report_ready(ctx: MailContext, *, name: str, exam: ExamInfo, mock_name: str,
                      link: str) -> Spec:
    return Spec(
        kind="mock_report_ready", subject=f"Your {exam.short} mock report is ready",
        category="learning", icon="chart", exam=exam, estimate_notice=True,
        preheader="See where you gained and what to practise next.",
        heading="Your mock report is ready", greeting=_hi(name),
        paragraphs=(f"You finished {mock_name}. The report shows how many questions you got "
                    "right in each section and skill, the questions to review and what to "
                    "practise next. Rasikh does not give a score estimate yet, so the report "
                    "shows exact counts only.",),
        button=Button("Open my report", link),
    )


def exam_feedback(ctx: MailContext, *, nickname: str, exam: ExamInfo, link: str) -> Spec:
    n = clean(nickname)
    return Spec(
        kind="exam_feedback", subject=f"How did your {exam.name} exam go?",
        category="learning", icon="chat", exam=exam,
        preheader="One optional tap, and you can choose “prefer not to say”.",
        heading="How did your exam go?", greeting=_hi(n),
        paragraphs=(f"You told us you were sitting the {exam.name} exam. When you are ready, tell "
                    "us how it went. It takes one tap, it is optional, and you can choose "
                    "\"prefer not to say\".",),
        button=Button("Tell us how it went", link),
        after=("Your answer helps us check whether Rasikh practice matches real results. It "
               "is never shown to anyone else and does not change your practice scores.",),
    )


# --- Data and support ------------------------------------------------------------------------


def data_export_ready(ctx: MailContext, *, link: str, hours_valid: int = 24) -> Spec:
    return Spec(
        kind="data_export_ready", subject="Your Rasikh data export is ready",
        category="security", icon="download", preheader="Download it while the link is valid.",
        heading="Your data export is ready", greeting="Hello,",
        paragraphs=("You asked for a copy of the data Rasikh holds. It is ready to download "
                    "after you sign in.",),
        facts=(("Link valid for", f"{hours_valid} hours"),),
        button=Button("Download my data", link),
        note=("Keep it safe", "The file contains personal information. Do not forward this "
              "email, and delete the file when you no longer need it."),
    )


def deletion_requested(ctx: MailContext, *, link: str, subject_of: str = "your account",
                       days_to_delete: int = 30) -> Spec:
    return Spec(
        kind="deletion_requested", subject="Confirm deleting your Rasikh data",
        category="security", icon="shield", preheader="Nothing is deleted until you confirm.",
        heading="Confirm deletion", greeting="Hello,",
        paragraphs=(f"We received a request to delete {subject_of} and its data. Nothing is "
                    "deleted until you confirm with the button below.",),
        button=Button("Confirm deletion", link),
        note=("Did not ask for this?", "Ignore this email and nothing will be deleted. "
              "Consider resetting your password."),
        after=(f"After you confirm we delete the data within {_days(days_to_delete)}, as set out "
               "in our retention policy, and email you once it is done.",),
    )


def account_closed(ctx: MailContext, *, delete_on: str, inactive: bool = False) -> Spec:
    why = ("This account has not been used for 24 months, so we have closed it, as our "
           "retention policy says." if inactive else
           "As you asked, your Rasikh account is closed. Nobody can sign in to it now.")
    return Spec(
        kind="account_closed", subject="Your Rasikh account is closed",
        category="security", icon="shield",
        preheader=f"Its personal data is deleted on {delete_on}.",
        heading="Your account is closed", greeting="Hello,",
        paragraphs=(why,
                    f"We delete the account and its students' data on {delete_on}. Records the "
                    "law requires us to keep, such as tax and billing records, remain only for "
                    "that purpose."),
        facts=(("Data deleted on", delete_on),),
        note=("Changed your mind?", f"Write to {ctx.brand.support_email} from this email "
              f"address before {delete_on} and we reopen the account with everything in it."),
        after=("We email you once more when the data has been deleted.",),
    )


def inactivity_warning(ctx: MailContext, *, close_on: str) -> Spec:
    return Spec(
        kind="inactivity_warning", subject="Your Rasikh account closes soon unless you sign in",
        category="account", icon="shield",
        preheader=f"Sign in before {close_on} to keep it.",
        heading="Do you still want your account?", greeting="Hello,",
        paragraphs=("Nobody has signed in to this Rasikh account for almost two years. We "
                    "keep personal data only while an account is in use, so an account that "
                    "stays unused for 24 months is closed and its data deleted.",
                    f"To keep the account, sign in once before {close_on}. Nothing else is "
                    "needed."),
        facts=(("Closes on", close_on),),
        button=Button("Sign in", ctx.url("/sign-in")),
        after=("If you no longer need the account you can ignore this email.",),
    )


def deletion_complete(ctx: MailContext) -> Spec:
    return Spec(
        kind="deletion_complete", subject="Your Rasikh data has been deleted",
        category="security", icon="check", preheader="This is the last email we will send.",
        heading="Your data has been deleted", greeting="Hello,",
        paragraphs=("As requested, we have deleted the account and its personal data. Records "
                    "the law requires us to keep, such as tax and billing records, remain only "
                    "for that purpose. Backups are overwritten on their normal schedule.",
                    "This is the last email we will send about this account."),
        after=(f"Questions? Write to {ctx.brand.privacy_email}.",),
    )


def support_reply(ctx: MailContext, *, name: str, case_ref: str, reply: str) -> Spec:
    return Spec(
        kind="support_reply", subject=f"Re: your Rasikh question ({case_ref})",
        category="account", icon="chat", preheader="A reply from Rasikh support.",
        heading="A reply from support", greeting=_hi(name),
        paragraphs=tuple(p for p in reply.split("\n\n") if p.strip()),
        facts=(("Case", case_ref),),
        after=(f"Reply to this email or write to {ctx.brand.support_email} and quote the case "
               "reference.",),
    )


@dataclass(frozen=True)
class Template:
    build: Callable[..., Spec]
    status: str  # "live" = the app sends it today, "ready" = waiting for its feature
    when: str  # one line for docs/product/EMAILS.md


CATALOG: dict[str, Template] = {
    "verify_email": Template(verify_email, "live", "Right after sign-up"),
    "welcome": Template(welcome, "ready", "After the email is confirmed"),
    "reset_password": Template(reset_password, "live", "Forgot password"),
    "password_changed": Template(password_changed, "live", "After a password change or reset"),
    "email_change": Template(email_change, "live", "To the new address, when the email is changed"),
    "email_changed": Template(email_changed, "live", "To the old address, once the email changed"),
    "account_exists": Template(account_exists, "live", "Sign-up with an email already in use"),
    "guardian_consent": Template(guardian_consent, "live", "Parent adds a student under 18"),
    "guardian_consent_reminder": Template(guardian_consent_reminder, "live",
                                          "Parent has not confirmed consent after 5 days"),
    "guardian_consent_received": Template(guardian_consent_received, "live",
                                          "Parent confirms consent"),
    "child_invite": Template(child_invite, "live", "After consent, to the child's own email"),
    "child_joined": Template(child_joined, "live", "Child finishes sign-in, to the parent"),
    "account_handover": Template(account_handover, "live",
                                 "The month after a student turns 18, to both"),
    "turning_18": Template(turning_18, "live", "About 30 days before a student turns 18"),
    "access_granted": Template(access_granted, "live", "Voucher or admin grant activates a plan"),
    "purchase_receipt": Template(purchase_receipt, "live", "Payment confirmed (Stripe)"),
    "refund_issued": Template(refund_issued, "live", "Refund processed (Stripe)"),
    "safety_alert": Template(safety_alert, "live",
                             "To the guardian when the tutor shows a child its safety message"),
    "safety_alert_notice": Template(safety_alert_notice, "live",
                                    "One time, to guardians who consented earlier"),
    "order_needs_attention": Template(order_needs_attention, "live",
                                      "To the owner when a payment arrives with no package"),
    "plan_ending_soon": Template(plan_ending_soon, "live", "A few days before a pass ends"),
    "study_reminder": Template(study_reminder, "ready", "Daily or weekly, if the learner opts in"),
    "mock_report_ready": Template(mock_report_ready, "ready", "A mock exam is finished"),
    "exam_feedback": Template(exam_feedback, "live", "About 14 days after the exam date"),
    "data_export_ready": Template(data_export_ready, "ready", "A data export is prepared"),
    "deletion_requested": Template(deletion_requested, "ready", "Deletion asked for"),
    "account_closed": Template(account_closed, "live",
                               "The account is closed (by its owner, or unused for 24 months)"),
    "inactivity_warning": Template(inactivity_warning, "live",
                                   "An account unused for 23 months, a month before it closes"),
    "deletion_complete": Template(deletion_complete, "live",
                                  "A closed account's data has been deleted"),
    "support_reply": Template(support_reply, "ready", "Staff reply to a support case"),
}


def to_message(ctx: MailContext, to: str, spec: Spec) -> EmailMessage:
    return EmailMessage(to=to, subject=spec.subject, text=render_text(spec, ctx.brand),
                        html=render_html(spec, ctx.brand), stream=_stream(spec),
                        reply_to=ctx.brand.support_email)


def _stream(spec: Spec) -> str:
    # Postmark message streams: transactional by default; study emails go to the broadcast stream
    # so they can have their own unsubscribe handling once a provider is chosen.
    return "broadcast" if spec.category == "learning" else "outbound"


def build(ctx: MailContext, kind: str, to: str, **data: Any) -> EmailMessage:
    """Build the message for one kind. Raises KeyError for an unknown kind."""
    return to_message(ctx, to, CATALOG[kind].build(ctx, **data))
