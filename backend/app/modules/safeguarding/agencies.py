"""Outside bodies a school refers child protection cases to, and the numbers people can call.

Named by the ministry's Student Protection and Care Policy (MoEHE circular 15 of 2025): Sidra's
child protection programme or the police at once when a child is in danger (Art. 3-3(4)), the Aman
Centre (3-1-8), Hamad Medical Corporation and primary care (3-1-7), and the ministry for
allegations against staff (3-12). Rasikh never calls or writes to any of them.
"""

from dataclasses import dataclass

CHECKED_ON = "2026-12-23"
SIDRA = ("https://www.sidra.org/clinic/children-young-peoples-services/"
         "sidra-child-advocacy-program-s-cap/")

NAMES = {
    "scap": "Sidra Medicine child protection programme (S-CAP)",
    "police": "Police",
    "aman": "Aman Centre",
    "hmc": "Hamad Medical Corporation",
    "phcc": "Primary Health Care Corporation",
    "ministry": "Ministry of Education and Higher Education",
}
# Reporting a child in danger means one of these (Art. 3-3(4)).
AT_ONCE = frozenset({"scap", "police"})


@dataclass(frozen=True)
class Contact:
    key: str
    phone: str
    source: str
    staff_only: bool = False  # a line for schools and hospitals, not for the public


QATAR = (
    Contact("police", "999", SIDRA),
    Contact("scap_schools", "4003 7227", SIDRA, staff_only=True),  # 08:00 to midnight
    Contact("scap_helpline", "4003 4000", SIDRA),
    Contact("aman", "919", "https://childhelplineinternational.org/qatar-hotline-919/"),
)


def contacts(choice: str, *, staff: bool) -> list[dict[str, str]]:
    if choice != "qatar":
        return []
    return [{"key": c.key, "phone": c.phone} for c in QATAR if staff or not c.staff_only]
