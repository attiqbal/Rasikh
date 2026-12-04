"""GRE content fixes from the 2026-12-03 audit (S6): new versions and retirements.

Usage (repo root): python3 scripts/bank/gre_gmat/build.py && python3 scripts/review/gre_fix_2026_12_04.py
                   && python3 scripts/bank/gre_gmat/build.py

Reads the built items in content/gre/items, applies the hand edits below, and writes
  content/gre/review/rewrites-2026-12-04.json   full items at version + 1 (draft until re-reviewed, invariant 4)
  content/gre/review/retired-2026-12-04.json    items retired (duplicates); approved ones also get version + 1
  content/gre/review/audit_bands_held-2026-12-04.json   approved items the audit rated easier, left for a person
Every edited item needs a fresh blind solve before it is approved again; no approval is written here.
"""
from __future__ import annotations

import copy
import json
import re
import sys
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REVIEW = ROOT / "content/gre/review"
PINS_FILE = ROOT / "scripts/bank/gre_gmat/item_versions.json"
TODAY = "2026-12-04"

# Flagged items the independent solver rated a band below the label (audit_bands.py convention: one lower).
RETAG = {
    "GRE-QR-01-S007", "GRE-QR-01-S014", "GRE-QR-02-S082", "GRE-QR-03-S006", "GRE-QR-03-S014", "GRE-QR-03-S015",
    "GRE-QR-05-G038", "GRE-QR-10-H004", "GRE-QR-10-S017", "GRE-VR-01-B013", "GRE-VR-02-B019", "GRE-VR-02-B021",
    "GRE-VR-02-B029", "GRE-VR-02-V002", "GRE-VR-02-V004", "GRE-VR-02-V006", "GRE-VR-03-B030", "GRE-VR-03-V006",
    "GRE-VR-04-W013", "GRE-VR-04-W017", "GRE-VR-04-W024", "GRE-VR-05-W004", "GRE-VR-05-W013", "GRE-VR-05-W029",
    "GRE-VR-05-W033", "GRE-VR-06-W003", "GRE-VR-06-W014",
}

LETTERS = "ABCDEFGH"


def value(opt: str) -> Fraction | None:
    text = re.sub(r"^[A-H]\)\s*", "", opt).replace("$", "").replace(",", "").strip()
    try:
        return Fraction(text)
    except (ValueError, ZeroDivisionError):
        return None


def opts(item: dict, edits: dict[str, str], resort: bool = False) -> None:
    """Replace option texts by letter; with resort, put numeric options back in ascending order and fix the key."""
    old = item["options"]
    texts = [re.sub(r"^[A-H]\)\s*", "", o) for o in old]
    key_text = texts[LETTERS.index(item["correct_answer"])]
    for letter, new in edits.items():
        texts[LETTERS.index(letter)] = new
    if resort:
        texts.sort(key=lambda t: value(t))
    assert len(set(texts)) == len(texts), texts
    if key_text in texts:
        item["correct_answer"] = LETTERS[texts.index(key_text)]
    elif not resort:
        pass  # key option itself was edited (kept in place)
    item["options"] = [f"{LETTERS[i]}) {t}" for i, t in enumerate(texts)]


def blanks(item: dict, edits: dict[tuple[int, int], str]) -> None:
    """Replace blank options by (blank index, option index); the correct word must not change."""
    for (b, o), new in edits.items():
        blank = item["blanks"][b]
        was = blank["options"][o]
        blank["options"][o] = new
        if blank["correct"] == was:
            blank["correct"] = new


def check_tc(item: dict) -> None:
    letters = []
    for b in item["blanks"]:
        assert b["correct"] in b["options"], item["question_id"]
        letters.append(LETTERS[b["options"].index(b["correct"])])
        b["correct_letter"] = letters[-1]
    assert "|".join(letters) == item["correct_answer"], (item["question_id"], letters, item["correct_answer"])


