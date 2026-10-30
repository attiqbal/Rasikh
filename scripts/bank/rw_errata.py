"""Corrections to hand-written Reading and Writing items from the independent Fable review (2026-10-30).

Each entry edits one generated item. Letters in `set`, `why` and `band` refer to the item as generated.
  opts    all four options in order, "text|trap" for a new distractor (a plain text keeps its rationale)
  key     text of the correct option when `opts` is given
  set     {letter: "text|trap"} replaces one option (a plain text for the key)
  stim    [(old, new)] replacements inside the stimulus; stimulus replaces it whole
  expl    new explanation; why: {letter: rationale}; band: reviewed difficulty override
Edited items move to a new version (see bump_versions.py). `|trap` codes are those in rw_build.TRAPS.
"""
from __future__ import annotations

import random

import bands
from rw_build import TRAPS

LETTERS = "ABCD"

ERRATA: dict[str, dict] = {
    "EX-RW-CAS1-0008": dict(opts=["lifted|opp", "loosened|opp", "tapped|irr", "sealed"], key="sealed"),
    "EX-RW-CAS1-0014": dict(opts=["excess|opp", "economy", "complexity|opp", "novelty|irr"], key="economy"),
    "EX-RW-CAS1-0019": dict(why={"B": "'Technical' suggests precise or specialized language; the text stresses rich sensory detail, not precision."}),
    "EX-RW-CAS1-0030": dict(opts=["timid|opp", "lenient|opp", "apathetic|opp", "tenacious"], key="tenacious"),
    "EX-RW-CAS1-0034": dict(opts=["sanguine|opp", "apathetic|word", "complacent|opp", "skeptical"], key="skeptical", band=4,
                            expl="'Although' signals doubt that contrasts with the lab success; 'skeptical' expresses that doubt."),
    "EX-RW-CAS1-0036": dict(opts=["derivative|word", "incoherent", "austere|word", "provocative|word"], key="incoherent"),
    "EX-RW-CAS1-0037": dict(opts=["volatile|opp", "obscure|word", "stable", "uniform|word"], key="stable"),
    "EX-RW-CAS1-0039": dict(opts=["exacting|opp", "partisan|word", "nebulous", "contentious|word"], key="nebulous",
                            expl="Offering generalities in place of specifics describes nebulous conclusions."),
    "EX-RW-CAS1-0040": dict(opts=["bolstered|opp", "predicated|word", "eroded", "chronicled|word"], key="eroded", band=4),
    "EX-RW-CAS1-0041": dict(opts=["incidental|opp", "derivative|word", "deliberate", "superfluous|opp"], key="deliberate", band=4),
    "EX-RW-CAS1-0042": dict(why={"D": "The text says nothing about the theories' history."}, band=4),
    "EX-RW-CAS1-0044": dict(stim=[("without slipping", "without falling")], opts=["dusty|irr", "narrow|det", "muddy", "bright|irr"], key="muddy",
                            expl="Hours of rain turn a path muddy, which makes it hard to walk on without falling."),
    "EX-RW-CAS1-0064": dict(set={"C": "tedious|opp", "D": "risky|irr"}),
    "EX-RW-CAS1-0067": dict(set={"D": "brief|irr"}),
    "EX-RW-CAS1-0070": dict(set={"C": "sturdy|word"}),
    "EX-RW-CAS2-0003": dict(opts=["To criticize professional bakers for relying on outdated techniques|ovr", "To compare the gluten content of several types of flour|irr",
                                  "To recount how bread-making developed over the centuries|scope", "To challenge a common assumption and present a simpler alternative"],
                            key="To challenge a common assumption and present a simpler alternative"),
    "EX-RW-CAS2-0004": dict(stim=[("In the early 1900s", "In the 1920s")], set={"B": "To trace the origins of jazz and blues music.|scope"}),
    "EX-RW-CAS2-0005": dict(set={"A": "To argue that the jar experiment was poorly designed.|unsup"}),
    "EX-RW-CAS2-0007": dict(opts=["To argue that ancient languages deserve a place in school curricula|unsup", "To criticize linguists for neglecting the concerns of daily life|rev",
                                  "To explain how the spread of farming changed ancient languages|det", "To show how a remote field yields insight into human history"],
                            key="To show how a remote field yields insight into human history"),
    "EX-RW-CAS2-0010": dict(stimulus="Vendors shouted prices and carts rattled over the stones of the crowded market. Through it all my grandmother moved as if the noise were a gentle rain, "
                                      "pausing to weigh a melon in her palm.",
                            expl="The text sets the noisy market against the grandmother's calm.",
                            why={"C": "The text mentions vendors calling out prices but does not explain how they set them."}),
    "EX-RW-CAS2-0011": dict(opts=["It defends a single explanation and dismisses the alternatives as unsupported|rev", "It summarizes one recent study and questions its evidence|part",
                                  "It surveys competing explanations and then presents a view that combines them", "It describes the collapse and then argues its timing remains unknown|unsup"],
                            key="It surveys competing explanations and then presents a view that combines them"),
    "EX-RW-CAS2-0012": dict(stim=[("Students can watch them from the library windows, honking and flapping as they prepare for the long flight south.",
                                   "From the library windows students can watch the geese honk and flap as they prepare for the long flight south.")],
                            why={"C": "The text says the geese prepare for a flight south but does not explain why geese migrate."}),
    "EX-RW-CAS2-0016": dict(set={"A": "It describes a setting before narrowing to one detail that complicates it.|scope", "D": "It explains why the man chose to read on the train.|unsup"}),
    "EX-RW-CAS2-0017": dict(set={"D": "Sentence 2 reports a second measurement that confirms the first.|unsup"}, band=3),
    "EX-RW-CAS2-0018": dict(set={"B": "It praises the research before recommending the book without reservation.|rev", "D": "It questions the research before accepting the book's interpretation.|rev"}),
    "EX-RW-CAS3-0001": dict(opts=["By agreeing that rooftop hives are a benefit that requires little care|rev", "By arguing that city gardens have more than enough pollinators|unsup",
                                  "By noting that rooftop hives can harm native bees and so are not simply beneficial", "By proposing that cities limit the number of rooftop hives|unsup"],
                            key="By noting that rooftop hives can harm native bees and so are not simply beneficial"),
    "EX-RW-CAS3-0002": dict(opts=["The author would agree that e-books are more convenient and will replace print|rev", "The author would argue that e-book sales have begun to decline|unsup",
                                  "The author would claim that most readers find devices inconvenient|unsup", "The author would cite sales data and reader preferences to doubt print will disappear"],
                            key="The author would cite sales data and reader preferences to doubt print will disappear"),
    "EX-RW-CAS3-0003": dict(opts=["The author would deny that the inventor relied on earlier research|rev", "The author would argue that the inventor deserves no credit at all|ovr",
                                  "The author would concede the point about earlier work but call the contribution significant", "The author would argue that the earlier researchers deserve the credit|ovr"],
                            key="The author would concede the point about earlier work but call the contribution significant"),
    "EX-RW-CAS3-0004": dict(opts=["It would argue that wolves had little effect on the elk population|ovr", "It would suggest that factors other than wolves may explain part of the recovery",
                                  "It would agree that wolves alone caused the willows to recover|rev", "It would claim that rainfall rather than elk controls willow growth|unsup"],
                            key="It would suggest that factors other than wolves may explain part of the recovery"),
    "EX-RW-CAS3-0005": dict(opts=["The letters confirm that the painter's eyesight was failing in her seventies|rev", "The letters prove that the biography misdates the painter's late work|unsup",
                                  "The letters show that the painter imitated younger artists against her wishes|rev", "The letters suggest the painter's style was a choice rather than a result of poor vision"],
                            key="The letters suggest the painter's style was a choice rather than a result of poor vision"),
    "EX-RW-CAS3-0006": dict(opts=["Text 2 disputes the amount of time that Text 1 says commuters save|rev", "Text 2 accepts the time savings Text 1 describes but adds a drawback",
                                  "Text 2 explains why some employees prefer to commute|unsup", "Text 2 reports the same benefits as Text 1 and nothing more|part"],
                            key="Text 2 accepts the time savings Text 1 describes but adds a drawback"),
    "EX-RW-CAS3-0007": dict(stem="Based on the texts, which statement would the author of Text 2 most likely make?",
                            opts=["Physical cues are a minor factor in memory for most readers|ovr", "Students who read digitally retain more than students who read on paper|ovr",
                                  "Familiarity with screens may explain much of the paper advantage Text 1 cites", "Screens can offer cues as useful as a page's position in a book|unsup"],
                            key="Familiarity with screens may explain much of the paper advantage Text 1 cites"),
    "EX-RW-CAS3-0008": dict(opts=["It would reject the ban because pollution would simply move elsewhere|unsup", "It would support the ban only if pedestrian injuries were shown to fall|unsup",
                                  "It would argue that downtown shops would gain customers from a ban|rev", "It would support the goal of a ban but caution that its costs must be addressed"],
                            key="It would support the goal of a ban but caution that its costs must be addressed"),
    "EX-RW-CAS3-0009": dict(set={"B": "By conceding that gaming reduces reading time but arguing the loss is small.|part", "C": "By arguing that game-related reading does not count as real reading.|unsup"}),
    "EX-RW-CAS3-0010": dict(set={"B": "It would argue that scientists opposed the rivalry.|unsup", "D": "It would claim that rivalry mattered less than funding.|unsup"}),
    "EX-RW-CAS3-0011": dict(set={"B": "By arguing that the ticket and letter are red herrings.|unsup", "C": "By agreeing the clues exist but calling them inconclusive.|rev",
                                 "D": "By pointing to clues that make the ending less open than Text 1 claims."}),
    "EX-RW-CAS3-0012": dict(set={"B": "It would argue that parks raise incomes.|unsup", "C": "It would deny that residents near parks reported lower stress.|rev", "D": "It would claim that stress is unrelated to nature.|unsup"}),
    "EX-RW-CAS3-0013": dict(stim=[("In Text 1, a critic", "A critic"), ("In Text 2, a performer", "A performer")],
                            set={"A": "Text 2 agrees that the quartets defy expectations but denies they are difficult.|part", "C": "Text 2 argues that the composer meant the quartets to be heard only once.|unsup"}),
    "EX-RW-EOI1-0004": dict(set={"D": "Specifically,|rel"}),
    "EX-RW-EOI1-0013": dict(why={"B": "'Nevertheless' signals contrast; protecting beaches does not go against the turtles' return.",
                                 "C": "'Similarly' signals a parallel; the second sentence is a consequence, not a parallel.", "D": "'In contrast' signals opposition; there is none."}),
    "EX-RW-EOI1-0014": dict(why={"A": "'By contrast' signals opposition; the rise follows from the change.", "B": "'Specifically' introduces a detail of the previous statement; the rise is a new result.",
                                 "C": "'Regardless' says the rise happened despite the change; the text presents it as a result."}),
    "EX-RW-EOI1-0015": dict(why={"A": "'Nevertheless' signals a surprising exception; the lower weight is expected.", "C": "'Instead' signals a replacement; the weight is a consequence.",
                                 "D": "'In contrast' signals opposition between the sentences; there is none."}),
    "EX-RW-EOI1-0016": dict(why={"A": "'For instance' introduces an example; the layoffs are a result, not an example.", "B": "'Alternatively' presents another option; the text presents a consequence.",
                                 "C": "'Likewise' signals a similar point; the layoffs are caused by the losses."}),
    "EX-RW-EOI1-0017": dict(why={"A": "'However' signals contrast; the stick insect supports the first sentence.", "B": "'Therefore' signals a result; the insect is an example, not a consequence.",
                                 "D": "'Meanwhile' signals a separate event at the same time; not an illustration."}),
    "EX-RW-EOI1-0018": dict(why={"B": "'In contrast' signals opposition; the microwave supports the claim.", "C": "'As a result' signals a consequence; the microwave is an example, not an effect.",
                                 "D": "'Nevertheless' signals a surprising exception; there is none."}),
    "EX-RW-EOI1-0019": dict(why={"A": "'By contrast' signals opposition; 'algebra' supports the claim.", "B": "'Consequently' signals a result; the word is an example, not an effect.",
                                 "C": "'Still' signals an exception; there is none."}),
    "EX-RW-EOI1-0066": dict(stim=[("_______ later designs used mirrors, which avoid this problem.", "_______ later designs used mirrors in place of lenses, which avoid this problem.")],
                            set={"A": "Specifically,|rel"}),
    "EX-RW-EOI1-0083": dict(stim=[("Cats spend much of the day sleeping.", "Cats seem lazy, sleeping up to sixteen hours a day.")]),
    "EX-RW-EOI1-0087": dict(set={"D": "In particular,|rel"}),
    "EX-RW-EOI1-0088": dict(set={"C": "Nonetheless,"}),
    "EX-RW-EOI1-0091": dict(set={"D": "However,"}),
    "EX-RW-IAI1-0001": dict(why={"A": "The text says the dance angle refers to the sun; it does not say bees follow the sun at all times."}),
    "EX-RW-IAI1-0003": dict(set={"B": "Global temperatures have fallen steadily since the 1991 eruption of Mount Pinatubo blocked sunlight.|unsup"}),
    "EX-RW-IAI1-0005": dict(set={"B": "Emperor penguins in the center of the huddle stay warm while birds on the edge bear the cold alone.|unsup"}),
    # Sonnet review (third pass): a noun key among adjectives, and padded distractors.
    "EX-RW-CAS1-0024": dict(opts=["unilateral|opp", "punitive|word", "even-handed", "premature|irr"], key="even-handed",
                            expl="A settlement in which both sides give ground and both can accept the terms is even-handed."),
    "EX-RW-EOI2-0016": dict(set={"C": "Because water plants provide habitat for young fish, lakes with fewer plants had fewer young fish.|goal",
                                 "D": "The ecologists studied 40 Minnesota lakes for ten years and counted the water plants and young fish in each.|goal"}),
}


