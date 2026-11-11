"""Top-up batch 12 (2026-11-11): hard Reading and Writing drafts for the harder Module 2.

Only about 50 approved Reading and Writing items sit at difficulty 6-7, and a hard Module 2 needs about 15 per form.
These 120 drafts are written to be hard: dense academic prose (science, social science, humanities and invented
literary excerpts), tight scope, and wrong options that are tempting because they are half-right, reversed, true but
beside the point, or slightly too strong. Quantitative-evidence keys are checked against the table in code.
Invented people, places, works and studies throughout. All drafts that need an independent blind solve and human review.

Ids start at 500 for every tag, well above the generated maxima on 2026-11-11 (highest was RW-CAS2-0441).
"""
from __future__ import annotations

from rw_build import CONV, TRN, WIC, Entries

MAIN = "Which choice best states the main idea of the text?"
PURPOSE = "Which choice best states the main purpose of the text?"
STRUCTURE = "Which choice best describes the overall structure of the text?"
FUNCTION = "Which choice best describes the function of the sentence that begins '{start}' in the text as a whole?"
RESPOND = "Based on the texts, how would {who} (Text 2) most likely respond to {claim} in Text 1?"
RELATION = "Which choice best describes the relationship between the two texts?"
SHARED = "Based on the texts, which choice describes a view that both authors would most likely share?"
SUPPORT = "Which finding, if true, would most directly support {who}'s {what}?"
WEAKEN = "Which finding, if true, would most directly weaken {who}'s {what}?"
T_SUPPORT = "Which choice most effectively uses data from the table to support {who}'s {what}?"
T_WEAKEN = "Which choice most effectively uses data from the table to weaken {who}'s {what}?"
T_COMPLETE = "Which choice most effectively uses data from the table to complete the statement?"
INFER = "Which choice most logically completes the text?"
NOTES_INTRO = "While researching a topic, a student has taken the following notes:\n"
SYNTH = "{goal} Which choice most effectively uses relevant information from the notes to accomplish this goal?"
START = 500


def _w(s: str) -> tuple[str, str]:
    text, code = s.rsplit("|", 1)
    return text, code


def _lit(context: str, excerpt: str) -> str:
    return f"The following text is from a short story. {context}\n\n{excerpt}"


def table(rows: list[list[str]]) -> str:
    return "\n".join("| " + " | ".join(r) + " |" for r in rows)


def words() -> list[dict]:
    e = Entries("RW-CAS-01", "RW-CAS1", 7201, start=START)

    def W(d: int, text: str, ok: str, w1: str, w2: str, w3: str, expl: str) -> None:
        assert "_______" in text
        e.add(d, WIC, ok, [_w(w) for w in (w1, w2, w3)], expl, stimulus=text)

    W(6, "Although the archive's catalogue presents the letters as a complete record of the merchant's dealings, historian Ilse Marrow found them "
         "_______: whole years of correspondence with his Lisbon agents are missing, and several of the surviving letters break off mid-sentence.",
      "fragmentary", "exhaustive|opp", "embellished|word", "redundant|word",
      "Missing years and letters that break off describe a record in pieces: fragmentary. 'Apocryphal' would question the letters' authenticity, which the text never does.")
    W(7, "Physiologist Dara Quill's results do not so much overturn the prevailing model of muscle fatigue as _______ it: the model holds for short bursts "
         "of effort, she shows, but fails to predict fatigue during sustained, low-intensity work.",
      "delimit", "vindicate|opp", "supplant|ovr", "obscure|word",
      "Showing where a model holds and where it fails marks its limits: delimit. 'Supplant' is the replacing that 'do not so much overturn' rules out.")
    W(6, "In her memoir, the choreographer recalls that her teacher's praise was always _______; a single nod at the end of a rehearsal was the most any "
         "dancer in the company could hope for.",
      "sparing", "effusive|opp", "insincere|unsup", "arbitrary|unsup",
      "A nod as the most anyone could hope for is praise given sparingly. Nothing suggests the praise was insincere or random.")
    W(7, "The commission's final report was notably _______ about the causes of the reservoir's failure. Having found evidence of both a flawed design "
         "and poor maintenance, it declined to assign responsibility to either the engineers or the operators.",
      "noncommittal", "categorical|opp", "inflammatory|tone", "speculative|word",
      "Declining to assign responsibility despite evidence on both sides is noncommittal. The report had evidence, so 'speculative' misdescribes it.")
    W(6, "Mara had expected her grandfather's farmhouse to feel abandoned, but the rooms seemed merely _______, as if their occupant had stepped out an hour "
         "before and might return at any moment to the half-finished letter on the desk.",
      "interrupted", "derelict|opp", "ransacked|unsup", "refurbished|unsup",
      "A house whose occupant seems to have just stepped out mid-task feels interrupted, not abandoned or derelict.")
    W(7, "Economists have long treated the informal lending circles of the Vell highlands as a _______ of village life, yet recent surveys find the circles "
         "expanding fastest among urban migrants who have easy access to banks.",
      "vestige", "harbinger|opp", "luxury|word", "parody|irr",
      "'Yet... expanding fastest' contrasts with a view of the circles as a leftover from the past: a vestige. A 'harbinger' points to the future, the reverse of the contrast.")
    W(6, "The poet's revisions were rarely additive. Comparing her drafts, scholars find that she worked by _______, paring each stanza until only the "
         "images she could not do without remained.",
      "subtraction", "accretion|opp", "imitation|irr", "elaboration|opp",
      "Paring stanzas down is working by subtraction; 'accretion' is the additive method the text rules out.")
    W(5, "The two dialects differ mainly in vowel length, a distinction so _______ to outsiders that visitors often assume the villages on either side of "
         "the river speak exactly alike.",
      "imperceptible", "conspicuous|opp", "objectionable|irr", "unimportant|word",
      "Visitors assume the speech is identical because they cannot hear the difference: imperceptible. The difference is real to speakers, so 'unimportant' misreads it.")
    W(6, "Far from _______ the dispute, the mediator's proposal widened it: each side read the compromise as a concession by the other and hardened "
         "its demands accordingly.",
      "defusing", "inflaming|opp", "recording|word", "prolonging|opp",
      "'Far from' sets up the opposite of what happened (the dispute widened), so the blank must mean calming it: defusing.")
    W(7, "Historian Pell Okonjo argues that the guild's elaborate penalties were less a set of practical regulations than a _______ display: by fining "
         "members publicly for trivial infractions, the guild advertised its authority to rival town councils.",
      "performative", "clandestine|opp", "bureaucratic|word", "charitable|unsup",
      "Penalties used to advertise authority to an audience are performative. Public fines rule out 'clandestine'.")
    return e.items