# ----------------------------------------------------------------------------------------------- edits
def p_b019(i):
    i["stem"] = ("The chief executive had (i)______ the merger in every public statement since it was announced, so her "
                 "sudden (ii)______ of it, revealed in a two-line email, dismayed the colleagues who had counted on her "
                 "to (iii)______ the deal to the end.")
    i["explanation"] = ("Colleagues who 'counted on her' to see the deal through had every reason to expect a defender, so she had "
                        "championed the merger; their dismay shows she then dropped it (abandonment), when they had counted on "
                        "her to defend it. Opposed, approval or undermine would not leave supporters dismayed.")


def p_v004(i):
    i["stem"] = ("Scientists had long regarded the phenomenon as (i)______, a curiosity of no wider importance, until a series of "
                 "experiments showed it to be (ii)______ to understanding how cells divide. Its rehabilitation was (iii)______: "
                 "every current textbook treats it as a central topic.")
    blanks(i, {(2, 0): "partial", (2, 2): "temporary"})
    i["blanks"][2]["options"] = ["temporary", "complete", "partial"]
    i["explanation"] = ("From a curiosity of no importance to essential: marginal, integral. The colon after the third blank "
                        "gives its meaning: every textbook now treats the topic as central, so the rehabilitation was complete, "
                        "not temporary or partial.")


def p_v006(i):
    i["stem"] = ("The region's economy, which once (i)______ a single crop for nearly all of its income, has become far more "
                 "(ii)______, with tourism and light manufacturing now as important as farming.")
    i["blanks"][0]["options"] = ["indifferent to", "dependent on", "disdainful of"]
    i["blanks"][0]["correct"] = "dependent on"
    i["explanation"] = ("'For nearly all of its income' fixes the first blank: the economy was dependent on one crop, which sets up "
                        "the contrast with 'far more diversified'.")


def p_x004(i):
    i["stem"] = ("The scientist's early hypothesis, (i)______ by her peers when she first presented it, was later (ii)______ by "
                 "data from three independent laboratories, much to the embarrassment of her former critics.")
    i["explanation"] = ("'Her former critics' were embarrassed, so her peers had ridiculed the hypothesis and the later data "
                        "vindicated it. Embraced or refuted would not embarrass critics.")


def p_x031(i):
    i["stem"] = ("Initially (i)______ about the merger, the board grew (ii)______ as projections of savings were revised downward "
                 "three times, and by the final vote the merger was (iii)______ only by the chair's casting vote, so the deal "
                 "went ahead.")
    i["explanation"] = ("'Initially' then 'grew' marks a shift from hopeful, sanguine, to doubtful, sceptical, as forecasts fell; "
                        "'the deal went ahead' shows the casting vote carried the merger, so it was approved.")


def p_b001_009(i):
    i["stimulus"] = ("When the city introduced a fee for plastic bags, shoppers' bag use fell sharply in the first year. In the "
                     "second year the decline slowed, and bag use began to creep upward in neighbourhoods where the fee was "
                     "rarely mentioned on shop signs. In neighbourhoods where shops kept large signs beside the tills, bag use "
                     "kept falling.")
    opts(i, {"A": "Bag use rose in every neighbourhood in the second year.",
             "B": "Neighbourhoods with signs had fewer shoppers overall.",
             "C": "Bag fees lose their effect once shoppers have paid them for a year.",
             "D": "Shops that mention the fee on signs lose customers."})
    i["explanation"] = ("Bag use rose where the fee was rarely mentioned and kept falling where signs stayed up, which suggests "
                        "visibility matters. The passage does not say the fee fails everywhere, that bag use rose in every area, "
                        "or that signs cost shops customers.")


