"""Machine-readable learning aids on Reading and Writing items: evidence spans and distractor trap types.

evidence_span: where in the stimulus the key rests (character offsets, end exclusive). A student can tap the text
and be told whether they found the support; the app reveals it only after the answer (it is not in SHOWN_FIELDS).
Each span is written as an exact quote below and turned into offsets here, so a later wording change to a stimulus
fails the build instead of silently moving a highlight.

distractor_traps: for each wrong letter, the kind of mistake it was written to catch (codes from rw_build.TRAPS).
The code was chosen when the item was written and survives as the stock rationale text, so it is recovered from that
text. Transition items state the connective in the rationale and are all the "rel" trap.
"""
from __future__ import annotations

import re

from rw_build import TRAPS

CODE_BY_TEXT = {text: code for code, text in TRAPS.items()}
TRANSITION_RATIONALE = re.compile(r"^'[^']+' signals ")

EVIDENCE: dict[str, list[str]] = {
    # ---- inference: the clauses that force the conclusion
    "EX-RW-IAI4-0001": ["his notes are scattered across several notebooks"],
    "EX-RW-IAI4-0002": ["on hot days there is often a line by 8:30"],
    "EX-RW-IAI4-0003": ["sea turtles cannot pull their heads and flippers into their shells", "they cannot hide from predators"],
    "EX-RW-IAI4-0004": ["LED lamps cost more to buy but use far less electricity and last longer"],
    "EX-RW-IAI4-0005": ["With cheaper books, the number of people able to own one increased"],
    "EX-RW-IAI4-0006": ["the plants given the solution also received more light because they were kept near a window"],
    "EX-RW-IAI4-0007": ["performs mostly nineteenth-century works", "the recording sounded far more expressive"],
    "EX-RW-IAI4-0008": ["a city that capped rent increases while offering developers tax credits for new construction saw its rental supply grow"],
    "EX-RW-IAI4-0009": ["a few species instead have tiny, nearly useless eyes"],
    "EX-RW-IAI4-0010": ["Writers of the Romantic period often celebrated untamed nature", "wrote almost exclusively about gardens: orderly, planted, and tended"],
    "EX-RW-IAI4-0011": ["patients with the lowest inflammation levels improved as much as those with the highest"],
    "EX-RW-IAI4-0012": ["matched, in clay composition, the pottery produced at a village 200 miles inland, though no pottery of that type was made locally"],
    "EX-RW-IAI4-0013": ["phone battery drains quickly whenever he streams video", "watch a long movie on a train tonight"],
    "EX-RW-IAI4-0014": ["The lake near the village freezes solid by December", "This year, however, December was unusually warm"],
    "EX-RW-IAI4-0015": ["Sandy soil drains faster and warms more quickly"],
    "EX-RW-IAI4-0016": ["a film's score should support the story without drawing attention to itself", "barely notice the music, yet feel its tension in every scene"],
    "EX-RW-IAI4-0017": ["grow in soils that lack nitrogen", "These plants trap and digest insects"],
    "EX-RW-IAI4-0018": ["granaries were nearly empty a full year before the first reports of hunger"],
    "EX-RW-IAI4-0019": ["elders were consulted on disputes even by those who rarely agreed with them"],
    "EX-RW-IAI4-0020": ["employees given mandatory breaks at fixed times performed no better than those who took no breaks"],
    "EX-RW-IAI4-0021": ["the children almost never mix words in ways that violate the grammar of either language"],
    "EX-RW-IAI4-0022": ["most houseplants need bright light", "moved it to a dark corner of his room"],
    "EX-RW-IAI4-0023": ["twenty easels, but thirty students signed up for the class"],
    "EX-RW-IAI4-0024": ["Honeybees can see ultraviolet light", "patterns that reflect ultraviolet light and are invisible to us but appear as bright guides to bees"],
    "EX-RW-IAI4-0025": ["Ocean water becomes denser as it gets colder and saltier", "leaving salt behind in the unfrozen water"],
    "EX-RW-IAI4-0026": ["The town's library hours were extended in September", "the town ran no new advertising about the library"],
    "EX-RW-IAI4-0027": ["he remembers events better when he wrote about them within a day than when he waited a week"],
    "EX-RW-IAI4-0028": ["fish living near the shore carry far more of a certain pollutant", "the pollutant enters the lake mainly from streams along the shore"],
    "EX-RW-IAI4-0029": ["the builders followed a single plan across all those decades"],
    "EX-RW-IAI4-0030": ["even among businesses that never sold anything to the factory or its workers"],
    "EX-RW-IAI4-0031": ["her aim never changed"],
    "EX-RW-IAI4-0032": ["Restaurant revenue rose in the pilot area, but nearby shops that depended on drive-up customers reported a decline"],
    "EX-RW-IAI4-0033": ["Seedlings with network access survived at a much higher rate than isolated seedlings"],
    "EX-RW-IAI4-0034": ["a building should reveal how it was made: exposed beams and visible joints, rather than concealed structure"],
    "EX-RW-IAI4-0035": ["past a certain length, a chain would be heavy enough to strain its own supports", "Steel cable, which is much stronger for its weight, removed that limit"],
    "EX-RW-IAI4-0036": ["elaborate songs take more energy to produce, and that males in poor condition sang simpler songs"],
    "EX-RW-IAI4-0037": ["did not rise in schools that offered it only to families who applied"],
    "EX-RW-IAI4-0038": ["letters from provincial governors show many of them being quietly ignored, delayed, or reinterpreted"],
    "EX-RW-IAI4-0039": ["speakers under thirty use a single pronunciation", "where the single pronunciation is standard"],
    "EX-RW-IAI4-0040": ["traffic in the zone fell by 15 percent", "retailers inside the zone reported little change in sales"],
    # ---- command of evidence: the part of the passage that carries the claim
    "EX-RW-IAI2-0020": ["She set the box on the pile to be discarded, then drew it back onto her lap, then set it down again, her hand resting on the lid"],
    "EX-RW-IAI2-0021": ["Not once, however, did he remove his gloves, and when old Hargreave extended a rough hand in greeting, Mr. Pell regarded it for a moment with a bright, courteous smile"],
    "EX-RW-IAI2-0022": ["urban gardens increase the diversity of insect species in a city, and not only the number of insects"],
    "EX-RW-IAI2-0023": ["the town's 1892 fire, rather than the later arrival of the railroad, was the turning point"],
    "EX-RW-IAI2-0025": ["people tend to remember the emotional tone of an event longer than its details"],
    # ---- detail questions: the sentence that states the fact
    "EX-RW-IAI1-0014": ["Every summer, she gives baskets of vegetables to her neighbors"],
    "EX-RW-IAI1-0015": ["flows south for ninety miles before it empties into the Bay of Marlow"],
    "EX-RW-IAI1-0016": ["although the difference was small, and the researchers noted that the sample included only 60 patients"],
    "EX-RW-IAI1-0017": ["Extracting a single gram of dye required thousands of sea snails, which made purple cloth so expensive that, in time, only royalty could afford it"],
    "EX-RW-IAI1-0034": ["packed them in sawdust, which slowed melting"],
    "EX-RW-IAI1-0035": ["Depositors keep ownership of their seeds"],
    "EX-RW-IAI1-0036": ["farmers depended on natural sources of nitrogen, such as manure and imported bird droppings, and the supply limited how much food could be grown"],
    "EX-RW-IAI1-0037": ["each arm can act with a degree of independence", "the arm may explore and manipulate objects without direct instruction from the brain"],
    "EX-RW-IAI1-0038": ["the longer the cycle of a star, the brighter the star was intrinsically"],
    "EX-RW-IAI1-0039": ["the agency redirected buses from the weaker routes to the stronger ones"],
    # ---- main idea: the sentence that states it
    "EX-RW-IAI1-0004": ["Reyes concluded that libraries serve not only as sources of books but also as gathering places that strengthen civic ties"],
    "EX-RW-IAI1-0012": ["The emerging view is that vocabulary influences how quickly people categorize colors but does not limit what they can see"],
    "EX-RW-IAI1-0024": ["Her work suggested that the tragedy is not inevitable but depends on whether communities can build effective institutions"],
    "EX-RW-IAI1-0028": ["A leading hypothesis is that they sense Earth's magnetic field using specialized proteins in their eyes"],
    "EX-RW-IAI1-0030": ["the evidence suggests that prolonged drought was a major factor that earlier accounts underestimated"],
    "EX-RW-IAI1-0032": ["is therefore better understood as a changing web of exchanges than as a road"],
}


def spans(stimulus: str, quotes: list[str]) -> list[dict[str, int]]:
    """Offsets of each quote, which must occur exactly once. Returned in text order."""
    out = []
    for quote in quotes:
        if stimulus.count(quote) != 1:
            raise ValueError(f"evidence quote must occur exactly once in the stimulus: {quote!r}")
        start = stimulus.index(quote)
        out.append({"start": start, "end": start + len(quote)})
    return sorted(out, key=lambda s: s["start"])


def trap_code(rationale: str) -> str | None:
    if rationale in CODE_BY_TEXT:
        return CODE_BY_TEXT[rationale]
    return "rel" if TRANSITION_RATIONALE.match(rationale) else None


def annotate(item: dict) -> dict:
    """Add evidence_span and distractor_traps where they are known. Neither changes the question, options or key."""
    quotes = EVIDENCE.get(item["question_id"])
    if quotes:
        item["evidence_span"] = spans(item["stimulus"], quotes)
    rationales = item.get("distractor_rationales") or {}
    codes = {letter: trap_code(text) for letter, text in rationales.items()}
    if codes and all(codes.values()):
        item["distractor_traps"] = dict(sorted(codes.items()))  # type: ignore[arg-type]
    return item