def structure() -> list[dict]:
    e = Entries("RW-CAS-02", "RW-CAS2", 7202, start=START)

    def S(d: int, stim: str, stem: str, ok: str, w1: str, w2: str, w3: str, expl: str) -> None:
        if stem.startswith("Which choice best describes the function"):
            start = stem.split("'")[1]
            assert start in stim, start
        e.add(d, stem, ok, [_w(w) for w in (w1, w2, w3)], expl, stimulus=stim)

    S(6, "Ornithologists have often attributed the long migratory detours of the gray-backed warbler to the need to avoid crossing open sea. "
         "Tracking data collected by Juno Arkell complicate that view. The birds that took the longest detours were not those whose direct route "
         "crossed the most water but those whose direct route crossed the most farmland, where the insects the warblers eat have declined sharply. "
         "Arkell suggests that food, not geography alone, may shape the warbler's path.",
      PURPOSE, "To present data that point to a different explanation for a bird's route than the one usually given.",
      "To argue that the gray-backed warbler avoids open sea less than most other migrating songbirds do.|unsup",
      "To show that falling insect numbers on farmland have reduced the population of gray-backed warblers.|unsup",
      "To explain the method that Arkell used to follow gray-backed warblers along their routes.|det",
      "The text sets the usual explanation (avoiding sea) against Arkell's data pointing to food. It never compares other birds, reports population numbers or explains a method.")
    S(7, _lit("Agathe Morrow keeps the log of a lighthouse on a remote coast.",
              "For thirty years Agathe had kept the log in the same flat, careful hand: wind, visibility, ships sighted, oil burned. The entry for the "
              "night of the storm begins the same way. Wind northeast, gale force; visibility nil. Then, below the line where she would have noted the "
              "oil, the handwriting loosens and runs downhill, and there is only a single word, underlined twice, which no one in the village has ever "
              "agreed how to read."),
      STRUCTURE, "It establishes a long-standing routine and then describes the moment at which that routine gives way.",
      "It describes a violent storm in detail and then explains how the keeper responded to its dangers.|unsup",
      "It contrasts the keeper's careful habits with the carelessness shown by the other people of the village.|unsup",
      "It presents a mystery about the keeper's log and then weighs several rival explanations of it.|part",
      "Thirty years of identical entries set up a routine; the loosening hand and the single word mark its breaking. The villagers disagree, but the text offers no explanations to weigh.")
    S(7, "Economic historians often measure a medieval city's prosperity by the size of its marketplace. By that standard, the port of Calvaro was "
         "unremarkable: its market square was smaller than those of three inland rivals. Yet Calvaro's customs ledgers record a volume of goods far "
         "greater than its square could have held. Most of its trade, it seems, never passed through the market at all, moving instead directly from "
         "ships to the warehouses of merchant families.",
      FUNCTION.format(start="Yet Calvaro's customs ledgers"),
      "It introduces evidence that the usual standard understates the amount of trade at Calvaro.",
      "It explains why Calvaro's market square was smaller than the squares of its three inland rivals.|unsup",
      "It offers a second measure that confirms the conclusion reached by the marketplace standard.|opp",
      "It describes how merchant families stored the goods that were unloaded from ships at Calvaro.|det",
      "The ledgers show far more goods than the square suggests, so the marketplace measure undersells Calvaro. The warehouse detail comes in the next sentence.")
    S(6, "Critics have tended to read the paintings of Ines Halvard's final decade, with their muted grays and empty interiors, as records of her "
         "failing eyesight. Halvard's studio notes tell a different story. In them she describes mixing each gray from as many as nine pigments and "
         "testing a single tone for weeks, a process that suggests deliberate restraint rather than diminished vision.",
      PURPOSE, "To challenge a common reading of an artist's late works by citing her own account of how she made them.",
      "To argue that Halvard's eyesight remained as sharp in her final decade as it had been in her youth.|ovr",
      "To explain why Halvard preferred gray pigments to brighter colors throughout her whole career.|scope",
      "To describe the technique Halvard used to mix colors when she was a young art student.|unsup",
      "The notes are used to dispute the eyesight reading. The text does not claim her eyes were as sharp as ever, and it is about her final decade only.")
    S(7, "Most plants open their stomata, the pores through which they take in carbon dioxide, during the day. Desert succulents reverse this pattern, "
         "opening their stomata at night and storing carbon dioxide as an acid until sunlight is available to use it. This schedule costs the plants "
         "energy, since the acid must be made and then broken down again. But because night air is cooler and more humid, the plants lose far less "
         "water through their open pores.",
      FUNCTION.format(start="This schedule costs the plants energy"),
      "It notes a drawback of the succulents' strategy before the text gives the advantage that outweighs it.",
      "It explains why most plants, unlike desert succulents, open their stomata during the day, not at night.|unsup",
      "It identifies the main reason that desert succulents open their stomata at night rather than by day.|rev",
      "It describes the process by which the succulents store carbon dioxide as an acid overnight.|det",
      "The sentence names a cost, and 'But' then gives the water saving that justifies the night schedule. The reason for the schedule is the water, not the energy cost.")
    S(6, "Sociologist Wen Adebayo studied neighborhood associations in two cities. In Hollin, where associations controlled small grants from the city, "
         "membership was high but meetings were dominated by disputes over money. In Tessaly, where associations had no funds, membership was lower, "
         "yet members reported stronger ties to their neighbors. Adebayo cautions against concluding that money weakens community, noting that "
         "Tessaly's associations were older and drew on more settled populations.",
      STRUCTURE, "It describes a contrast between two cases and then warns against drawing a simple conclusion from it.",
      "It states a hypothesis about community ties and then reports a study that confirms that hypothesis.|unsup",
      "It identifies a problem in one city's associations and then proposes a remedy drawn from the other city.|unsup",
      "It compares two cities' associations and then argues that cities should stop giving them grants.|opp",
      "Hollin and Tessaly are contrasted, then Adebayo cautions that other differences (age, settled populations) could explain the result.")
    S(7, _lit("Teodor has come back to the town where he grew up.",
              "He had prepared himself for change: the mill would be gone, he supposed, and the river straightened into a canal. What he had not "
              "prepared for was how much remained. The baker's sign still hung crooked over the same door; the bench by the fountain still bore the "
              "initials he had carved there with his brother. It was the sameness, not the change, that made him feel like a stranger."),
      PURPOSE, "To show that a character's sense of distance from his hometown comes from an unexpected source.",
      "To describe the many changes that have transformed Teodor's hometown during his long years of absence.|opp",
      "To suggest that Teodor regrets having carved his initials into the bench by the fountain.|unsup",
      "To explain the reasons that led Teodor to return to his hometown after so many years.|unsup",
      "Teodor expected change to estrange him, but it is the town's sameness that does. The changes he imagined never happened.")
    S(6, "In 1911 the engineer Livia Strand proposed a dam across the Orme Gorge. Her design was rejected as too costly, and the gorge stayed undammed "
         "for another forty years. When a dam was finally built there in 1952, its engineers relied on Strand's survey of the gorge's rock layers, "
         "which was still the most accurate available. Strand's plan, then, shaped the very dam that replaced it.",
      FUNCTION.format(start="When a dam was finally built"),
      "It supplies the evidence that the rejected proposal nonetheless influenced a later project.",
      "It explains why the 1911 design was judged too costly to build across the Orme Gorge.|unsup",
      "It suggests that the dam finally built in 1952 closely copied the design Strand had proposed in 1911.|ovr",
      "It shows that the rock layers of the Orme Gorge had changed between 1911 and 1952.|unsup",
      "The 1952 engineers used Strand's survey, which grounds the final claim that her plan shaped the dam. Using her survey is not copying her design.")
    S(7, "A widely cited 1998 study reported that city foxes have larger home ranges than rural foxes, a finding usually explained by the scattered "
         "food sources of cities. In a reanalysis, Hedda Lorne found that the study's urban foxes had been tracked mostly in winter and its rural "
         "foxes mostly in summer, when foxes in every habitat range less widely. When Lorne compared foxes tracked in the same seasons, the "
         "difference between urban and rural ranges disappeared.",
      STRUCTURE, "It reports a finding and its usual explanation, then shows a flaw that undermines the finding itself.",
      "It presents a finding, proposes a new explanation for it, and then tests that new explanation.|unsup",
      "It describes how fox ranges change with the seasons and then applies that pattern to foxes living in cities.|part",
      "It contrasts two studies that reached opposite conclusions about the behavior of rural foxes.|unsup",
      "Lorne does not explain the finding differently; she shows the urban-rural difference was an artifact of tracking seasons, so it vanishes.")
    S(6, "Polling firms usually report the share of voters who support a policy. Political scientist Rafe Odum argues that this figure can mislead, "
         "because it counts a voter who mildly prefers a policy the same as one who would switch parties over it. In his surveys on water-rationing "
         "rules, a measure that 58 percent of voters supported was opposed intensely by a minority large enough to decide close elections.",
      PURPOSE, "To argue that a common measure of public opinion can hide differences that matter in elections.",
      "To report that most voters in Odum's surveys opposed the proposed water-rationing rules.|opp",
      "To explain why polling firms have stopped asking voters whether they support policies.|unsup",
      "To describe how a minority of voters switched parties over the water-rationing rules.|ovr",
      "Odum's point is that a simple support share hides intensity. The minority could decide elections, but the text does not say anyone switched parties.")
    S(7, "Translators of the poet Sabeline Koru face a familiar dilemma. Her poems rhyme insistently, often on words that sound alike in her language "
         "but have no rhyming equivalents in English. A translator who keeps the rhymes must change the words; one who keeps the words must lose "
         "the rhymes. Yuki Daventry's new translation takes a third course, keeping Koru's words but marking each lost rhyme with a pause at the "
         "end of the line.",
      FUNCTION.format(start="A translator who keeps the rhymes"),
      "It spells out the two competing choices that make up the dilemma named at the start of the text.",
      "It explains why Daventry's translation is more faithful than earlier English versions of Koru's poems.|unsup",
      "It argues that Koru's poems cannot be translated into English without serious loss.|ovr",
      "It describes the method that Daventry uses to mark the rhymes lost in her translation.|det",
      "The sentence lays out the two horns of the 'familiar dilemma'. Daventry's method comes in the next sentence.")
    S(5, "Engineers once assumed that the oldest bridges in a road network were the likeliest to fail. Inspections of 400 bridges in the Marrow "
         "District found otherwise: age predicted failure less well than the number of heavy trucks a bridge carried and the amount of road salt "
         "spread on it each winter. The district now schedules repairs using these two measures rather than construction dates.",
      STRUCTURE, "It states an assumption, presents findings that contradict it, and notes a change in practice.",
      "It describes a policy, explains its origins, and then argues that the policy should be abandoned.|unsup",
      "It compares the methods two districts use to decide which of their bridges need repair.|unsup",
      "It lists the causes of bridge failure and then ranks them from the most to least serious.|ovr",
      "Assumption (age), contrary findings (trucks and salt), new practice (scheduling by those measures).")
    return e.items


