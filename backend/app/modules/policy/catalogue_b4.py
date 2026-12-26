"""Settings owned by stream B4 (staff sign-in, MFA, roster import). Rasikh 2031.

Defaults are the safe choice (ADR 0003): staff need a second factor, and a school's own
Microsoft or Google sign-in does not replace it unless the school confirms its tenant already
enforces MFA. When a person is staff of more than one school, the strictest value applies.
"""

from app.modules.policy.registry import SettingClass, SettingDef, register
from app.modules.tenancy.scopes import Level

_AS = frozenset({Level.NATION, Level.REGION, Level.SCHOOL})

STAFF_MFA_REQUIRED = register(SettingDef(
    key="identity.staff_mfa_required", type=bool, default=True,
    setting_class=SettingClass.DISPLAY, levels=_AS, owner="B4",
    description="Staff (admins, leaders, teachers, welfare team) must use an authenticator app "
                "code as well as their password or school account. Staff without one set it up "
                "at their next sign-in."))

SSO_COUNTS_AS_MFA = register(SettingDef(
    key="identity.sso_counts_as_mfa", type=bool, default=False,
    setting_class=SettingClass.DISPLAY, levels=_AS, owner="B4",
    description="Turn on only if the school's Microsoft or Google tenant already makes every "
                "sign-in use multi-factor authentication. Then a school-account sign-in is not "
                "asked for a Rasikh code as well."))

STAFF_PASSWORD_SIGN_IN = register(SettingDef(
    key="identity.staff_password_sign_in", type=bool, default=True,
    setting_class=SettingClass.DISPLAY, levels=_AS, owner="B4",
    description="Staff may sign in with a Rasikh password. A school that has connected its "
                "Microsoft or Google tenant can turn this off so staff use only their school "
                "account (leavers then lose access when the school disables them)."))

STAFF_SESSION_HOURS = register(SettingDef(
    key="identity.staff_session_hours", type=int, default=12, minimum=1, maximum=168,
    setting_class=SettingClass.DISPLAY, levels=_AS, owner="B4",
    description="How many hours a member of staff stays signed in before Rasikh asks them to "
                "sign in again. Twelve hours is one working day, so a laptop left open or "
                "lost does not stay inside pupils' records for weeks. A school may choose "
                "up to one week."))

# ---- part 2: passkeys, young pupils' picture sign-in, national digital ID -----------------

STAFF_PASSKEYS = register(SettingDef(
    key="identity.staff_passkeys", type=bool, default=True,
    setting_class=SettingClass.DISPLAY, levels=_AS, owner="B4",
    description="Staff and parents may add a passkey (Face ID, fingerprint or device PIN) and "
                "sign in with it. A passkey checks the person on their own device and cannot "
                "be phished, so it counts as both steps of sign-in."))

YOUNG_PUPIL_SIGN_IN = register(SettingDef(
    key="identity.young_pupil_sign_in", type=str, default="pictures",
    choices=("off", "pictures", "pictures_and_qr"),
    setting_class=SettingClass.DISPLAY, levels=_AS, owner="B4",
    description="How the youngest pupils sign in on a classroom device their teacher has set "
                "up: by tapping their name and three pictures, or also by showing a printed QR "
                "card. Off: they type a username and secret like older pupils. QR cards are "
                "off by default because a lost card works for anyone holding it."))

PICTURE_SIGN_IN_MAX_GRADE = register(SettingDef(
    key="identity.picture_sign_in_max_grade", type=int, default=2, minimum=0, maximum=3,
    setting_class=SettingClass.DISPLAY, levels=_AS, owner="B4",
    description="The oldest grade that may use picture or QR sign-in (0 = KG). Older pupils "
                "use their username and secret."))

NATIONAL_ID_SIGN_IN = register(SettingDef(
    key="identity.national_id_sign_in", type=bool, default=False,
    setting_class=SettingClass.DISPLAY, levels=_AS, owner="B4",
    description="Staff may link their national digital ID (for example Qatar's National "
                "Authentication System) and sign in with it. Off until the platform has an "
                "agreement with the identity provider. Rasikh stores only a keyed hash of the "
                "national identifier, never the number itself."))

NATIONAL_ID_COUNTS_AS_MFA = register(SettingDef(
    key="identity.national_id_counts_as_mfa", type=bool, default=False,
    setting_class=SettingClass.DISPLAY, levels=_AS, owner="B4",
    description="Turn on only if the national identity provider always uses multi-factor "
                "sign-in. Then a national ID sign-in is not asked for a Rasikh code as well."))