def _text_trap(spec: str) -> tuple[str, str | None]:
    text, _, trap = spec.partition("|")
    return text, trap or None


def apply(item: dict, table: dict[str, dict] | None = None) -> dict:
    e = (ERRATA if table is None else table).get(item["question_id"])
    if e is None:
        return item
    old = [o[3:] for o in item["options"]]
    key = LETTERS.index(item["correct_answer"])
    rats = dict(item["distractor_rationales"])
    ends_with_period = all(o.endswith(".") for o in old)
    fix = lambda t: t if t.endswith((".", ",")) or not ends_with_period else t + "."  # noqa: E731

    if "opts" in e:
        by_text = {old[i]: rats[LETTERS[i]] for i in range(4) if i != key}
        new, rats = [], {}
        parsed = [_text_trap(s) for s in e["opts"]]
        if e.get("shuffle"):
            # Balance tables list the key first; move it to a position fixed by the item id so letters stay spread out.
            at = random.Random(item["question_id"]).randrange(4)
            ki = [fix(t) for t, _ in parsed].index(fix(e["key"]))
            parsed[ki], parsed[at] = parsed[at], parsed[ki]
        for i, (text, trap) in enumerate(parsed):
            text = fix(text)
            new.append(text)
            if text == fix(e["key"]):
                key = i
        assert len(set(new)) == 4 and fix(e["key"]) in new, item["question_id"]
        for i, (text, trap) in enumerate(parsed):
            if i == key:
                continue
            rats[LETTERS[i]] = TRAPS[trap] if trap else by_text[fix(text)]
        old = new
    for letter, spec in e.get("set", {}).items():
        i = LETTERS.index(letter)
        text, trap = _text_trap(spec)
        old[i] = fix(text)
        if i != key:
            rats[letter] = TRAPS[trap or "unsup"]
    for letter, text in e.get("why", {}).items():
        assert letter != LETTERS[key] and "opts" not in e, item["question_id"]
        rats[letter] = text
    assert len(set(old)) == 4, item["question_id"]
    for old_s, new_s in e.get("stim", []):
        assert old_s in item["stimulus"], (item["question_id"], old_s)
        item["stimulus"] = item["stimulus"].replace(old_s, new_s)
    if "stimulus" in e:
        item["stimulus"] = e["stimulus"]
    if "stem" in e:
        item["stem"] = e["stem"]
    if "expl" in e:
        item["explanation"] = e["expl"]
    item["options"] = [f"{LETTERS[i]}) {t}" for i, t in enumerate(old)]
    item["correct_answer"] = LETTERS[key]
    item["distractor_rationales"] = {k: rats[k] for k in LETTERS if k != LETTERS[key]}
    return item


def apply_band(item: dict) -> dict:
    return bands.apply_band(item, ERRATA.get(item["question_id"], {}).get("band"))