def cross() -> list[dict]:
    e = Entries("RW-CAS-03", "RW-CAS3", 7203, start=START)

    def X(d: int, t1: str, t2: str, stem: str, ok: str, w1: str, w2: str, w3: str, expl: str) -> None:
        e.add(d, stem, ok, [_w(w) for w in (w1, w2, w3)], expl, stimulus=f"Text 1\n{t1}\n\nText 2\n{t2}")

    X(7, "Primatologist Ada Kerr argues that the stone tools left by capuchin monkeys at Bracca Ridge reveal a cultural tradition. Young monkeys learn "
         "the nut-cracking technique by watching adults, and buried layers of tools show the same method in use at the site for at least 700 years.",
      "That young capuchins at Bracca watch adults is not in doubt. But groups at distant sites with the same kinds of stones and nuts use an "
         "identical technique, though they have had no contact with the Bracca monkeys. Lorne Veit suggests that the method may simply be the most "
         "efficient way to crack these nuts with these stones, one that each group arrives at on its own.",
      RESPOND.format(who="Veit", claim="Kerr's conclusion"),
      "By suggesting that the method may persist because of the materials rather than because it is taught.",
      "By rejecting the claim that young capuchins at Bracca Ridge watch adults while the adults crack open nuts.|opp",
      "By arguing that the buried layers of tools at Bracca Ridge are much more recent than 700 years old.|unsup",
      "By agreeing that the technique is cultural, since several separate groups of monkeys have come to share it.|rev",
      "Veit grants the watching but argues that identical methods in unconnected groups point to the stones and nuts, not tradition, as the reason the method persists.")
    X(6, "Urban planners widely recommend street trees as a way to reduce heat in cities. Canopies shade the pavement during the day, and water "
         "evaporating from leaves cools the air around them. Studies in several mid-sized cities have found tree-lined streets to be 2 to 4 degrees "
         "Celsius cooler than bare ones on summer afternoons.",
      "Climatologist Noor Asfar measured temperatures on the narrow streets of downtown Belmar, where tall buildings line both sides. During the day, "
         "tree-lined streets there were cooler, as expected. At night, however, they stayed warmer than bare streets, because the dense canopy, "
         "hemmed in by buildings, trapped heat that would otherwise have escaped upward.",
      RELATION, "Text 1 presents a widely held view, and Text 2 identifies a setting where that view needs qualifying.",
      "Text 2 offers a different explanation for the daytime cooling effect that Text 1 describes.|unsup",
      "Text 2 provides data that confirm Text 1's view in every respect for a larger kind of city.|opp",
      "Text 1 proposes a new city policy, and Text 2 reports what happened when the city of Belmar adopted it.|unsup",
      "Asfar confirms daytime cooling but finds nighttime warming in dense streets, a limit on the general recommendation.")
    X(7, "Linguist Mira Solvei attributes the decline of Eastern Thalic, a language of a single mountain valley, chiefly to the school reforms of the "
         "1950s, which required all teaching to be in the national language. Children educated after the reforms, she notes, rarely spoke Thalic "
         "with their own children.",
      "Census records show the number of Thalic speakers already falling in the 1920s, when the valley's young people began leaving for factory "
         "work in the lowlands. Historian Pavel Ostrin argues that migration, not schooling, set the decline in motion; the reforms of the 1950s "
         "only hastened a shift that was already under way.",
      SHARED, "The school reforms of the 1950s contributed in some measure to the decline of Thalic.",
      "Migration to the lowlands was the main reason that Thalic began to decline.|part",
      "More people spoke Thalic in the 1950s than had spoken it in the 1920s.|opp",
      "The school reforms of the 1950s had little effect on how often Thalic was used.|opp",
      "Solvei calls the reforms the chief cause; Ostrin says they hastened the decline. Both therefore give them some role. Migration as the main cause is Ostrin's view only.")
    X(6, "Management scholar Ilan Brecht argues that moving to a four-day working week raises productivity. He points to firms in which output per "
         "hour rose substantially in the year after weekly hours were cut.",
      "Studies of the four-day week usually draw on firms that volunteered to try it. Economist Rosa Tamm observes that such firms tend to have "
         "managers who already expected the change to succeed and who had already invested in efficient work practices. Comparing them with firms "
         "that never volunteered, she warns, may overstate what the shorter week itself achieves.",
      RESPOND.format(who="Tamm", claim="Brecht's argument"),
      "By cautioning that the firms Brecht cites may differ from others in ways that could explain their gains.",
      "By arguing that output per hour actually fell at most of the firms that adopted a four-day working week.|unsup",
      "By agreeing that shorter weeks raise productivity, because volunteer firms tend to invest in efficient practices.|rev",
      "By suggesting that managers at volunteer firms exaggerated the number of hours staff worked.|unsup",
      "Tamm does not deny the gains; she says the volunteer firms were already different, so the shorter week may not be the cause.")
    X(7, "Readers have long admired the narrator of Corin Adell's novel The Salt Year for her candor. In the first chapter she confesses her jealousy "
         "of her younger sister, and she returns to that admission again and again throughout the book.",
      "The narrator's confessions are frequent, but they are curiously well timed. Each admission of a small fault, critic Hal Brennoch observes, "
         "comes just before an account of some quarrel in which she casts herself as the injured party. Her candor about minor failings, he "
         "argues, is a strategy for winning the reader's trust on larger matters.",
      RESPOND.format(who="Brennoch", claim="the view of the narrator described"),
      "By granting that the narrator often admits faults while doubting that the admissions show real candor.",
      "By denying that the narrator ever admits to being jealous of her younger sister in the novel.|opp",
      "By arguing that readers can trust the narrator's accounts of her quarrels with other people.|rev",
      "By claiming that Adell meant for readers to dislike the narrator from the very first chapter.|unsup",
      "Brennoch accepts that the confessions happen ('frequent') but reads them as a tactic, not candor.")
    X(6, "Archaeologist Tova Rhee argues that the stone terraces on the slopes above Kessil were built in a single campaign around 900 CE, when a local "
         "ruler organized labor to expand grain production. The uniform height of the terrace walls, she contends, points to a centralized plan.",
      "Soil cores from the Kessil terraces contain grain pollen in layers spanning more than four centuries. Archaeologist Ben Ashari concludes that "
         "households built the terraces gradually, each family extending its own plots as needed, and that the uniform walls reflect a shared local "
         "building custom rather than any central plan.",
      SHARED, "The Kessil terraces were used, at least in part, for growing grain.",
      "The uniform walls of the terraces reflect a plan imposed by a single ruler.|part",
      "The terraces were completed within a single generation around 900 CE.|part",
      "The height of terrace walls reveals nothing about how they were built.|opp",
      "Rhee links the terraces to grain production; Ashari finds grain pollen in their soils. They disagree about who built them and how fast.")
    X(7, "Many ecologists hold that invasive plants thrive in new regions because they escape the parasites and predators that held them in check at "
         "home. This 'enemy release' is often cited to explain the rapid spread of the marsh reed Phragmen across northern estuaries.",
      "Biologist Saoirse Lindqvist compared Phragmen in estuaries where it is invasive with Phragmen in its native range. Invasive stands did carry "
         "fewer parasites. But when she removed parasites from native stands experimentally, the reeds grew no faster than before, suggesting that "
         "parasites had done little to limit the reed's growth in the first place.",
      RESPOND.format(who="Lindqvist", claim="the explanation of the reed's spread"),
      "By questioning whether escaping parasites explains the spread, since removing them did not speed growth.",
      "By disputing the claim that invasive stands of Phragmen carry fewer parasites than native stands.|opp",
      "By agreeing that enemy release explains the spread, since invasive stands carried fewer parasites.|part",
      "By arguing that Phragmen spreads because predators in northern estuaries tend to avoid it.|unsup",
      "Lindqvist confirms the parasite difference but shows it does not matter for growth, undercutting the explanation. Agreeing uses only half her result.")
    X(7, "Historians often date undated letters by the watermarks in their paper. Because mills replaced their watermark molds every few years, "
         "matching a watermark to a mill's records can place a letter within a narrow span of years.",
      "Archivist Ilka Moreau points out that paper was often stored for years before anyone wrote on it. In one merchant's collection, letters "
         "that their writers had dated were written, on average, eleven years after their paper was made, and some more than twenty.",
      RELATION, "Text 2 suggests that the method in Text 1 may date letters earlier than they were actually written.",
      "Text 2 argues that many of the watermarks discussed in Text 1 were in fact forged by later collectors.|unsup",
      "Text 2 offers evidence that mills changed their molds more often than Text 1 indicates.|unsup",
      "Text 2 shows that the method in Text 1 tends to date letters later than they were written.|rev",
      "A watermark dates the paper; if letters were written years after the paper was made, the method dates them too early.")
    X(7, "Economists Ama Teller and Jory Pike report that when the city of Wrenfield raised its minimum wage by 15 percent, employment in its "
         "restaurants did not fall. They conclude that moderate increases in the minimum wage need not cost jobs.",
      "Labor economist Desh Corrin notes that Wrenfield's increase coincided with a regional boom in tourism that lifted demand for restaurants "
         "across the state. During the same period, restaurants in nearby towns with no wage increase added jobs at nearly twice Wrenfield's rate.",
      RESPOND.format(who="Corrin", claim="Teller and Pike's conclusion"),
      "By suggesting that the increase may have slowed job growth even though employment did not fall.",
      "By agreeing that the increase had no effect, since restaurant employment in Wrenfield held steady.|part",
      "By arguing that the regional tourism boom was caused in part by Wrenfield's higher wages.|unsup",
      "By claiming that restaurant employment in Wrenfield fell sharply after the wage increase.|opp",
      "Steady employment during a boom, while comparable towns grew twice as fast, implies jobs that might have been added were not.")
    X(6, "In one study, students who read passages on paper scored higher on comprehension questions than students who read the same passages on "
         "screens. The gap was largest for long passages, leading the researchers to recommend printed texts for extended reading.",
      "A later study found the same gap at first. But when students reading on screens were given more time and taught to annotate digitally, "
         "their scores matched those of paper readers. The author argues that the gap reflects habits of reading on screens, not screens themselves.",
      SHARED, "Under at least some conditions, students understand less of what they read on screens than on paper.",
      "Screens are by their nature worse than paper for understanding long and complex texts.|part",
      "Teaching students to annotate digitally makes no difference to how well they understand.|opp",
      "Most students would rather read long passages on paper than read them on screens.|unsup",
      "Both studies observed the screen gap; they disagree about whether it is built into screens.")
    X(7, "Music historian Celia Brandt argues that the 18th-century composer Ottavio Renn wrote his keyboard sonatas for amateurs. Their modest "
         "technical demands suit players of limited skill, she notes, and they were sold by subscription to middle-class households.",
      "Renn's sonatas are technically modest, but pianist and scholar Nils Okafor finds them interpretively demanding: their long silences and abrupt "
         "shifts of key require a command of timing that few amateurs of the period could have achieved. Okafor suggests that Renn wrote with two "
         "audiences in mind, amateurs who could play the notes and professionals who could reveal what lay behind them.",
      RESPOND.format(who="Okafor", claim="Brandt's argument"),
      "By accepting that the sonatas are technically easy while denying that they were meant only for amateurs.",
      "By rejecting Brandt's claim that the sonatas were sold to middle-class households by subscription.|unsup",
      "By arguing that the sonatas were far too technically difficult for most of the amateur players of the period.|opp",
      "By agreeing that the sonatas were written for amateurs alone, given their long silences.|rev",
      "Okafor concedes the technical modesty but adds a professional audience, so amateurs were not the only intended players.")
    X(6, "Ecologist Tamsin Rook proposes that the bright stripes of the Calder newt warn predators that the newt is toxic. If so, she predicts, "
         "brightly striped newts should be attacked less often than dull ones.",
      "Ulf Haraldsen placed clay models of the Calder newt, painted with either bright or dull stripes, along forest trails. Birds attacked the dull "
         "models nearly three times as often. The difference appeared only where real Calder newts live, however; elsewhere, birds attacked both "
         "kinds of model at the same rate.",
      RELATION, "Text 2 reports a test that supports Text 1's prediction and suggests that predators' experience matters.",
      "Text 2 reports a test whose results contradict Text 1's prediction about brightly striped newts.|opp",
      "Text 2 proposes a different explanation for why the stripes of the Calder newt are so bright.|unsup",
      "Text 2 shows that birds attack Calder newts less often than they attack any other species of newt in the forest.|unsup",
      "Bright models were spared, as predicted, but only where birds could have met real toxic newts.")
    return e.items


def central() -> list[dict]:
    e = Entries("RW-IAI-01", "RW-IAI1", 7204, start=START)

    def C(d: int, stim: str, ok: str, w1: str, w2: str, w3: str, expl: str, stem: str = MAIN) -> None:
        e.add(d, stem, ok, [_w(w) for w in (w1, w2, w3)], expl, stimulus=stim)

    C(6, "Geologist Ottilie Brask studied why the sandstone arches of the Varren Plateau endure while nearby cliffs crumble. She found that the weight "
         "an arch carries presses the sand grains along its curve together, binding them more tightly than grains in unloaded rock. Arches that lose "
         "part of their load, she observed, then erode faster. Stress, which might be expected to hasten collapse, appears instead to preserve them.",
      "The load an arch carries seems to help it resist erosion.",
      "The arches erode faster than the cliffs around them.|opp",
      "Arches that carry too much weight eventually collapse.|unsup",
      "The plateau has more arches than other sites Brask studied.|unsup",
      "The final sentence states the point: stress preserves the arches. Losing load speeds erosion.")
    C(6, _lit("Lucan, a clockmaker, has just been told by a doctor that his eyesight is failing.",
              "He went back to the workshop and sat at the bench as he had every morning for forty years. The loupe lay where he had left it, and "
              "beside it the half-assembled movement of the Ferrand clock, its wheels laid out in the order he would need them. He picked up the "
              "smallest wheel and held it to the window, turning it until the light caught each tooth in turn. Then he set it in its place and began, "
              "slowly, to work."),
      "Despite troubling news, Lucan chooses to carry on with his work, at least for now.",
      "Lucan decides to give up clockmaking now that he cannot see clearly.|opp",
      "Lucan cannot finish the Ferrand clock because a small wheel is missing.|unsup",
      "Lucan regrets the forty years he has spent working alone at his bench.|unsup",
      "After the diagnosis he returns to the bench, checks the wheel and begins 'slowly, to work'.")
    C(7, "Ecologists have usually estimated the carbon stored in peat bogs from the depth of the peat. Hydrologist Remy Osei found that this method can "
         "badly mislead in the bogs of the Lund Basin, where the lower layers have been compressed by the weight of the peat above them. A meter of "
         "deep peat there can hold nearly twice the carbon of a meter near the surface, so estimates based on depth miss much of what the bogs store.",
      "Depth-based estimates miss carbon in some bogs because deep peat is denser.",
      "Bogs in the Lund Basin store less carbon than ecologists had believed until now.|opp",
      "Ecologists no longer use the depth of peat to estimate carbon in bogs.|unsup",
      "Surface peat holds more carbon per meter than deep peat does in these bogs.|rev",
      "Compressed deep peat holds more carbon per meter, so a depth-only estimate is too low.")
    C(6, "Researchers who study household recycling often simply ask people how much they recycle, though people tend to overstate their good habits. "
         "Sociologist Fen Abara instead examined the contents of recycling bins at 600 homes. Households that called themselves diligent recyclers did "
         "put out more recyclable material than others, but they also put more items that cannot be recycled in their bins, contaminating the loads. "
         "Enthusiasm and accuracy in recycling, Abara suggests, are quite different things.",
      "Self-described keen recyclers recycle more but also make more sorting errors.",
      "Households that recycle keenly contaminate fewer loads than others.|opp",
      "Surveys measure recycling habits better than examining bins does.|opp",
      "Most households recycle far less than they tell researchers they do.|det",
      "Abara's finding has two halves: more recycling and more contamination. Overstatement is background, not the main idea.")
    C(7, "The cathedral of San Ortolo is often described as the work of one architect, Marco Vendel, whose name is carved on its foundation stone. "
         "Building accounts show, however, that Vendel died when only the crypt was finished, and that over the next ninety years at least four "
         "master builders altered his plans, raising the nave and replacing his flat ceiling with vaults. The building's celebrated unity, art "
         "historian Yara Pell argues, owes as much to the restraint of these successors as to Vendel's design.",
      "The cathedral's unity reflects the choices of several builders, not one architect.",
      "Vendel's plans for the cathedral were followed exactly by the builders who succeeded him.|opp",
      "The cathedral actually lacks the unity of design that critics have praised in it.|opp",
      "The vaults are the most admired architectural feature of the San Ortolo cathedral.|unsup",
      "Pell credits the successors' restraint alongside Vendel. The unity itself is not disputed.")
    C(6, "Many songbirds learn their songs from adult tutors during a brief window in their first months. The Ardel finch was assumed to follow this "
         "pattern, but biologist Kofi Lamarre recorded wild males over several years and found that individuals kept adding new syllables well into "
         "adulthood, often copying neighbors that had arrived from distant populations. For this species at least, Lamarre's recordings suggest, "
         "song learning is not confined to youth.",
      "Ardel finches appear to keep learning new song elements as adults.",
      "Ardel finches learn their songs only from tutors early in life.|opp",
      "Most songbirds continue to change their songs throughout adulthood.|ovr",
      "Ardel finches avoid neighbors that come from distant populations.|unsup",
      "Lamarre's finding is limited to this species ('for this species at least'), so the claim about most songbirds overreaches.")
    C(6, _lit("Ines is preparing for a visit from her sister, Pilar.",
              "The table was set for two, and Ines had moved the good chair to face the window so that Pilar would see the garden first. Then she "
              "moved it back. Pilar had never cared for gardens, and would only say something about the weeds. Ines stood for a while with her hand on "
              "the chair, then set it at an angle, half toward the window and half toward the room, where it looked as uncertain as she felt."),
      "Ines's fussing over the chair reveals her uneasy hopes for her sister's visit.",
      "Ines is eager to show Pilar the garden that she has worked hard to keep free of weeds.|unsup",
      "Ines expects the visit to go badly and so decides to call it off at the last minute.|unsup",
      "Ines arranges the room exactly as Pilar had asked her to in a letter beforehand.|unsup",
      "The chair moved, moved back and left 'as uncertain as she felt' mirrors Ines's unease about Pilar.")
    C(6, "When the port city of Halvard opened a free-trade zone in 2004, officials expected manufacturing jobs to grow, and in Halvard they did. "
         "Economist Lidia Rask found, however, that most of the zone's factories had moved there from elsewhere in the same region rather than being "
         "newly established, and manufacturing employment across the region as a whole barely changed. The zone, Rask concludes, moved jobs more "
         "than it created them.",
      "The zone mainly shifted jobs within the region rather than adding new ones.",
      "Manufacturing jobs in Halvard fell after the zone was opened in 2004.|opp",
      "Most of the zone's factories had moved there from other countries.|opp",
      "The region lost many of its manufacturing jobs to other port cities.|unsup",
      "Halvard gained jobs, but the region's total barely changed because factories relocated.")
    C(7, "Astronomers estimate a star's age partly from how fast it spins, since stars gradually slow down as stellar winds carry away their mass. "
         "Observations by Anika Thorvald's team, however, show that some older stars stop slowing partway through their lives, apparently because "
         "changes in their magnetic fields weaken the winds that carry spin away. For such stars, estimates based on spin may make them seem younger "
         "than they really are.",
      "Spin may make some older stars seem young because their slowing stalls.",
      "Stars spin faster as they age because winds carry away their mass.|rev",
      "Magnetic fields have no effect on how quickly stars lose their spin.|opp",
      "Spin rate is the most reliable way to estimate the age of a star.|ovr",
      "A star that stops slowing keeps a fast spin, which a spin-based estimate reads as youth.")
    C(5, "Most accounts of the 1887 strike at the Tellmar mill credit its success to its leader, Hanna Rusk. Letters in the town archive suggest a "
         "broader picture. They show that the strike fund was run by a committee of shopkeepers, who gave credit to striking families, and that "
         "weavers in two nearby towns refused to take the strikers' jobs. Rusk's leadership mattered, but the strike may have succeeded because so "
         "many others supported it.",
      "The strike's success depended on wide support, not only on its leader.",
      "Hanna Rusk played little part in the 1887 strike at the Tellmar mill.|ovr",
      "Shopkeepers in Tellmar opposed the strike and refused credit to strikers.|opp",
      "Weavers from nearby towns took the jobs of the striking Tellmar workers.|opp",
      "'Rusk's leadership mattered, but...' adds the community's role without dismissing hers.")
    return e.items