# Correct-option paraphrases and better distractors: (id) -> {letter: text}
OPT_EDITS: dict[str, dict[str, str]] = {
    "GRE-B001-010": {"A": "In the same quarter, the library launched a popular children's reading programme."},
    "GRE-B001-007": {"E": "It argues that rooftop hives do more harm to cities than good."},
    "GRE-B001-008": {"D": "draw on the same limited supply of flowers as wild pollinators"},
    "GRE-VR-04-A001": {"A": "is easy to maintain"},
    "GRE-VR-04-A003": {"E": "a company that tracked when bad weather had delayed its vessels"},
    "GRE-VR-04-A005": {"D": "mournful in mood and unhurried in pace, many on the theme of loss",
                       "E": "unfinished, since she never completed most of them"},
    "GRE-VR-04-A007": {"D": "showed weaker growth than grass where the crabs were present"},
    "GRE-VR-04-A009": {"B": "the time on the town clock had drifted away from the sun's"},
    "GRE-VR-04-A010": {"E": "testing what the clay of each piece is made of"},
    "GRE-VR-04-A015": {"A": "the working people who made up most of the town"},
    "GRE-VR-04-A017": {"D": "is shut out of fishing in the bay for a period"},
    "GRE-VR-04-A020": {"B": "pay a lot to keep their rooms at a comfortable temperature"},
    "GRE-VR-04-V003": {"D": "spend money on facilities that bring gardeners together"},
    "GRE-VR-04-W004": {"D": "clearing out sick larvae early enough to stop disease spreading"},
    "GRE-VR-04-W014": {"A": "corals eject the algae they host"},
    "GRE-VR-05-A002": {"E": "how much of the cooling is due to the moss itself remains undetermined"},
    "GRE-VR-04-V001": {"A": "trace the improvement of lenses over the seventeenth century",
                       "E": "argue that early telescopes were too crude to be of any scientific use"},
    "GRE-VR-04-V002": {"D": "describing the social activities that take place in urban gardens",
                       "E": "recommending that programmes fund shared tools and seating before any other expense"},
    "GRE-VR-04-V004": {"A": "the reasons factory owners preferred close supervision of their workers"},
    "GRE-VR-04-W003": {"A": "Cheap almanacs and ballads reached readers mainly through traveling peddlers rather than bookshops.",
                       "E": "The printing press spread literacy at once in every region where presses became common."},
    "GRE-VR-04-W007": {"C": "argue that medieval mapmakers lacked the skill to draw accurate maps",
                       "D": "describe how sacred and classical history was illustrated in medieval manuscripts"},
    "GRE-VR-04-W013": {"B": "how readers can learn to appreciate a poem in a language they do not know",
                       "E": "a comparison of poetry translators with translators of instruction manuals"},
    "GRE-VR-04-W017": {"B": "a case study of one city that restricted new construction",
                       "E": "why new buildings are usually more expensive than older ones"},
    "GRE-VR-04-W023": {"D": "reviews evidence that dreams of flying reveal hidden fears"},
    "GRE-VR-04-W024": {"B": "tracing how cities have paid for public statues over time",
                       "E": "defending explanatory plaques as the only acceptable solution"},
    "GRE-VR-04-W025": {"C": "why planets close to their stars are easier to detect"},
    "GRE-VR-05-W013": {"B": "shopkeepers and residents have no real influence on how safe a street feels",
                       "E": "every older neighbourhood should be left exactly as it was"},
    "GRE-VR-05-W029": {"D": "were designed mainly to impress foreign visitors"},
    "GRE-VR-05-W033": {"A": "persuade the city to remove the statue",
                       "E": "balance the statue's honour with a list of its subject's faults"},
    "GRE-VR-06-W003": {"A": "It assumes that readers who support a park would also pay higher taxes for it.",
                       "C": "It reports a percentage rather than the number of readers surveyed."},
    "GRE-VR-06-W014": {"C": "electric cars may be quieter than petrol cars"},
    "GRE-VR-06-W022": {"E": "treats passing the exam as evidence of Lena's skill in the subject"},
    "GRE-VR-01-W019": {"A": "ambitious", "E": "scholarly"},
}

