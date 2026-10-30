"""Add the missing lead-in blank to the table items whose stem says "complete the statement".

The stimulus held only an intro and a table, so there was no statement to complete. This appends
"The data show that _______" after the table and lowercases each option so it finishes the sentence.
Fixed items move to version 2 (published questions are immutable; an edit is a new version).
"""
from __future__ import annotations

LEAD_IN = "The data show that _______"
COMPLETE_STEM = "to complete the statement?"
KEEP_CAPITAL = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday",
                "Clinic", "Hillcrest", "Lakeview")


def _lower_first(text: str) -> str:
    return text if text.startswith(KEEP_CAPITAL) else text[0].lower() + text[1:]


def add_lead_in(item: dict) -> dict:
    """Return the item with a blank lead-in, or unchanged if it is not a completion item or already has one."""
    if not item["question_id"].startswith("EX-RW-IAI3") or not item["stem"].endswith(COMPLETE_STEM):
        return item
    if "_______" in item["stimulus"]:
        return item
    item["stimulus"] = f'{item["stimulus"]}\n\n{LEAD_IN}'
    item["options"] = [f"{o[:3]}{_lower_first(o[3:])}" for o in item["options"]]
    item["version"] += 1
    return item
