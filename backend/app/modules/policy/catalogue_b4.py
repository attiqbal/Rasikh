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