STEM_EDITS: dict[str, str] = {
    "GRE-VR-01-A006": "The witness's account of the accident was ______, changing key details each time she was questioned.",
    "GRE-VR-03-V006": "Her ______ remarks at the dinner offended several guests who had come expecting a warm toast.",
    "GRE-VR-05-W004": "The author suggests that selecting for more accurate detection would be a promising remedy if",
    "GRE-VR-03-B030": ("Investors who had ______ the startup's prospects were vindicated when it was bought for ten times "
                       "its earlier valuation."),
    "GRE-VR-02-V002": ("Although the architect's buildings appear (i)______ at first glance, closer study reveals (ii)______ "
                       "attention to detail that rewards the patient viewer."),
}

NUMERIC_EDITS: dict[str, dict[str, str]] = {  # option edits followed by a numeric re-sort
    "GRE-QR-01-S007": {"A": "43"},
    "GRE-QR-01-S014": {"A": "133", "B": "140"},
    "GRE-QR-02-S082": {"D": "760", "E": "380"},
    "GRE-QR-03-S006": {"A": "80", "E": "86"},
    "GRE-QR-03-S014": {"B": "19", "E": "22"},
    "GRE-QR-03-S015": {"C": "34"},
    "GRE-QR-02-G015": {"D": "145", "E": "95"},
    "GRE-QR-07-G017": {"C": "0", "D": "1", "E": "3"},
}


def p_h004(i):
    i["stimulus"] = i["stimulus"].replace("Education | 35% | 34%", "Education | 35% | 32%") \
        .replace("Housing | 18% | 17%", "Safety | 18% | 18%").replace("Other | 12% | 11%", "Other | 12% | 12%")
    # the table is plain text with "|" separators and no spaces around them in this item
    i["stimulus"] = i["stimulus"].replace("Education | 35% | 34%", "Education | 35% | 32%")
    i["explanation"] = i["explanation"]


CUSTOM = {
    "GRE-VR-02-B019": p_b019, "GRE-VR-02-V004": p_v004, "GRE-VR-02-V006": p_v006, "GRE-VR-02-X004": p_x004,
    "GRE-VR-02-X031": p_x031, "GRE-B001-009": p_b001_009,
}

BLANK_EDITS = {
    "GRE-VR-02-B021": {(2, 2): "dissuaded"},
    "GRE-VR-02-B029": {(2, 0): "rest", (1, 2): "exposed"},
}

EXPLANATIONS = {
    "GRE-VR-01-A006": "Changing key details each time makes an account inconsistent. Reliable is the opposite.",
    "GRE-VR-03-V006": "Offending guests who expected a warm toast points to a lack of tact: tactless, undiplomatic.",
    "GRE-VR-05-W004": ("The last sentence makes accurate detection the remedy 'if the second explanation is right', namely "
                       "mistaken removal of healthy larvae."),
    "GRE-VR-06-A006": ("At half price, ticket income rises only if more than twice as many people come, all else equal."),
    "GRE-VR-02-B021": ("Drought depletes a reservoir; rain eased the fears, allayed; 'though' still has officials urging care."),
    "GRE-VR-02-B029": ("A gentle path is easy; 'but' turns to steep ground, where walkers without boots turn back."),
}

RETIRE = {
    "GRE-QR-09-N004": "retired as an exact duplicate of GRE-QR-09-G001",
    "GRE-QR-09-N009": "retired as a near-duplicate of GRE-QR-09-W003",
    "GRE-B001-023": "retired as a near-duplicate of GRE-QR-06-AQ1012 (7 choose 3)",
    "GRE-QR-01-H005": "retired as a near-duplicate of GRE-QR-01-AQ1004 (360n is a cube)",
    "GRE-QR-01-S079": "retired as an exact duplicate of GRE-QR-01-S076",
    "GRE-QR-01-S109": "retired as a near-duplicate of GRE-QR-01-S105 and S116",
    "GRE-VR-01-W025": "retired as a near-duplicate of GRE-VR-01-B024",
    "GRE-VR-03-V013": "retired as a near-duplicate of GRE-VR-03-W021",
    "GRE-QR-07-G005": "retired: the divisor (8/8) is a generator artifact (equals 1)",
}