def evidence() -> list[dict]:
    e = Entries("RW-IAI-02", "RW-IAI2", 7205, start=START)

    def F(d: int, stim: str, who: str, what: str, ok: str, w1: str, w2: str, w3: str, expl: str, weaken: bool = False) -> None:
        stem = (WEAKEN if weaken else SUPPORT).format(who=who, what=what)
        e.add(d, stem, ok, [_w(w) for w in (w1, w2, w3)], expl, stimulus=stim)

    F(7, "Marine ecologist Moana Reyes hypothesizes that the Teller's crab covers its shell with living sponges mainly to make itself distasteful to "
         "predators, not to hide from them by blending in with the sponge-covered reef.",
      "Reyes", "hypothesis",
      "Fish that bit sponge-covered crabs usually spat them out, even when the crabs sat on bare sand in plain view.",
      "Sponge-covered crabs were attacked less often on sponge-covered reef than on bare open sand.|opp",
      "Sponge-covered crabs spent more of each day searching for food than crabs without sponges.|irr",
      "Sponges attached to crab shells grew faster than the same sponges growing on reef rocks.|irr",
      "Rejection even where the crab is clearly visible points to taste, not camouflage. Lower attack rates on matching reef fit camouflage instead.")
    F(7, "Historian Corin Valdes claims that the 14th-century town of Ebbro built its second ring of walls because its population had outgrown the "
         "first, not because the town faced a new military threat.",
      "Valdes", "claim",
      "The land inside the new wall stayed mostly empty for a century, while its towers were rebuilt twice after sieges.",
      "The second ring of walls enclosed nearly twice as much land as the first ring had enclosed.|det",
      "Tax rolls show that Ebbro's population roughly doubled in the decades before the wall was begun.|opp",
      "The stone for the second ring of walls came from quarries owned by the town's ruling council.|irr",
      "Empty land means no crowding needed the space, and repeated sieges point to defense. A larger enclosure is what either motive would produce.",
      weaken=True)
    F(5, "Psychologist Kenji Albright argues that people judge a statement to be truer when it is easy to read, regardless of what the statement says.",
      "Albright", "argument",
      "Participants rated the same statements as truer in a crisp font than in a faint, hard-to-read one.",
      "Participants rated true trivia statements as truer than false ones, whatever font was used.|irr",
      "Participants read the statements printed in a crisp font faster than those printed in a faint font.|part",
      "Participants said they liked crisp fonts better than faint fonts when asked to choose.|irr",
      "Only the key holds the content fixed and shows readability changing judgments of truth.")
    F(7, "Linguist Hela Moravec claims that speakers of Orrin drop the final vowel of many words mainly to save time in fast, casual conversation.",
      "Moravec", "claim",
      "Speakers dropped final vowels as often when reading formal texts slowly as when chatting quickly.",
      "Speakers dropped final vowels more often in fast, casual conversation than in slow, careful speech.|opp",
      "Older speakers of Orrin dropped final vowels less often than younger speakers did.|irr",
      "Final vowels were dropped more often at the ends of long words than of short words.|irr",
      "If slow, formal reading shows the same rate, speed is not driving the change.", weaken=True)
    F(7, "Agronomist Pita Lomax hypothesizes that growing beans among maize raises maize yields because the beans add nitrogen to the soil, not because "
         "the bean plants crowd out weeds.",
      "Lomax", "hypothesis",
      "Maize grown with beans outyielded maize grown alone even in plots that were kept weed-free by hand.",
      "Plots of maize grown with beans had far fewer weeds than plots of maize grown alone.|opp",
      "Maize grown with beans outyielded maize grown alone in plots that were left full of weeds.|und",
      "Beans grown among maize gave smaller harvests than beans grown in plots of their own.|irr",
      "Removing weeds from both plots rules out the weed explanation, leaving nitrogen. A yield gain in weedy plots fits either explanation.")
    F(6, "Economist Sahar Linde argues that the town of Corbel's new weekly farmers' market has drawn shoppers away from the town's only supermarket.",
      "Linde", "argument",
      "The supermarket's sales on market days were no lower than its sales on the other days of the week.",
      "The farmers' market drew more shoppers on its opening day than the supermarket did.|irr",
      "Most market shoppers said they had once bought all their vegetables at the supermarket.|opp",
      "Prices at the farmers' market were higher than supermarket prices for most items.|irr",
      "If shoppers were diverted, sales should dip on market days; unchanged sales cut against the argument.", weaken=True)
    F(7, "Art historian Bettina Moss argues that the painter Aurel Fenn added the human figures in his landscapes only after the scenery was finished, "
         "treating them as an afterthought.",
      "Moss", "argument",
      "Infrared scans show trees and hills painted in full beneath each figure, with no space left for it.",
      "Fenn's letters describe long walks he took to sketch the hills and trees near his village.|irr",
      "Most of the figures in Fenn's landscapes are small and placed near the edges of the scene.|und",
      "The figures in Fenn's landscapes are painted in the same colors as the surrounding scenery.|irr",
      "Finished scenery under each figure shows the figures were painted on top later. Small, marginal figures are only loosely consistent with an afterthought.")
    F(6, "Ornithologist Della Prieto claims that Sorrel warblers began spending the winter in the northern town of Ketterby, instead of migrating south, "
         "because residents there began putting out garden feeders.",
      "Prieto", "claim",
      "Sorrel warblers wintered in Ketterby in large numbers decades before garden feeders were common.",
      "Sorrel warblers that winter in Ketterby visit garden feeders more often than any other birds there do.|opp",
      "Sorrel warblers that migrate south feed mostly on wild fruit and insects during the winter.|irr",
      "The number of Sorrel warblers wintering in Ketterby has risen steadily in recent decades.|det",
      "If the birds wintered there before feeders were common, feeders cannot have started the habit.", weaken=True)
    F(7, "Sociologist Imre Gal argues that residents of the city of Pallis trust their local government more when they can see how public money is "
         "spent, and that the city's new online spending map raised trust for that reason.",
      "Gal", "argument",
      "Trust rose among residents who had used the map but not among neighbors in the same districts who had not.",
      "Trust in local government rose across all of Pallis in the year the online spending map was launched.|und",
      "Most residents of Pallis said in a survey that they had heard of the online spending map.|irr",
      "Trust in local government rose just as much in nearby cities that had no spending map of their own.|opp",
      "Comparing users with nonusers in the same districts ties the rise to the map itself; a citywide rise could have many causes.")
    F(6, "Microbiologist Lena Achebe hypothesizes that a soil bacterium protects wheat roots from a fungus by producing an antifungal compound.",
      "Achebe", "hypothesis",
      "Mutant bacteria unable to make the compound protected wheat roots as well as normal bacteria did.",
      "The compound stopped the fungus from growing when it was added to dishes in the laboratory.|opp",
      "The bacterium was found on wheat roots in fields where the fungus had never been recorded.|irr",
      "Wheat roots grew longer in soil where the bacterium was present than in soil without it.|irr",
      "Protection without the compound means the compound is not how the bacterium protects the roots.", weaken=True)
    F(6, "Historian Lauro Pinheiro argues that the anonymous 1793 pamphlet The Lamplighter's Plea was written by the printer Maud Selwyn rather than by "
         "the poet to whom it is usually credited.",
      "Pinheiro", "argument",
      "The pamphlet shares spelling habits with Selwyn's letters but not with any of the poet's manuscripts.",
      "Selwyn's shop printed several other pamphlets on similar political subjects during 1793.|und",
      "The poet is known to have published a number of other pamphlets anonymously during the 1790s.|opp",
      "The Lamplighter's Plea sold more copies than any other pamphlet printed that year.|irr",
      "Spelling habits shared with Selwyn and absent from the poet point to her as the writer. Printing similar pamphlets shows only that she printed them.")
    F(7, "Urban economist Ruth Ndiaye claims that a 2015 rezoning of the Calloway district, which allowed taller apartment buildings, slowed the rise of "
         "rents there.",
      "Ndiaye", "claim",
      "Rents in Calloway rose faster after 2015 than in similar districts whose zoning stayed the same.",
      "Rents in Calloway kept rising after 2015, though more slowly than they had before.|und",
      "Few new tall buildings were actually finished in Calloway until 2019, four years after the rezoning.|det",
      "Rents rose in almost every district of the city, rezoned or not, in the years following 2015.|irr",
      "Faster rent growth than in comparable unrezoned districts cuts against a slowing effect. Continued but slower growth fits the claim.",
      weaken=True)
    return e.items