def load_items() -> dict[str, dict]:
    out: dict[str, dict] = {}
    for f in sorted((ROOT / "content/gre/items").glob("*.json")):
        for it in json.loads(f.read_text())["items"]:
            out[it["question_id"]] = it
    return out


def fresh(item: dict) -> dict:
    new = copy.deepcopy(item)
    new["version"] = item["version"] + 1
    new["status"] = "draft"
    new.pop("reviewer", None)
    new.pop("second_reviewer", None)
    if new.get("tier") == "exam_grade":
        new["tier"] = "exam_grade_candidate"
    new["updated_at"] = TODAY
    vr = new.setdefault("validation_results", {})
    vr.pop("approval", None)
    vr["key_verified_by"] = f"rewritten {TODAY} after audit S6; needs an independent blind solve"
    return new


def main() -> None:
    items = load_items()
    out_path = REVIEW / "rewrites-2026-12-04.json"
    done = json.loads(out_path.read_text())["items"] if out_path.exists() else {}
    touched = (set(OPT_EDITS) | set(STEM_EDITS) | set(NUMERIC_EDITS) | set(CUSTOM) | set(BLANK_EDITS) |
               {"GRE-QR-10-H004", "GRE-VR-06-A006"})
    rewrites: dict[str, dict] = dict(done)
    for q in sorted(touched):
        if q in done:
            continue
        new = fresh(items[q])
        if q in OPT_EDITS:
            opts(new, OPT_EDITS[q])
        if q in NUMERIC_EDITS:
            opts(new, NUMERIC_EDITS[q], resort=True)
        if q in STEM_EDITS:
            new["stem"] = STEM_EDITS[q]
        if q in CUSTOM:
            CUSTOM[q](new)
        if q in BLANK_EDITS:
            blanks(new, BLANK_EDITS[q])
        if q in EXPLANATIONS:
            new["explanation"] = EXPLANATIONS[q]
        if q == "GRE-VR-06-A006":
            new["stimulus"] = new["stimulus"].replace("increase its profits on that day", "increase its ticket income on that day")
        if q == "GRE-QR-10-H004":
            s = new["stimulus"]
            s = s.replace("Education | 35% | 34%", "Education | 35% | 32%").replace("Housing | 18% | 17%", "Safety | 18% | 18%")
            s = s.replace("Other | 12% | 11%", "Other | 12% | 12%")
            assert s != new["stimulus"]
            new["stimulus"] = s
        if new["answer_type"] == "text_completion":
            check_tc(new)
        if q in RETAG and new["difficulty_initial"] > 1:
            vr = new["validation_results"]
            vr["difficulty_before_audit"] = items[q]["difficulty_initial"]
            vr["difficulty_review"] = "audit-s6-2026-12-03-independent-rating-minus-one"
            new["difficulty_initial"] -= 1
        rewrites[q] = new
    out_path.write_text(json.dumps({
        "note": ("Rewritten 2026-12-04 after audit S6 (GRE content): ambiguous completions given a decisive clue, correct options "
                 "paraphrased so they no longer copy the passage, off-topic distractors replaced, distractors that broke the stem "
                 "fixed, one inconsistent table repaired. One new version each, draft until re-reviewed."),
        "items": rewrites}, indent=1, ensure_ascii=False) + "\n")
    # retirements: approved items get a new version (retired) because the retirement note changes their content
    pins = json.loads(PINS_FILE.read_text())
    for q in RETIRE:
        if items[q]["status"] == "approved" and q not in pins:
            pins[q] = items[q]["version"] + 1
    PINS_FILE.write_text(json.dumps(dict(sorted(pins.items())), indent=1) + "\n")
    (REVIEW / "retired-2026-12-04.json").write_text(json.dumps({
        "note": "Retired 2026-12-04: duplicates and one generator artifact from audit S6.", "items": RETIRE},
        indent=1, ensure_ascii=False) + "\n")
    print(f"{len(rewrites)} rewrites, {len(RETIRE)} retirements")  # noqa: T201


if __name__ == "__main__":
    sys.exit(main())