def quantitative() -> list[dict]:
    e = Entries("RW-IAI-03", "RW-IAI3", 7206, start=START)

    def Q(d: int, intro: str, rows: list[list[str]], stem: str, ok: str, w1: str, w2: str, w3: str, expl: str) -> None:
        e.add(d, stem, ok, [_w(w) for w in (w1, w2, w3)], expl, stimulus=intro + "\n\n" + table(rows))

    # 1. protected reefs lost less cover
    reefs = {"Arlen Bank": ("protected", 42, 38), "Toro Shoal": ("unprotected", 45, 29),
             "Mira Flats": ("protected", 31, 27), "Kesh Reef": ("unprotected", 36, 30)}
    loss = {k: v[1] - v[2] for k, v in reefs.items()}
    assert max(loss[k] for k in reefs if reefs[k][0] == "protected") < min(loss[k] for k in reefs if reefs[k][0] == "unprotected")
    assert max(v[1] for v in reefs.values()) == reefs["Toro Shoal"][1]
    assert reefs["Arlen Bank"][2] > max(reefs["Toro Shoal"][2], reefs["Kesh Reef"][2])
    assert not loss["Kesh Reef"] < loss["Mira Flats"]
    Q(6, "Marine biologist Sela Moreno compared coral cover on four reefs, two inside a marine protected area and two outside it. Moreno hypothesized "
         "that reefs inside the protected area lost less coral cover between 2010 and 2020 than reefs outside it.",
      [["Reef", "Status", "Coral cover, 2010 (%)", "Coral cover, 2020 (%)"]] + [[k, v[0], str(v[1]), str(v[2])] for k, v in reefs.items()],
      T_SUPPORT.format(who="Moreno", what="hypothesis"),
      "Each protected reef lost 4 percentage points of cover, while the unprotected reefs lost 16 and 6.",
      "Toro Shoal, an unprotected reef, had more coral cover in 2010 than any other reef in the table.|data",
      "Arlen Bank had more coral cover in 2020 than either of the two reefs outside the protected area did.|data",
      "Kesh Reef lost less coral cover between 2010 and 2020 than Mira Flats, a protected reef, lost.|misread",
      "The hypothesis is about loss. Arlen Bank and Mira Flats each lost 4 points; Toro Shoal lost 16 and Kesh Reef 6. Levels in a single year do not compare losses.")

    # 2. bus frequency vs ridership: weaken
    bus = {"Dunmore": (12, 88), "Pell": (6, 95), "Ostrava": (9, 61), "Lark": (4, 40)}
    assert bus["Pell"][0] * 2 == bus["Dunmore"][0] and bus["Pell"][1] > bus["Dunmore"][1]
    assert bus["Lark"][0] == min(v[0] for v in bus.values()) and bus["Lark"][1] == min(v[1] for v in bus.values())
    assert bus["Dunmore"][0] == max(v[0] for v in bus.values())
    assert bus["Ostrava"][0] < bus["Dunmore"][0] and bus["Ostrava"][1] < bus["Dunmore"][1]
    Q(6, "Transport economist Hamid Rossi claims that among cities of similar size, those whose buses run more often have more bus trips per resident. "
         "The table shows data for four such cities.",
      [["City", "Buses per hour on main routes", "Annual bus trips per resident"]] + [[k, str(v[0]), str(v[1])] for k, v in bus.items()],
      T_WEAKEN.format(who="Rossi", what="claim"),
      "Pell, with half as many buses per hour as Dunmore, had more annual bus trips per resident than Dunmore.",
      "Lark had both the fewest buses per hour and the fewest annual bus trips per resident of the four cities.|opp",
      "Dunmore had more buses per hour on its main routes than any of the other three cities in the table.|data",
      "Ostrava had fewer buses per hour than Dunmore and also fewer annual bus trips per resident than Dunmore.|opp",
      "Pell runs fewer buses than Dunmore yet has more trips per resident, the reverse of the claimed pattern. The Lark and Ostrava comparisons fit the claim.")

    # 3. share, not count
    lib = {"North": (1200, 300), "River": (800, 280), "Hill": (1500, 390), "Market": (600, 150)}
    share = {k: v[1] / v[0] for k, v in lib.items()}
    assert max(share, key=share.get) == "River" and round(share["River"] * 100) == 35
    assert max(lib, key=lambda k: lib[k][1]) == "Hill" and round(share["North"] * 100) == 25
    Q(6, "A city library counted visitors to four branches during one week and recorded how many were under 18. A librarian noted that although "
         "Hill branch had the most young visitors, the branch where young visitors made up the largest share of all visitors was _______",
      [["Branch", "Total visitors", "Visitors under 18"]] + [[k, f"{v[0]:,}", str(v[1])] for k, v in lib.items()],
      T_COMPLETE, "River branch, where 280 of the 800 visitors, or 35 percent, were under 18.",
      "Hill branch, where 390 visitors were under 18, more than at any other branch.|data",
      "North branch, where 300 of the 1,200 visitors, or 25 percent, were under 18.|misread",
      "Market branch, which had fewer total visitors than any other branch that week.|irr",
      "Shares: North 25%, River 35%, Hill 26%, Market 25%. The statement asks for share, so River, not Hill.")

    # 4. exception example: crop variety that did worse with irrigation
    crops = {"Amber": (3.1, 4.0), "Delta": (2.8, 3.6), "Ruma": (3.4, 3.2), "Sol": (2.5, 3.3)}
    worse = [k for k, v in crops.items() if v[1] < v[0]]
    assert worse == ["Ruma"]
    assert crops["Amber"][1] == max(v[1] for v in crops.values())
    gains = {k: round(v[1] - v[0], 1) for k, v in crops.items()}
    assert gains["Amber"] == 0.9 and gains["Sol"] == 0.8 and gains["Delta"] == 0.8
    Q(7, "Agronomist Priya Okeke tested drip irrigation on four sorghum varieties. Irrigation generally raised yields, but not for every variety. For "
         "example, _______",
      [["Variety", "Yield without irrigation (t/ha)", "Yield with irrigation (t/ha)"]] + [[k, str(v[0]), str(v[1])] for k, v in crops.items()],
      T_COMPLETE, "Ruma yielded 3.4 tonnes per hectare without irrigation but only 3.2 tonnes with it.",
      "Amber yielded 4.0 tonnes per hectare with irrigation, the highest of the four varieties.|data",
      "Sol yielded 2.5 tonnes per hectare without irrigation, the lowest of the four varieties.|data",
      "Delta yielded 0.8 tonnes per hectare more with irrigation than it yielded without it.|data",
      "The example must show a variety irrigation did not help. Only Ruma fell (3.4 to 3.2); the others are true but rose.")

    # 5. claim about proportion of survey respondents
    resp = {"Under 30": (240, 168), "30-49": (310, 186), "50-64": (200, 90), "65 and over": (150, 45)}
    pct = {k: round(100 * v[1] / v[0]) for k, v in resp.items()}
    assert pct == {"Under 30": 70, "30-49": 60, "50-64": 45, "65 and over": 30}
    assert resp["30-49"][1] > resp["Under 30"][1]
    Q(7, "Sociologist Arturo Lindqvist surveyed residents of Halden about whether they had used the city's new bike-share system. Lindqvist claims "
         "that the likelihood of having used the system declines steadily with age.",
      [["Age group", "Respondents", "Respondents who had used bike-share"]] + [[k, str(v[0]), str(v[1])] for k, v in resp.items()],
      T_SUPPORT.format(who="Lindqvist", what="claim"),
      "The share who had used bike-share fell from 70 percent of those under 30 to 30 percent of those 65 and over.",
      "More respondents aged 30-49 had used bike-share than respondents in any other age group.|data",
      "Respondents aged 30-49 made up the largest age group of the people who answered Lindqvist's survey.|irr",
      "Only 45 of the 150 respondents aged 65 and over had used the bike-share system at all.|part",
      "The claim is about likelihood, a share: 70%, 60%, 45%, 30%. The 30-49 group had the most users only because it was largest.")

    # 6. weaken: noise and nest success
    nests = {"Quarry edge": (78, 0.41), "Highway verge": (72, 0.58), "River meadow": (41, 0.55), "Old orchard": (38, 0.62)}
    assert nests["Highway verge"][0] > nests["River meadow"][0] and nests["Highway verge"][1] > nests["River meadow"][1]
    assert nests["Quarry edge"][0] == max(v[0] for v in nests.values()) and nests["Quarry edge"][1] == min(v[1] for v in nests.values())
    assert nests["Old orchard"][1] == max(v[1] for v in nests.values()) and nests["Old orchard"][0] == min(v[0] for v in nests.values())
    Q(7, "Ecologist Fenna Brightwater claims that background noise lowers the nesting success of meadow pipits, so that the noisier a site is, the "
         "smaller the share of nests that produce fledglings.",
      [["Site", "Average noise level (decibels)", "Share of nests producing fledglings"]] + [[k, str(v[0]), f"{v[1]:.2f}"] for k, v in nests.items()],
      T_WEAKEN.format(who="Brightwater", what="claim"),
      "The highway verge was much noisier than the river meadow, yet a slightly larger share of its nests produced fledglings.",
      "The quarry edge was the noisiest site and also had the smallest share of nests that produced fledglings.|opp",
      "The old orchard was the quietest site and also had the largest share of nests that produced fledglings.|opp",
      "The river meadow and the old orchard were both much quieter than the quarry edge or the highway verge.|data",
      "72 dB with 0.58 against 41 dB with 0.55 runs against the claimed pattern. The quarry and orchard results fit it.")

    # 7. complete: compares change rates
    sales = {"Novels": (420, 380), "Biographies": (150, 210), "Poetry": (60, 90), "Travel": (200, 190)}
    pct_change = {k: (v[1] - v[0]) / v[0] for k, v in sales.items()}
    assert max(pct_change, key=pct_change.get) == "Poetry" and pct_change["Travel"] < 0
    assert round(pct_change["Poetry"] * 100) == 50 and round(pct_change["Biographies"] * 100) == 40
    assert sales["Biographies"][1] - sales["Biographies"][0] == 60 and sales["Poetry"][1] - sales["Poetry"][0] == 30
    Q(7, "A bookseller compared monthly sales by category in two years. Biographies gained the most copies of any category, but measured as a "
         "percentage of their earlier sales, the fastest growth came in _______",
      [["Category", "Copies sold per month, 2023", "Copies sold per month, 2024"]] + [[k, str(v[0]), str(v[1])] for k, v in sales.items()],
      T_COMPLETE, "poetry, whose sales rose by half, from 60 to 90 copies a month.",
      "biographies, whose sales rose by 60 copies a month, from 150 to 210.|data",
      "novels, which remained the best-selling category in both years.|irr",
      "travel books, whose sales rose from 190 to 200 copies a month.|misread",
      "Poetry grew 50% (60 to 90); biographies grew 40% (150 to 210). Travel actually fell from 200 to 190.")

    # 8. support: hypothesis needs comparison with control
    trial = {"Ward A (new rota)": (14.2, 9.1), "Ward B (new rota)": (13.8, 8.7), "Ward C (old rota)": (14.5, 14.1), "Ward D (old rota)": (13.9, 13.6)}
    drops = {k: round(v[0] - v[1], 1) for k, v in trial.items()}
    assert min(drops["Ward A (new rota)"], drops["Ward B (new rota)"]) > 4 * max(drops["Ward C (old rota)"], drops["Ward D (old rota)"])
    assert trial["Ward C (old rota)"][0] == max(v[0] for v in trial.values())
    Q(6, "A hospital tested a new nursing rota on two wards while two similar wards kept the old rota. Nurse researcher Abena Collier hypothesized "
         "that the new rota, rather than some change affecting the whole hospital, reduced the number of overtime hours worked.",
      [["Ward", "Overtime hours per nurse per month, before", "Overtime hours per nurse per month, after"]]
      + [[k, str(v[0]), str(v[1])] for k, v in trial.items()],
      T_SUPPORT.format(who="Collier", what="hypothesis"),
      "Overtime fell by about 5 hours per nurse on both new-rota wards but by under 1 hour on old-rota wards.",
      "Overtime fell by about 5 hours per nurse per month on Ward A and on Ward B after the rota changed.|part",
      "Ward C had more overtime hours per nurse before the change than any other ward in the trial.|data",
      "Overtime on the old-rota wards stayed above 13 hours per nurse per month throughout the whole trial.|part",
      "To rule out a hospital-wide change, the new-rota drop must be set against the old-rota wards. Each wrong choice gives only one side.")

    # 9. complete: misleading total vs per capita
    clin = {"Arden": (52_000, 1_300), "Bexley": (18_000, 720), "Corran": (31_000, 930), "Dulwich": (24_000, 600)}
    rate = {k: v[1] / v[0] * 1000 for k, v in clin.items()}
    assert round(rate["Bexley"]) == 40 and round(rate["Arden"]) == 25 and round(rate["Corran"]) == 30 and round(rate["Dulwich"]) == 25
    assert max(rate, key=rate.get) == "Bexley" and max(clin, key=lambda k: clin[k][1]) == "Arden"
    Q(7, "A health researcher compared flu vaccinations given at clinics in four towns. Arden gave the most vaccinations, but relative to its "
         "population it ranked below two other towns. The highest rate, in fact, was in _______",
      [["Town", "Population", "Vaccinations given"]] + [[k, f"{v[0]:,}", f"{v[1]:,}"] for k, v in clin.items()],
      T_COMPLETE, "Bexley, which gave 720 vaccinations to a population of 18,000, or 40 per 1,000 people.",
      "Arden, which gave 1,300 vaccinations, more than any of the other three towns.|data",
      "Corran, which gave 930 vaccinations to a population of 31,000, or 30 per 1,000 people.|misread",
      "Dulwich, which gave 600 vaccinations, the fewest of the four towns in the table.|irr",
      "Rates per 1,000: Arden 25, Bexley 40, Corran 30, Dulwich 25. Corran's rate is real but second.")

    # 10. weaken: price and demand claim with an exception
    tea = {"Highland": (8.50, 410), "Coastal": (6.00, 520), "Smoked": (9.75, 470), "Green": (5.25, 300)}
    assert tea["Smoked"][0] == max(v[0] for v in tea.values()) and tea["Smoked"][1] > tea["Highland"][1] and tea["Smoked"][1] > tea["Green"][1]
    assert tea["Coastal"][0] < tea["Highland"][0] and tea["Coastal"][1] > tea["Highland"][1]
    assert tea["Green"][0] == min(v[0] for v in tea.values()) and not tea["Highland"][1] < tea["Green"][1]
    Q(6, "A shop owner claims that among the four teas she sells, the more a tea costs per tin, the fewer tins of it she sells each month.",
      [["Tea", "Price per tin ($)", "Tins sold per month"]] + [[k, f"{v[0]:.2f}", str(v[1])] for k, v in tea.items()],
      T_WEAKEN.format(who="the shop owner", what="claim"),
      "Smoked tea was the most expensive per tin, yet it outsold both Highland tea and Green tea each month.",
      "Coastal tea cost less per tin than Highland tea and also sold more tins each month than Highland tea did.|opp",
      "Green tea was the cheapest of the four teas, at $5.25 for a tin, during the period shown.|data",
      "Highland tea sold fewer tins each month than Green tea did, though it cost more per tin.|misread",
      "The most expensive tea outsold two cheaper teas, against the claim. Highland in fact sold more than Green (410 to 300), so that choice misreads the table.")
    return e.items


def inferences() -> list[dict]:
    e = Entries("RW-IAI-04", "RW-IAI4", 7207, start=START)

    def N(d: int, stim: str, ok: str, w1: str, w2: str, w3: str, expl: str) -> None:
        assert stim.endswith("_______"), stim[-30:]
        e.add(d, INFER, ok, [_w(w) for w in (w1, w2, w3)], expl, stimulus=stim)

    N(7, "Archaeologists at the Neolithic site of Varrow found that cattle bones from the earliest layers come from animals of all ages and both sexes, "
         "while bones from later layers come mostly from young males and old females. Herders who keep cattle mainly for milk typically slaughter "
         "surplus young males early and keep females until they stop producing. These findings suggest that, over time, the people of Varrow _______",
      "came to value their cattle more for milk than they had at first.",
      "stopped eating beef and raised their cattle for milk alone.|ovr",
      "kept fewer cattle than the people of other early settlements.|unsup",
      "began hunting wild cattle of every age and either sex for their meat.|rev",
      "The later pattern matches a milk-focused herd; the earlier mixed ages do not. Young males were still eaten, so 'milk alone' overreaches.")
    N(6, "In a study of 2,000 hospital patients, those prescribed the drug Kelvor fell more often than those not prescribed it. But Kelvor is given "
         "mostly to patients over 80, who fall more often whatever their medication. Among patients over 80, those taking Kelvor fell no more often "
         "than those who were not. The study therefore suggests that the higher rate of falls among patients taking Kelvor _______",
      "reflects the age of those patients rather than an effect of the drug.",
      "shows that Kelvor causes falls among patients under the age of 80.|unsup",
      "would rise even further if Kelvor were given to younger patients.|unsup",
      "proves that Kelvor protects patients over 80 from falling.|ovr",
      "Within the over-80 group the drug made no difference, so the overall gap comes from who receives it.")
    N(7, "On the island of Corra, skinks living on the rocky north shore have longer legs than skinks in the shrubland to the south. Biologist Jun "
         "Arata moved shrubland skinks to a rocky islet with no skinks, and within fifteen generations their descendants' legs were measurably longer. "
         "Yet skinks hatched in the laboratory and raised on rocks grew legs no longer than those raised on branches. Arata concludes that the long "
         "legs of the north-shore skinks _______",
      "are inherited traits shaped over generations, not a response to each skink's surroundings.",
      "develop in each individual skink as it grows up climbing over rough and rocky ground.|opp",
      "help the skinks climb quickly through the branches of the shrubs on the southern side.|unsup",
      "would become shorter within a single lifetime if the skinks were moved to the shrubland.|opp",
      "Legs lengthened over generations on the islet but not within one lifetime in the lab, pointing to inheritance rather than individual development.")
    N(6, "Scholars studying the medieval Cardow Chronicle noticed that its entry for the year 1140 uses spellings that became common in the region only "
         "after about 1200, while the entries for earlier and later years use spellings typical of their own periods. One explanation is that the "
         "original pages for 1140 were lost and later _______",
      "replaced by a scribe working at least two generations after the events.",
      "rewritten by a scribe who had personally witnessed the events of 1140.|opp",
      "replaced with pages copied from a chronicle written before the year 1140.|opp",
      "moved to a different library from the one holding the rest of the chronicle.|irr",
      "Spellings from after 1200 in a replacement point to a scribe working decades later, not to a witness or an older source.")
    N(7, "When the government of Ostland cut the tax on electric cars, sales of electric cars rose 40 percent the following year. Sales of all new cars, "
         "however, rose 38 percent that same year, as a recession ended and buyers made purchases they had delayed. Electric cars' share of new-car "
         "sales was therefore _______",
      "nearly unchanged, suggesting the tax cut did little to shift buyers' choices.",
      "sharply higher, showing that the tax cut made electric cars far more popular.|ovr",
      "lower than before, since most of the new buyers chose gasoline cars instead.|unsup",
      "impossible to judge, because sales of every kind of new car rose that year.|unsup",
      "Electric sales grew 40% while all sales grew 38%, so the share barely moved: the rise mostly followed the market.")
    N(6, "Wolves in the Karsk Mountains hunt both red deer and wild boar. Over a decade in which the region's deer population fell by half, the share of "
         "boar in the wolves' diet rose from 20 percent to 55 percent, while the number of wolves stayed roughly the same. This suggests that the "
         "Karsk wolves _______",
      "were able to turn to boar as deer became scarcer.",
      "prefer boar to deer even when deer are plentiful.|opp",
      "were the main cause of the decline in deer numbers.|unsup",
      "declined in number as their main prey disappeared.|opp",
      "More boar in the diet as deer fell, with wolf numbers steady, shows a successful switch.")
    N(7, "Astronomers can detect a distant planet by the slight dimming it causes as it passes in front of its star. Such a passage is visible only if the "
         "planet's orbit is nearly edge-on as seen from Earth, which is true of only a small fraction of orbits, and the fraction is smaller still "
         "for planets that orbit far from their stars. Surveys that rely on this method have therefore probably _______",
      "found a larger share of close-in planets than actually exists.",
      "missed most of the planets that orbit very close to their stars.|rev",
      "detected every planet whose orbit is edge-on as seen from Earth.|ovr",
      "overestimated how far most planets orbit from their stars.|rev",
      "Distant orbits are less often visible, so the method over-samples close-in planets.")
    N(7, "The diary of the painter Rosa Lindemann records the date on which she began each of her canvases. Several paintings long assumed to belong to "
         "her early career do not appear in the diary, which she kept without a break from 1890 until her death. Each of these paintings bears her "
         "signature and was exhibited by Lindemann herself, and each is on a type of canvas first manufactured in 1888. The paintings were therefore "
         "most likely _______",
      "made between 1888 and 1890, before she began keeping the diary.",
      "made after 1890 by Lindemann, who forgot to record them.|unsup",
      "made well before 1888, at the very start of her career.|opp",
      "made by another painter who copied Lindemann's style.|opp",
      "The canvas sets the earliest date (1888) and the unbroken diary the latest (1890). Her signature and exhibition rule out another painter.")
    N(6, "In a memory experiment, participants studied a list of words and were tested either right away or a week later. Before the test, some "
         "participants reread the list once, while others took a practice quiz on it instead. On the immediate test, rereaders did slightly better; on "
         "the delayed test, the quizzed participants did far better. These results suggest that practice quizzes _______",
      "may be most valuable for remembering material over the long term.",
      "help most when a test comes immediately after studying.|rev",
      "are less useful than rereading for most kinds of learning.|ovr",
      "work only for lists of words, not for other material.|unsup",
      "Quizzing lost slightly at once but won clearly after a week.")
    N(7, "Polls that followed the same residents of the city of Marren over time found that, once the new tram line opened, those living within a "
         "kilometer of it were far more likely to support extending it than those living farther away. Before the line was built, the same residents "
         "had shown no such difference. This pattern suggests that _______",
      "experience of the tram may have made nearby residents more supportive of it.",
      "residents far from the line had opposed the tram from the very beginning of planning.|opp",
      "the tram line was built where support for it had always been strongest.|opp",
      "residents near the line used the tram less often than planners expected.|unsup",
      "The same people diverged only after the line opened, which points to living with the tram as the cause.")
    N(6, "Ice cores from the Saren glacier contain layers of volcanic ash. The layers dated to 1350 and 1420 match the chemistry of the Hekel volcano, "
         "900 kilometers away, which written records say erupted in both years. A third layer, dated to 1385, has the same chemistry, although no "
         "surviving record mentions an eruption of Hekel that year. The ice core thus suggests that _______",
      "Hekel may have erupted in 1385 without the eruption being recorded.",
      "the written records misdate Hekel's eruptions of 1350 and 1420.|unsup",
      "ash from Hekel could not have traveled as far as the Saren glacier.|opp",
      "Hekel erupted more violently in 1385 than in any other year.|unsup",
      "Hekel-type ash in a layer with no matching record points to an unrecorded eruption.")
    N(7, "Many bird species of the Ostrel archipelago lost the ability to fly. Flightless species arose only on islands that had no ground-dwelling "
         "mammal predators before humans arrived, and on those islands nearly all such species died out within a few centuries of settlement, as rats "
         "and dogs arrived with the settlers. Together these facts suggest that flightlessness _______",
      "arose where it carried little risk and became a danger once predators came.",
      "was the reason that settlers brought rats and dogs with them to the islands.|unsup",
      "protected the birds from the predators that arrived along with the settlers.|opp",
      "evolved mostly on islands that already had many ground-dwelling predators.|opp",
      "Flightlessness appeared only without predators and was followed by extinction once predators came.")
    N(5, "The Brannock Library lends musical instruments as well as books. Last year it doubled the number of guitars in its collection, yet the waiting "
         "list for guitars grew longer. Most of the new borrowers had signed up after a local news story about the program. The longer waiting list "
         "was most likely caused by _______",
      "a rise in demand that outpaced the larger supply.",
      "a fall in the number of guitars available to lend.|opp",
      "borrowers keeping their guitars for longer periods.|unsup",
      "the library lending fewer books than in past years.|irr",
      "Supply doubled, but the news story brought new borrowers faster still.")
    N(7, "Early printed editions of the play The Glass Orchard contain a scene in which the heroine reads a letter aloud. The scene does not appear in "
         "the playwright's manuscript, which she kept revising by hand until shortly before her death. All the printed editions derive from a version "
         "prepared for the stage by the theater's manager. Scholars have concluded that the letter scene was probably _______",
      "added for performance rather than written as part of the playwright's own text.",
      "removed by the playwright from the printed editions in the years shortly before her death.|rev",
      "the most widely admired scene in the playwright's handwritten manuscript.|opp",
      "written by the playwright after the earliest printed edition had appeared.|unsup",
      "The scene is only in the stage-derived prints and absent from the manuscript she kept revising.")
    return e.items


def transitions() -> list[dict]:
    e = Entries("RW-EOI-01", "RW-EOI1", 7208, start=START)

    def T(d: int, text: str, ok: str, w1: str, w2: str, w3: str, expl: str) -> None:
        assert "_______" in text
        e.add(d, TRN, ok, [(w1, "rel"), (w2, "rel"), (w3, "rel")], expl, stimulus=text)

    T(6, "Classical economic models assume that buyers weigh every available option before choosing. _______ shoppers in Lena Avila's field study "
         "typically compared only two or three of the dozens of jams on display before picking one.",
      "In practice,", "Consequently,", "Similarly,", "For this reason,", "The study shows what actually happens, against the model's assumption.")
    T(7, "The Halver Codex was long believed to have been copied and decorated in a single monastery. Its painted initials, _______ appear in at least "
         "three distinct styles, each matching the work of a different regional workshop.",
      "however,", "therefore,", "for instance,", "in addition,", "Three workshop styles cut against the single-monastery belief.")
    T(5, "The kapok tree's seeds are wrapped in fibers so light that the wind can carry them for kilometers. _______ the tree can colonize clearings "
         "far from the forest where its parent grew.",
      "As a result,", "Nevertheless,", "By contrast,", "In other words,", "Colonizing distant clearings follows from wind-carried seeds.")
    T(7, "Some historians credit the printing press with spreading literacy by lowering the price of books. But cheap books mattered only to people "
         "who could already read. _______ the growth of town schools, which began a century before the press, may deserve as much credit as the "
         "press itself.",
      "For that reason,", "Even so,", "By contrast,", "By the same token,", "Because books helped only existing readers, the schools that made readers deserve credit: a conclusion.")
    T(6, "Most comets lose material each time they pass near the Sun, so they gradually shrink. Comet Varga-4, _______ has grown brighter and larger "
         "over its last three passages, possibly because a fresh layer of ice is being exposed.",
      "by contrast,", "accordingly,", "for example,", "in turn,", "Varga-4 behaves opposite to most comets.")
    T(7, "The new stadium, its backers say, will draw visitors and revive the surrounding district. _______ stadiums do bring crowds on game days. "
         "But studies of a dozen similar projects find that spending near new stadiums mostly shifts from other parts of the city rather than "
         "growing overall.",
      "Granted,", "Thus,", "Moreover,", "Specifically,", "The writer concedes a point before 'But' answers it.")
    T(6, "The jury of the Kessler Prize tends to favor ambitious novels over polished ones. _______ in the last decade it has passed over three widely "
         "praised but modest debuts in favor of sprawling, uneven epics.",
      "Indeed,", "Even so,", "In contrast,", "Previously,", "The second sentence strengthens the first with evidence.")
    T(6, "Researchers first confirmed that the enzyme could break down plastic in the laboratory at 70 degrees Celsius. _______ they altered three of "
         "its amino acids so that it would work at the much cooler temperatures found in landfills.",
      "Building on that result,", "In spite of that result,", "Unlike that result,", "That is,", "The modification builds on the first finding.")
    T(7, "Bilingual speakers often take slightly longer than monolingual speakers to name pictures, a delay sometimes read as a sign of mental strain. "
         "_______ the delay may simply reflect the larger store of words that bilinguals must search, since monolinguals with unusually large "
         "vocabularies show a similar delay.",
      "Alternatively,", "Consequently,", "In the same way,", "Specifically,", "The sentence offers a second possible explanation for the delay.")
    T(5, "The Corvel Bridge carries more traffic than any other bridge in the region. _______ it is the oldest, having opened in 1891, so engineers "
         "worry about its ability to bear such heavy loads.",
      "Moreover,", "Consequently,", "For instance,", "Even so,", "Its age is a further fact that, with the traffic, explains the worry.")
    return e.items


def synthesis() -> list[dict]:
    e = Entries("RW-EOI-02", "RW-EOI2", 7209, start=START)

    def S(d: int, goal: str, notes: list[str], ok: str, w1: str, w2: str, w3: str, expl: str) -> None:
        stim = NOTES_INTRO + "\n".join(f"- {n}" for n in notes)
        e.add(d, SYNTH.format(goal=goal), ok, [_w(w) for w in (w1, w2, w3)], expl, stimulus=stim)

    S(6, "The student wants to emphasize how the two observatories differ in purpose.",
      ["Kettle Peak Observatory opened in 1962 and has a 2.4-meter telescope.", "Brannoch Observatory opened in 1964 and has a 2.2-meter telescope.",
       "Both observatories stand at about 2,400 meters above sea level.", "Kettle Peak is used mainly for research on distant galaxies.",
       "Brannoch is used mainly for public education and school visits."],
      "Kettle Peak is used mainly for research on distant galaxies, while Brannoch is used mainly for public education.",
      "Kettle Peak, opened in 1962, has a 2.4-meter telescope, while Brannoch, opened in 1964, has a 2.2-meter one.|goal",
      "Both observatories stand at about 2,400 meters and opened within two years of each other in the 1960s.|goal",
      "Brannoch Observatory, which opened in 1964, is used mainly for public education and for school visits.|goal",
      "The goal is a difference in purpose. One choice gives a difference in size, one gives similarities, and one gives only Brannoch's purpose.")
    S(7, "The student wants to present the study's conclusion to an audience unfamiliar with Lumen octopuses.",
      ["Lumen octopuses live on shallow reefs off the Tarrow Islands.", "Biologist Ida Brandt wanted to know if they recognize individual people.",
       "One diver fed the octopuses; another touched them with a bristle brush.",
       "After a week, the octopuses approached the first diver and squirted water at the second, even when both wore identical suits.",
       "Brandt concluded that Lumen octopuses can tell individual humans apart."],
      "Lumen octopuses, which live on reefs off the Tarrow Islands, can tell individual humans apart, Ida Brandt concluded.",
      "Ida Brandt concluded that the octopuses could tell individual humans apart, even when the divers wore identical suits.|goal",
      "Lumen octopuses approached a diver who fed them and squirted water at another diver who brushed them.|goal",
      "In Ida Brandt's study, one diver fed the octopuses, and another diver touched them with a bristle brush.|goal",
      "Only the key both explains what Lumen octopuses are and states the conclusion. The others give the conclusion without the species, or the method and results.")
    S(6, "The student wants to emphasize the scale of the seed vault's collection.",
      ["The Larkin Seed Vault opened in 2011 in the hills above Tarrow.", "It was built to protect crops against disasters.",
       "It holds about 1.3 million seed samples.", "The samples come from about 48,000 plant varieties.", "Ninety countries contribute seeds."],
      "The Larkin Seed Vault holds about 1.3 million seed samples from 48,000 varieties, sent by ninety countries.",
      "Opened in 2011 in the hills above Tarrow, the Larkin Seed Vault was built to protect the world's crops from disasters.|goal",
      "The Larkin Seed Vault was built to help protect the world's crops from the effects of future disasters.|goal",
      "The Larkin Seed Vault, located in the hills above the town of Tarrow, first opened its doors in 2011.|goal",
      "Scale means the numbers: samples, varieties and contributing countries.")
    S(7, "The student wants to explain why the tablet is important to scholars.",
      ["In 2019 a farmer near Ostrel found a bronze tablet.", "Its inscription is in Old Merish, an ancient language.",
       "The inscription lists the names of fourteen towns.", "Before the find, only six Old Merish words were known.",
       "Using the tablet, scholars have since identified forty more Old Merish words."],
      "Only six Old Merish words were known before 2019; the tablet has since helped scholars identify forty more.",
      "In 2019, a farmer working near Ostrel found a bronze tablet bearing an inscription in Old Merish.|goal",
      "The bronze tablet found near Ostrel in 2019 lists the names of fourteen towns in Old Merish.|goal",
      "Old Merish is an ancient language whose inscription on a bronze tablet was found near Ostrel.|goal",
      "Importance lies in what the tablet added: from six known words to forty more.")
    S(6, "The student wants to contrast the two painters' methods.",
      ["Ama Duro and Lise Corvin both paint harbor scenes.", "Duro works from photographs.", "Duro finishes a painting in a few days.",
       "Corvin paints outdoors, directly from life.", "Corvin spends months on each painting.", "Both showed work at the Merrow Gallery in 2022."],
      "Duro paints harbors from photographs in a few days, whereas Corvin paints them outdoors from life over months.",
      "Both Duro and Corvin paint harbor scenes, and both of them showed work at the Merrow Gallery in 2022.|goal",
      "Ama Duro works from photographs and is able to finish each of her harbor paintings in a few days.|goal",
      "Lise Corvin, who paints scenes of harbors, showed her work at the Merrow Gallery in 2022.|goal",
      "A contrast of methods needs both painters' methods set against each other.")
    S(7, "The student wants to present the study's main finding while acknowledging a limitation of the study.",
      ["Economist Rahul Venn studied 300 small firms in the city of Darrow.", "Firms that adopted a four-day week kept staff longer.",
       "Average staff stays rose from 2.1 to 3.4 years.", "The study included firms from only one city.", "All the firms had fewer than 50 employees."],
      "Venn found that small Darrow firms adopting a four-day week kept staff longer, though he studied only one city.",
      "Venn's study of 300 small firms in Darrow included only firms that had fewer than fifty employees.|goal",
      "In the firms that adopted a four-day week, average staff stays rose from 2.1 years to 3.4 years.|goal",
      "Rahul Venn studied 300 firms in Darrow, all of them employing fewer than fifty people in total.|goal",
      "The key states the finding and names a limit. The others give only a limit, only the finding, or only the sample.")
    S(6, "The student wants to emphasize a similarity between the two frog species.",
      ["The Bellan frog lives in mountain streams in the north.", "The Ostry frog lives in lowland ponds in the south.",
       "The Bellan frog lays about 200 eggs at a time.", "The Ostry frog lays as many as 1,500 eggs at a time.",
       "Both species carry their tadpoles to water on their backs."],
      "Though their habitats differ, Bellan and Ostry frogs both carry their tadpoles to water on their backs.",
      "The Bellan frog lays about 200 eggs at a time, whereas the Ostry frog lays as many as 1,500.|goal",
      "The Bellan frog lives in northern mountain streams, but the Ostry frog lives in southern ponds.|goal",
      "The Ostry frog, which lives in southern lowland ponds, carries its tadpoles to water on its back.|goal",
      "Only the key names something both species share. The Ostry choice describes the behavior for one species only.")
    S(7, "The student wants to present the research question to an audience already familiar with tidal power.",
      ["Tidal turbines generate electricity from moving seawater.", "Several turbines have been installed in the Rennet Strait.",
       "Engineer Kai Orrin wanted to know whether seals avoid operating turbines.", "Orrin tagged forty seals near the strait.",
       "Tagged seals came no closer than 500 meters to running turbines."],
      "Kai Orrin set out to learn whether seals in the Rennet Strait avoid tidal turbines while they are running.",
      "Tidal turbines, which generate electricity from moving seawater, have been installed in the Rennet Strait.|goal",
      "Kai Orrin found that tagged seals came no closer than 500 meters to the tidal turbines that were running.|goal",
      "By tagging forty seals near the Rennet Strait, Kai Orrin was able to track how the animals moved there.|goal",
      "The question is whether seals avoid the turbines. Explaining tidal power is unneeded for this audience; the others give a result or the method.")
    S(6, "The student wants to make a generalization about Yara Okun's poetry collections.",
      ["Poet Yara Okun has published three collections.", "Harbor Lines (2008) is about fishing families.",
       "Salt Ledger (2013) is about shipyard workers.", "Night Ferry (2019) is about the crews of ferries.",
       "All three focus on people who work on or near the sea."],
      "In all three of her collections, Yara Okun writes about people whose work is on or near the sea.",
      "Yara Okun's collection Salt Ledger, published in 2013, is made up of poems about shipyard workers.|goal",
      "Okun's first collection was Harbor Lines, from 2008, and her latest is Night Ferry, from 2019.|goal",
      "Night Ferry, a collection Okun published in 2019, is a book of poems about the crews of ferries.|goal",
      "A generalization covers all the collections; the others describe one or list dates.")
    S(7, "The student wants to emphasize that the finding was unexpected.",
      ["Scientists long assumed that microbes at deep-sea vents need sulfur to grow.", "The Kerr Vent lies 2,600 meters below the surface.",
       "Microbiologist Tova Lund found a new microbe at the Kerr Vent.", "The microbe grows using hydrogen alone, with no sulfur."],
      "Contrary to the belief that vent microbes need sulfur, Lund found one at the Kerr Vent that uses only hydrogen.",
      "Tova Lund found a new microbe at the Kerr Vent that grows using hydrogen as its only source of energy.|goal",
      "Scientists have long assumed that the microbes living around deep-sea vents require sulfur in order to grow and survive.|goal",
      "The Kerr Vent, where Tova Lund found a new kind of microbe, lies 2,600 meters below the surface.|goal",
      "Showing that a finding was unexpected requires setting it against the earlier assumption.")
    S(6, "The student wants to specify the cause of the tunnel's delay.",
      ["The Hollin tunnel was scheduled to open in 2021.", "It opened in 2024.", "In 2020 workers struck an unmapped underground river.",
       "The flooding halted digging for fourteen months.", "The final cost was about 30 percent over budget."],
      "The Hollin tunnel opened three years late after workers struck an unmapped river that halted digging.",
      "The Hollin tunnel, scheduled to open in 2021, did not open until 2024, a delay of three years.|goal",
      "The final cost of the Hollin tunnel ended up about 30 percent higher than the tunnel's original budget.|goal",
      "In 2020, digging on the Hollin tunnel stopped, and it did not start again for fourteen months.|goal",
      "Only the key names the cause: the underground river. The others give the delay, the cost or the stoppage without its reason.")
    S(7, "The student wants to introduce the novel and its author to an audience unfamiliar with both.",
      ["Tessa Morrow is a novelist from the port city of Callan.", "The Lantern Year (2020) is her third novel.",
       "It follows the daughter of a lighthouse keeper.", "It won the Hale Prize in 2021.", "It has been translated into twelve languages."],
      "The Lantern Year, the third novel by Callan-born Tessa Morrow, follows a lighthouse keeper's daughter.",
      "The Lantern Year, which won the Hale Prize in 2021, has since been translated into a total of twelve languages.|goal",
      "Morrow's third novel follows the daughter of a lighthouse keeper and won the Hale Prize in 2021.|goal",
      "Novelist Tessa Morrow grew up in the port city of Callan and has now published three novels.|goal",
      "An unfamiliar audience needs to learn who Morrow is and what the novel is about; the others leave out the author, the title or the novel.")
    return e.items


def boundaries() -> list[dict]:
    e = Entries("RW-SEC-01", "RW-SEC1", 7210, start=START)

    def B(d: int, text: str, ok: str, w1: str, w2: str, w3: str, expl: str) -> None:
        assert "_______" in text
        e.add(d, CONV, ok, [(w, "punct") for w in (w1, w2, w3)], expl, stimulus=text)

    B(7, "The surveyors' report listed three hazards along the proposed route: a fault line near the coast, which had shifted twice in a century; a "
         "stretch of marshland, prone to flooding in _______ and a ridge of loose shale above the river.",
      "spring;", "spring,", "spring:", "spring", "List items that contain commas are separated by semicolons, matching the one after 'century'.")
    B(6, "In her study of medieval trade routes, historian Ama _______ argues that river ports mattered more than coastal ones.",
      "Ostrow", "Ostrow,", "Ostrow;", "Ostrow:", "'Historian Ama Ostrow' is the subject; no punctuation separates it from its verb 'argues'.")
    B(6, "Few plants survive on the island's northern _______ there, constant wind strips the moisture from the thin soil.",
      "cliffs;", "cliffs,", "cliffs", "cliffs, which", "Two independent clauses need a semicolon; a comma alone makes a splice, and 'which' leaves the clause broken.")
    B(7, "The expedition's most valuable find was not a fossil at all but a field notebook, one that a surveyor had left in the cave in _______ and that "
         "described rock layers since lost to mining.",
      "1887", "1887,", "1887;", "1887:", "'One that... and that...' joins two parallel clauses; no mark belongs before 'and'.")
    B(6, "Because the sample of patients was so _______ the researchers cautioned that their results might not apply to the wider population.",
      "small,", "small;", "small.", "small:", "A comma follows the introductory 'Because' clause; a semicolon, period or colon would cut it off as a fragment.")
    B(7, "Archivist Leda Moor posed a deceptively simple _______ who decided which of the town's letters were worth keeping?",
      "question:", "question,", "question", "question that", "A colon after the complete clause introduces the question it announces.")
    B(5, "The Larn River, which drains nearly a third of the _______ floods almost every spring.",
      "province,", "province", "province;", "province:", "The nonessential clause opened with a comma must close with one before the verb 'floods'.")
    B(6, "Most of the library's manuscripts were damaged in the fire. Its most valuable _______ a fourteenth-century atlas of the northern coasts, "
         "survived untouched in a vault.",
      "holding,", "holding", "holding;", "holding:", "The appositive is closed with a comma after 'coasts', so it must open with one.")
    B(7, "The two theories make sharply different _______ the first expects the ice sheet to thin evenly, while the second expects it to break apart "
         "at its edges.",
      "predictions:", "predictions,", "predictions", "predictions that", "A colon after a complete clause introduces the explanation of the predictions; a comma alone splices two clauses.")
    return e.items


def form() -> list[dict]:
    e = Entries("RW-SEC-02", "RW-SEC2", 7211, start=START)

    def F(d: int, text: str, ok: str, w1: str, w2: str, w3: str, expl: str) -> None:
        e.add(d, CONV, ok, [_w(w) for w in (w1, w2, w3)], expl, stimulus=text)

    F(6, "The collection of letters, diaries and ledgers that historians recovered from the merchant's warehouse _______ new evidence about the "
         "town's trade with the north.",
      "offers", "offer|agr", "are offering|agr", "have offered|agr", "The subject is the singular 'collection', not the nearer plural nouns.")
    F(6, "Each of the research teams submitted _______ findings to the journal within a week of the deadline.",
      "its", "their|agr", "it's|word", "they're|word", "'Each' is singular, so the possessive is 'its'.")
    F(7, "Having analyzed thousands of hours of recorded speech, _______",
      "the linguists concluded that the dialect was fading faster than expected.",
      "the linguists' conclusion was that the dialect was fading faster than expected.|mod",
      "it was concluded by the linguists that the dialect was fading quite fast.|mod",
      "the dialect, the linguists concluded, was fading faster than expected.|mod",
      "The linguists did the analyzing, so 'the linguists' must follow the comma.")
    F(6, "By the time the archive opened to the public in 2019, conservators _______ more than 4,000 damaged maps.",
      "had restored", "restore|tense", "have restored|tense", "will restore|tense", "An action finished before a past event takes the past perfect.")
    F(6, "Among the expedition's most important findings _______ a jawbone, two teeth and a set of stone blades.",
      "were", "was|agr", "is|agr", "has been|agr", "The inverted subject 'a jawbone, two teeth and a set of stone blades' is plural.")
    F(7, "The two _______ joint report argued that the canal should be widened before the dam was raised.",
      "engineers'", "engineer's|agr", "engineers|word", "engineers's|word", "Two engineers share the report: plural possessive 'engineers''.")
    F(6, "Neither the surveyor's notes nor the photograph taken that afternoon _______ the exact position of the boundary stone.",
      "shows", "show|agr", "have shown|agr", "are showing|agr", "With 'neither... nor', the verb agrees with the nearer subject, the singular 'photograph'.")
    F(7, "The council insisted that the developer _______ the building's historic facade before beginning any work on the interior.",
      "restore", "restores|tense", "restored|tense", "is restoring|tense", "After 'insisted that', the subjunctive base form is used.")
    F(5, "The grant will pay for three projects: cataloguing the letters, digitizing the maps and _______ an online exhibit.",
      "creating", "to create|par", "the creation of|par", "they will create|par", "The list continues the '-ing' pattern: cataloguing, digitizing, creating.")
    return e.items


ALL = (words, structure, cross, central, evidence, quantitative, inferences, transitions, synthesis, boundaries, form)
