"""Top-up batch 14 (2026-11-11): a second batch of hard Reading and Writing drafts for the harder Module 2.

Follows rw_topup_b12.py: 130 drafts at difficulty 6-7 (a few 5), dense academic prose and invented literary excerpts, with
wrong options that are tempting because they are half-right, reversed, true but beside the point, or slightly too strong.
Lessons from the blind solve of batch 12 are applied: each transition item admits only one logically possible option, and
each boundary item has only one acceptable punctuation choice. Quantitative-evidence keys are checked against the table in code.
Invented people, places, works and studies throughout; no passage or topic repeats batch 12. All drafts need an independent
blind solve and human review.

Ids start at 700 for every tag (batch 12 used 500; 600-699 is reserved for a parallel batch).
"""
from __future__ import annotations

from rw_build import trn_trap, CONV, TRN, WIC, Entries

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
START = 700


def _w(s: str) -> tuple[str, str]:
    text, code = s.rsplit("|", 1)
    return text, code


def _lit(context: str, excerpt: str) -> str:
    return f"The following text is from a short story. {context}\n\n{excerpt}"


def table(rows: list[list[str]]) -> str:
    return "\n".join("| " + " | ".join(r) + " |" for r in rows)


def words() -> list[dict]:
    e = Entries("RW-CAS-01", "RW-CAS1", 7401, start=START)

    def W(d: int, text: str, ok: str, w1: str, w2: str, w3: str, expl: str) -> None:
        assert "_______" in text
        e.add(d, WIC, ok, [_w(w) for w in (w1, w2, w3)], expl, stimulus=text)

    W(7, "Critics who dismissed the architect Halvor Brenn's early houses as merely _______ missed their logic: each odd angle, it later emerged, "
         "had been set to catch the low winter sun at a particular hour of the day.",
      "capricious", "methodical|opp", "derivative|word", "austere|word",
      "The critics saw the odd angles as whims; the colon reveals a hidden logic behind them. 'Methodical' is what the houses turned out to be, "
      "not what the critics dismissed them as.")
    W(6, "The botanist's field notes are _______ to a fault: a single entry on a fern may run to six pages, recording not only the plant but the "
         "weather, the slope of the ground and the color of the nearby rocks.",
      "exhaustive", "perfunctory|opp", "elliptical|opp", "polemical|word",
      "Six pages on one fern, recording everything around it, is exhaustive. 'Perfunctory' and 'elliptical' describe notes that leave things out.")
    W(7, "Far from being a _______ of the region's dairy boom, the cheese cooperative at Lessing predates it by forty years; if anything, its "
         "success persuaded neighboring farmers to switch from grain to milk.",
      "by-product", "catalyst|rev", "precursor|rev", "casualty|word",
      "'Far from' denies that the cooperative resulted from the boom, since it came first and helped cause it. 'Catalyst' and 'precursor' are "
      "what the text says it was, so denying them contradicts the rest of the sentence.")
    W(6, "Linguist Oriel Fenwick argues that the slang of the dockworkers in Port Ammery is not the _______ jargon that outsiders take it to be. "
         "Its terms follow strict rules of formation, and new workers are corrected sharply when they coin words carelessly.",
      "haphazard", "systematic|opp", "obscure|word", "archaic|unsup",
      "Strict rules of formation answer the charge that the slang is haphazard. Rules do nothing to show the slang is easy for outsiders, so "
      "'obscure' is not what the evidence refutes.")
    W(7, "The senator's reply was _______: by praising the bill's goals at length while never saying how she would vote, she gave each side "
         "something to quote and neither side a commitment.",
      "equivocal", "forthright|opp", "acerbic|tone", "perfunctory|word",
      "Saying much while committing to nothing is equivocal. A reply given 'at length' is not perfunctory, and praise is not acerbic.")
    W(6, "When the letter finally came, Sefa read it twice and set it face down on the table, her expression so _______ that her brother, "
         "watching from the doorway, could not tell whether the news was good or bad.",
      "inscrutable", "transparent|opp", "anguished|unsup", "animated|word",
      "Her brother cannot read the news in her face, so her expression is inscrutable. 'Anguished' would tell him the news was bad.")
    W(7, "Economic historian Vida Marchetti contends that the building codes of nineteenth-century Castrell were largely _______: inspectors' "
         "reports show that the rules on wall thickness and fire exits went unenforced even in the years just after they were passed, and "
         "fines were almost never collected.",
      "nominal", "stringent|opp", "obsolete|word", "contested|unsup",
      "Rules that exist on paper but are never enforced are nominal. 'Obsolete' implies they once worked and aged; the text says they were "
      "ignored from the start.")
    W(6, "Pollinator surveys in the Delmar valley had suggested that bumblebee numbers were stable. A closer look showed that this stability "
         "was _______: a steep decline in two native species had been masked by the spread of a third species introduced from abroad.",
      "illusory", "precarious|word", "enduring|opp", "seasonal|unsup",
      "The totals hid real declines, so the stability was not real: illusory. 'Precarious' would grant that the stability existed but was at risk.")
    W(7, "In her lectures, the novelist Edda Rauch argues that a well-made ending should surprise readers and yet feel _______, as though "
         "they ought to have seen it coming even though, on a first reading, they did not.",
      "inevitable", "predictable|opp", "arbitrary|opp", "ambivalent|word",
      "An ending that surprises but seems, looking back, bound to happen feels inevitable. 'Predictable' contradicts the surprise.")
    W(5, "In the 1890s the Garron Canal carried more freight than any railway in the province, but by 1920 it had become a _______ waterway, "
         "used only by a handful of pleasure boats and the occasional barge of gravel.",
      "marginal", "congested|opp", "treacherous|unsup", "provisional|word",
      "A canal used by only a few boats has become marginal to the province's trade. Nothing suggests danger or a temporary status.")
    W(7, "Although the treaty was hailed at the time as a breakthrough, historian Yusuf Brannagh argues that it merely _______ arrangements "
         "that the two kingdoms had been observing informally for decades, putting into writing a peace that already existed.",
      "codified", "overturned|opp", "anticipated|rev", "jeopardized|unsup",
      "Putting existing informal arrangements into writing is codifying them. 'Anticipated' reverses the order: the arrangements came first.")
    W(7, "Biologist Kemi Hartwell found that the tadpoles' response to the scent of predators was _______ rather than fixed: tadpoles "
         "raised in ponds with many predators fled at the faintest trace, while those from predator-free ponds barely reacted.",
      "contingent", "instinctive|opp", "uniform|opp", "erratic|word",
      "The response depends on how the tadpoles were raised: contingent. 'Erratic' means random, but the variation follows a clear pattern.")
    return e.items


def structure() -> list[dict]:
    e = Entries("RW-CAS-02", "RW-CAS2", 7402, start=START)

    def S(d: int, stim: str, stem: str, ok: str, w1: str, w2: str, w3: str, expl: str) -> None:
        if stem.startswith("Which choice best describes the function"):
            start = stem.split("'")[1]
            assert start in stim, start
        e.add(d, stem, ok, [_w(w) for w in (w1, w2, w3)], expl, stimulus=stim)

    S(6, "Historians have attributed the collapse of glassmaking in the town of Velde around 1650 to competition from cheaper imported glass. "
         "Excavating the town's workshops, archaeologist Noa Beckford found that the furnaces were abandoned abruptly, with half-finished vessels "
         "still inside, and that the abandonment coincided with a layer of ash from a fire that destroyed much of the town. Competition may have "
         "weakened the industry, Beckford allows, but it seems not to have been what ended it.",
      PURPOSE, "To present evidence that a sudden event, not a gradual pressure, ended an industry.",
      "To argue that imported glass had no effect at all on the glassmaking workshops of Velde.|ovr",
      "To explain why imported glass was cheaper than the glass that was made in Velde.|unsup",
      "To describe the methods Beckford used to date the layer of ash in Velde's workshops.|unsup",
      "Abandoned furnaces with work still inside and a fire layer point to a sudden end. Beckford allows that competition may have weakened the "
      "industry, so 'no effect at all' overstates her view.")
    S(7, "The poet Ilka Varn wrote almost entirely in short, rhymed quatrains, a form many of her contemporaries considered too light for serious "
         "subjects. Her collection Winter Ledger uses it to record her father's long illness. The quatrains' tidy rhymes, rather than softening "
         "the material, sharpen it: each neat closing line lands on a detail, a missed dose or an unanswered letter, that the form's "
         "cheerfulness makes harder to bear.",
      FUNCTION.format(start="Her collection Winter Ledger"),
      "It introduces a work in which the poet uses a form for a subject it was thought unsuited to.",
      "It explains why Varn's contemporaries considered the quatrain too light for serious subjects.|unsup",
      "It shows that Varn set the quatrain aside when she came to write about her father's illness.|opp",
      "It identifies the details that make the closing lines of Varn's quatrains hard to bear.|det",
      "The first sentence says the quatrain was thought too light for serious matters; this sentence names a book that uses it for a father's "
      "illness. The details come in the next sentence.")
    S(6, "Seismologists have long relied on networks of costly ground sensors to map earthquake activity. Geophysicist Tomas Rivka has tested a "
         "cheaper alternative: the fiber-optic cables that already carry internet traffic beneath many cities. Tiny disturbances in the light "
         "passing through a cable reveal ground motion along its whole length. Rivka cautions, however, that cables laid in shallow trenches "
         "pick up so much noise from road traffic that small tremors can be lost.",
      STRUCTURE, "It describes a usual approach, presents a cheaper alternative, and then notes a weakness of that alternative.",
      "It identifies a flaw in ground sensors and then explains how Rivka was able to remove that flaw entirely.|ovr",
      "It compares two methods of detecting tremors and concludes that the older of the two should be abandoned entirely.|unsup",
      "It explains how fiber-optic cables carry internet traffic and then describes how the cables were first laid.|part",
      "Ground sensors, then cables as a cheaper option, then the caution about traffic noise. The text never says the old method should go.")
    S(6, _lit("Bettany is waiting for the result of an audition.",
              "The hallway clock was the old kind, with a second hand that stuttered before each tick, and Bettany found herself counting the "
              "stutters instead of the seconds. Twice she was sure the door at the end of the hall was opening; twice it was only the radiator. "
              "By the time the clerk actually appeared, she had rehearsed the bad news so often that the good news, when it came, sounded at "
              "first like a mistake."),
      PURPOSE, "To show how a character's anxious waiting shapes the way she receives the outcome.",
      "To suggest that Bettany doubts whether the clerk has reported the result to her accurately.|unsup",
      "To describe in close physical detail the hallway in which Bettany waits for the clerk.|part",
      "To reveal that Bettany had been confident from the start that the audition went well.|opp",
      "Counting stutters and mistaking the radiator show her anxiety; having rehearsed bad news, she hears good news as a mistake. The "
      "'mistake' is her first impression, not doubt about the clerk.")
    S(7, "Ecologists often assume that a species' range ends where its environment becomes too harsh. The Ridley's skipper, a butterfly, "
         "complicates that assumption. Its northern limit lies well south of where winters become too cold for it: caterpillars moved farther "
         "north in experiments survived the winters easily. What the skipper cannot survive without is a particular grass, and that grass "
         "stops where the skipper does.",
      FUNCTION.format(start="Its northern limit lies well south"),
      "It gives evidence that climate does not set the northern boundary of the skipper's range.",
      "It explains why the caterpillars that were moved north in the experiments survived the winters.|unsup",
      "It identifies the factor that actually limits how far north the Ridley's skipper is found.|det",
      "It presents the assumption about species' ranges that the rest of the text goes on to support.|rev",
      "The sentence shows the skipper could survive colder winters, so climate does not stop it. The grass, the actual limit, is named in "
      "the next sentence.")
    S(6, "Economist Ines Paley studied why some small farms in the Corrigan district kept growing older apple varieties after large wholesalers "
         "stopped buying them. Paley found that the farms selling directly to customers at roadside stands were the ones most likely to keep "
         "the old trees. Customers, she learned, would drive long distances for varieties they remembered from childhood, and paid prices "
         "that more than made up for the lost wholesale orders.",
      PURPOSE, "To explain why some farms found it worthwhile to keep crops that large buyers no longer wanted.",
      "To argue that wholesalers should start buying the older apple varieties grown in Corrigan again.|unsup",
      "To show that farms with roadside stands earned more than any other kind of farm in Corrigan.|ovr",
      "To describe how customers in Corrigan first came to learn about the older apple varieties.|unsup",
      "The text explains the farms' choice: direct customers paid enough to replace wholesale orders. It compares no other farm types' earnings.")
    S(7, "When the Assembly of Brevan voted in 1832 to widen the right to vote, newspapers of the time credited the speeches of the reformer "
         "Calla Mund. Historian Petra Oyelaran agrees that Mund's speeches were widely read. But she notes that the decisive votes came from "
         "rural members who, according to their own letters, feared that refusing reform would provoke unrest among farm laborers. In "
         "Oyelaran's account, Mund supplied the arguments, but fear supplied the votes.",
      STRUCTURE, "It presents an explanation for an outcome, accepts part of it, and then gives another account of what was decisive.",
      "It describes a reform, denies that Mund's speeches were widely read, and then praises the rural members.|opp",
      "It recounts a vote and then argues that the reform it passed went on to provoke unrest among farm laborers.|rev",
      "It contrasts two reformers of the 1830s and then explains why one of them had the greater influence on the vote.|unsup",
      "Newspapers credited Mund; Oyelaran grants the speeches were read but credits the rural members' fear. The unrest was feared, not caused.")
    S(6, "For decades the bronze figurines found at the hill shrine of Ardeth were taken as evidence of a wealthy local elite, since bronze was "
         "costly. Chemical analysis by Ren Tadesse complicates that view. The figurines contain lead from at least four distant mines, in "
         "proportions that vary from piece to piece, which suggests they were cast from scrap gathered over time rather than from newly bought "
         "metal. Bronze at Ardeth, it seems, may have been less a luxury than a material carefully reused.",
      FUNCTION.format(start="The figurines contain lead"),
      "It reports the finding on which a revised view of the figurines' significance rests.",
      "It explains why bronze was considered a costly metal by the people who worshipped at Ardeth.|unsup",
      "It identifies the mines from which Ardeth's elite bought the new metal for its figurines.|opp",
      "It states the conclusion that the earlier view of the Ardeth figurines was largely correct.|rev",
      "The mixed lead is the evidence for the scrap reading that replaces the wealthy-elite view. It points away from newly bought metal.")
    S(7, _lit("Oskar, a retired ferryman, is crossing the river as a passenger.",
              "He chose a seat at the stern, where he had always stood. The new pilot handled the crossing well enough: a little wide at the "
              "bend, perhaps, a little late cutting the engine. Oskar said nothing. Only when the boat touched the landing so gently that the "
              "passengers did not notice did he let out his breath, and he found, to his surprise, that he was disappointed."),
      STRUCTURE, "It shows a character judging another's work closely and then reacting unexpectedly when the work proves skillful.",
      "It describes a character's fear during a crossing and then his relief when the boat lands without harm.|part",
      "It contrasts a character's great skill as a ferryman with the poor skill of the pilot who replaced him.|ovr",
      "It presents a character's memories of his working life and then explains his decision to retire.|unsup",
      "Oskar notes each small flaw; the perfect landing leaves him disappointed, which surprises even him. The pilot is competent, not poor.")
    S(6, "Most studies of how children learn to read focus on the classroom. Developmental psychologist Amaru Feld instead recorded families at "
         "home and found that children whose parents asked questions while reading aloud, such as 'What do you think happens next?', later "
         "recognized more printed words than children whose parents simply read the text, even when both groups of parents read for the same "
         "amount of time.",
      PURPOSE, "To report a finding that how parents read aloud, not only how long, may matter for children.",
      "To argue that reading at home matters more for children than the teaching they receive in class.|ovr",
      "To explain why most studies of how children learn to read have been carried out in classrooms.|unsup",
      "To show that children who are read to for longer later recognize more of the words they see printed.|opp",
      "Feld held reading time equal and found questioning mattered. The text does not rank home above class, and time was not the variable.")
    S(6, "The city of Lenmoor began painting its bicycle lanes bright green in 2016, hoping that drivers would be less likely to stray into them. "
         "Collisions between cars and cyclists fell by a fifth over the next three years. That decline, though, matched almost exactly the drop "
         "recorded over the same years on streets where the lanes were never painted. Whatever reduced collisions in Lenmoor, the paint seems "
         "not to have been responsible.",
      FUNCTION.format(start="That decline, though"),
      "It introduces a comparison that undercuts the apparent success of a city's policy.",
      "It suggests that painting some lanes green raised collisions on the city's unpainted streets.|unsup",
      "It explains why drivers in Lenmoor tended to stray into bicycle lanes before 2016.|unsup",
      "It confirms that the paint was the main reason collisions in Lenmoor fell by a fifth.|rev",
      "The same drop on unpainted streets means the paint cannot explain the decline, as the last sentence concludes.")
    S(6, "Scholars have often treated the many surviving copies of the medieval herbal known as the Green Book as poor imitations of a lost "
         "original, since no two of them agree. Manuscript historian Esa Lindgren reads the differences another way. The copies made in coastal "
         "monasteries add seaweeds and shore plants; those from mountain houses add alpine herbs. The changes, Lindgren argues, are not errors "
         "but local knowledge, written in by copyists who were also gardeners.",
      PURPOSE, "To present a reading in which differences between the copies reflect deliberate local additions.",
      "To argue that the lost original of the Green Book can be pieced together from its surviving copies.|unsup",
      "To show that coastal monasteries copied manuscripts more carefully than mountain monasteries did.|unsup",
      "To suggest that most copies of the Green Book are careless imitations of a lost original version.|rev",
      "Lindgren recasts the differences as additions by gardener-copyists. The 'poor imitations' view is the one she rejects.")
    return e.items


def cross() -> list[dict]:
    e = Entries("RW-CAS-03", "RW-CAS3", 7403, start=START)

    def X(d: int, t1: str, t2: str, stem: str, ok: str, w1: str, w2: str, w3: str, expl: str) -> None:
        e.add(d, stem, ok, [_w(w) for w in (w1, w2, w3)], expl, stimulus=f"Text 1\n{t1}\n\nText 2\n{t2}")

    X(7, "Historian Lisbet Arno argues that the coffeehouses of eighteenth-century Marrowgate fostered open political debate. Patrons of every "
         "rank shared long tables, and the newsletters left on them carried arguments from all sides.",
      "Surviving account books from Marrowgate's coffeehouses show that most houses served a narrow clientele: shipping clerks at one, lawyers "
         "at another, clergy at a third. Kofi Ambler notes that patrons could read opposing newsletters, but they discussed them almost entirely "
         "with people of their own trade, who largely shared their views.",
      RESPOND.format(who="Ambler", claim="Arno's claim about the coffeehouses"),
      "By arguing that patrons met opposing arguments but mostly debated them with like-minded people.",
      "By agreeing that patrons of every rank sat together while doubting that newsletters reached them.|rev",
      "By claiming that the newsletters in the coffeehouses presented the arguments of only one side.|opp",
      "By suggesting that lawyers were the most politically active of all the coffeehouse patrons.|unsup",
      "Ambler grants that patrons read opposing newsletters but says each house held one trade, so the debate stayed among the like-minded.")
    X(6, "Office designers often promote standing desks as a way to sharpen concentration, pointing to surveys in which workers who use them "
         "report fewer lapses of attention than workers who sit.",
      "Psychologist Hana Okafor randomly assigned office workers to standing or seated desks for twelve weeks and gave all of them the same "
         "attention tests. Scores did not differ between the groups. Okafor suggests that the survey results may reflect who chooses standing "
         "desks in the first place: workers who already feel energetic.",
      RELATION, "Text 2 reports an experiment suggesting that Text 1's evidence may reflect who adopts the desks.",
      "Text 2 confirms the survey results described in Text 1 by testing a larger group of office workers.|opp",
      "Text 2 argues that seated desks improve concentration more than the standing desks in Text 1 do.|ovr",
      "Text 2 explains why the workers surveyed in Text 1 were asked to report their lapses of attention.|unsup",
      "Random assignment removed the difference the surveys found, so Okafor attributes it to who picks the desks. She finds no advantage either way.")
    X(6, "Urban historian Delia Strom argues that the elevated railways built in Castrell in the 1880s drained life from the streets beneath "
         "them. Shops below the tracks lost customers to the noise and shadow, and many closed within a decade.",
      "Geographer Ike Maduka agrees that shops directly beneath Castrell's elevated railways suffered, but he notes that the stations drew "
         "crowds that turned the blocks around them into the city's busiest shopping districts. For Maduka, the railways rearranged commerce "
         "more than they reduced it.",
      SHARED, "Businesses directly beneath the elevated tracks were harmed by the railways.",
      "The elevated railways reduced the total amount of commerce in Castrell.|unsup",
      "The blocks around the stations became the city's busiest shopping areas.|part",
      "The noise of the railways was the main reason shoppers avoided the city.|ovr",
      "Both say the shops under the tracks suffered. Maduka denies that commerce shrank overall, and only he describes the station districts.")
    X(7, "Paleontologist Jorun Vasse argues that the long neck of the sauropod Cerathon evolved for reaching high branches. Its neck vertebrae "
         "are joined in a way that allowed the neck to be raised almost vertically.",
      "Sauropod necks were costly to hold upright, since the heart had to pump blood several meters uphill. Biomechanist Lior Achterberg notes "
         "that Cerathon fossils come mostly from former wetlands thick with low ferns, and proposes that the neck let the animal sweep across a "
         "wide area of ground plants while its heavy body stayed still. That the neck could be raised, Achterberg says, does not show that it "
         "usually was.",
      RESPOND.format(who="Achterberg", claim="Vasse's argument"),
      "By arguing that a neck's ability to be raised does not show it was mostly held that way.",
      "By disputing Vasse's account of how the neck vertebrae of Cerathon were joined together.|opp",
      "By claiming that Cerathon could not have raised its neck high enough to reach any branches.|ovr",
      "By agreeing that Cerathon fed on high branches in places other than the former wetlands.|unsup",
      "Achterberg accepts that the neck could be raised but argues that capacity is not habit; he does not deny the anatomy.")
    X(6, "The Tessin Fund, which pays residents of the Orlo region a fixed monthly sum with no conditions attached, was predicted by its critics "
         "to reduce employment. After two years, Orlo's employment rate had not changed, and supporters declared the critics wrong.",
      "Economist Mariam Coyle points out that Orlo's employment rate held steady during a period in which rates in similar regions without the "
         "payments rose by three points. In her view, the Tessin Fund may well have reduced employment relative to what would otherwise have "
         "happened.",
      RELATION, "Text 2 offers a comparison suggesting that the conclusion drawn in Text 1 may be premature.",
      "Text 2 provides further evidence that the Tessin Fund had no effect on Orlo's employment.|opp",
      "Text 2 argues that the payments raised employment in regions near Orlo by three points.|unsup",
      "Text 2 questions whether Orlo's employment rate was measured accurately by the critics.|unsup",
      "Similar regions gained three points while Orlo stayed flat, so 'no change' may hide a relative loss. The regions without payments rose; "
      "the payments did not raise them.")
    X(7, "Literary scholar Ines Halloran reads the unfinished final chapter of Tomas Erkel's novel The Lantern Year as an accident of his early "
         "death. His notebooks, she observes, contain outlines for three further scenes.",
      "Erkel lived for eleven years after he set The Lantern Year aside, publishing two more novels in that time. Critic Bao Ferrante suggests "
         "that the outlines in his notebooks show Erkel trying out endings and rejecting them: each is crossed out, and the last notebook entry "
         "about the book reads simply, 'Leave it open.'",
      RESPOND.format(who="Ferrante", claim="Halloran's reading of the final chapter"),
      "By suggesting that Halloran's evidence points instead to a deliberate choice not to finish.",
      "By agreeing that Erkel died before he could write the three scenes outlined in his notebooks.|opp",
      "By arguing that Erkel also left his two later novels unfinished at the time of his death.|unsup",
      "By claiming that Erkel's notebooks contain no outlines at all for any further scenes.|unsup",
      "Ferrante uses the same notebooks: the outlines are crossed out and end with 'Leave it open,' and Erkel lived on for years.")
    X(6, "Ecologist Pia Thorsen argues that the beaver's return to the Hallam river system has improved conditions for trout. Beaver dams "
         "create deep, cool pools in which young trout survive the summer heat.",
      "Hydrologist Ude Bramwell agrees that beaver ponds can shelter young trout in summer. But on the slow lower Hallam, he found, the dams "
         "trapped silt that buried the clean gravel beds where trout lay their eggs, and spawning there declined.",
      SHARED, "Beaver ponds can help young trout survive warm summer conditions.",
      "The beaver's return has improved trout habitat throughout the river.|part",
      "Silt trapped by beaver dams is the main threat to trout upstream.|unsup",
      "Beavers should be removed from the slower parts of the Hallam.|unsup",
      "Bramwell explicitly grants Thorsen's point about summer pools. He disputes that the change helps trout everywhere.")
    X(6, "Many economists explain the rise of large supermarkets by economies of scale: a bigger store can buy in bulk and pass the savings on "
         "to shoppers.",
      "Business historian Ngozi Arkwright studied the spread of supermarkets in the province of Lessel in the 1950s. Prices at the new "
         "supermarkets, she found, were no lower than at the small grocers they replaced. What the supermarkets offered was a single trip: "
         "their spread closely followed the rise in households where both adults worked.",
      RESPOND.format(who="Arkwright", claim="the explanation presented"),
      "By suggesting that in Lessel, convenience rather than lower prices explains the supermarkets' success.",
      "By arguing that the small grocers of Lessel charged higher prices than the new supermarkets did.|opp",
      "By agreeing that Lessel's supermarkets bought goods in larger quantities than small grocers did.|unsup",
      "By claiming that households with two working adults in Lessel preferred to shop at small grocers.|rev",
      "Prices were no lower, so savings cannot explain the success; one-stop shopping for busy households can.")
    X(7, "Astronomer Kira Delavan proposes that the faint ring around the dwarf planet Ithra formed when a small moon was torn apart by Ithra's "
         "gravity. Her models show that a moon orbiting where the ring now lies would have been pulled to pieces.",
      "Planetary scientist Emre Holt points out that Delavan's models assume the moon was a loose pile of rubble. A moon of solid ice, which "
         "Holt considers more likely this far from the Sun, could have orbited at the ring's distance without breaking apart. Holt suggests "
         "that the ring is instead debris thrown up by impacts on Ithra's surface.",
      RELATION, "Text 2 questions an assumption in Text 1's proposal and offers another origin for the ring.",
      "Text 2 provides new data supporting Text 1's claim that a moon was torn apart near Ithra.|opp",
      "Text 2 accepts Text 1's account of the ring's origin but disputes when the ring formed.|unsup",
      "Text 2 argues that Ithra has no ring at all, contrary to the observations reported in Text 1.|unsup",
      "Holt challenges the rubble-pile assumption in Delavan's models and proposes impact debris instead.")
    X(6, "Musicologist Frida Okon argues that the folk songs collected in the Ballad Book of Strell (1871) preserve village singing as it "
         "actually was. The collector, she notes, transcribed each song from a named singer and recorded the date.",
      "The collector's own transcriptions survive in manuscript, and Hollis Varde found that they differ from the printed book: in print, "
         "irregular verses were made regular and dialect words were replaced with standard ones. The field notes may be faithful, Varde "
         "concludes, but the book that readers knew was not.",
      RESPOND.format(who="Varde", claim="Okon's argument"),
      "By arguing that the printed songs were altered from the collector's own transcriptions.",
      "By claiming that the collector failed to record the names of the singers he heard.|opp",
      "By agreeing that the printed book reproduces the singers' dialect words faithfully.|rev",
      "By suggesting that the village singers themselves had changed the songs over time.|unsup",
      "Varde grants the field notes may be accurate but shows the printed book regularized and standardized them.")
    X(7, "Sociologist Arlo Penhallow found that residents of new housing estates in Harnley joined fewer clubs and associations than residents "
         "of older neighborhoods. He attributes the gap to the estates' lack of shared spaces such as halls and squares.",
      "Kezia Morland agrees that residents of Harnley's new estates joined fewer associations, but notes that they were also far more likely "
         "to have moved there recently. In older neighborhoods, she found, newcomers joined associations at about the same low rate as estate "
         "residents.",
      RESPOND.format(who="Morland", claim="Penhallow's explanation"),
      "By arguing that a trait of the residents, not the estates' layout, may explain the gap.",
      "By disputing that residents of the new estates joined fewer associations than other residents.|opp",
      "By agreeing that halls and squares encourage newcomers to join clubs and associations.|unsup",
      "By suggesting that older neighborhoods have fewer shared spaces than the new estates have.|unsup",
      "Newcomers join little wherever they live, so recency of arrival, a trait of the residents, could explain the gap without the design.")
    X(6, "Critics have generally praised the painter Ola Renvik's late harbor scenes for their spontaneity. The loose brushwork, they argue, "
         "records quick impressions set down on the spot.",
      "X-ray images of Renvik's harbor scenes reveal careful underdrawings, sometimes revised several times, beneath the apparently loose "
         "strokes. Conservator Daan Mirelle concludes that the spontaneity was a finished effect, achieved slowly in the studio.",
      RELATION, "Text 2 gives physical evidence that the quality Text 1 praises was achieved deliberately.",
      "Text 2 argues that the critics in Text 1 overrated Renvik's harbor scenes as works of art.|unsup",
      "Text 2 agrees with Text 1 that Renvik painted his harbor scenes quickly and on the spot.|opp",
      "Text 2 shows that Renvik's underdrawings were made by assistants rather than by Renvik.|unsup",
      "The X-rays show slow, revised work under the loose surface, so the spontaneity was crafted. Mirelle does not judge the paintings' worth.")
    return e.items


def central() -> list[dict]:
    e = Entries("RW-IAI-01", "RW-IAI1", 7404, start=START)

    def C(d: int, stim: str, ok: str, w1: str, w2: str, w3: str, expl: str, stem: str = MAIN) -> None:
        e.add(d, stem, ok, [_w(w) for w in (w1, w2, w3)], expl, stimulus=stim)

    C(6, "Grasslands are often assumed to store less carbon than forests, since trees hold so much carbon in their wood. Soil scientist Imani "
         "Torvald measured carbon both above and below ground at paired grassland and forest sites in the Halse basin. Above ground, the forests "
         "held far more. But the grasslands' dense, deep roots had built up so much carbon in the soil that, in total, the two kinds of site "
         "stored similar amounts, and in drought years the grassland carbon proved more secure, because the forests lost stored carbon to fire.",
      "Torvald's work suggests that Halse grasslands hold about as much carbon as forests, mostly in soil.",
      "Torvald found that grasslands store more carbon than forests in every region where both kinds grow.|ovr",
      "Torvald argues that the forests of the Halse basin should be replaced by grasslands to store carbon.|unsup",
      "Torvald found that drought makes grasslands lose more stored carbon to fire than forests lose.|rev",
      "The totals were similar because grassland carbon sits in the soil. The study covers one basin, and the forests, not grasslands, lost carbon to fire.")
    C(6, _lit("Yusra has taken over her late aunt's bookshop.",
              "Yusra had meant to modernize the place at once: new shelves, a proper till, a catalog on the computer instead of in her aunt's "
              "crabbed handwriting. But every morning some regular came in asking for 'whatever Odile would have picked for me,' and every "
              "morning Yusra found herself searching the card index for the old woman's notes. By spring the new shelves were still in their "
              "boxes, and she had learned to read the handwriting."),
      "Yusra's plans to change the shop give way as she takes up her aunt's way of serving customers.",
      "Yusra resents the customers who prefer her aunt's choices of books to her own suggestions.|unsup",
      "Yusra modernizes the shop despite the objections of her aunt's most loyal regular customers.|opp",
      "Yusra struggles with her aunt's handwriting and finally abandons the old card index.|rev",
      "The shelves stay boxed while she learns her aunt's handwriting to serve the regulars: the old ways win out. Nothing shows resentment.")
    C(6, "For much of the twentieth century, historians described the peasants of the Carpel uplands as tied to their villages, rarely "
         "traveling more than a day's walk from home. Parish registers analyzed by Marisol Kenning tell a different story. Nearly a third of the "
         "marriages recorded between 1700 and 1780 joined partners born more than forty kilometers apart, and many baptisms list godparents "
         "from distant market towns. Kenning argues that the upland villages belonged to wide networks of kinship and trade that the older "
         "picture leaves out.",
      "Parish records suggest upland villagers had much wider ties to distant places than once thought.",
      "Most upland villagers in the 1700s married partners who had been born in distant market towns.|ovr",
      "Upland villagers traveled more widely after 1780 than they had earlier in the eighteenth century.|unsup",
      "Parish registers are a less reliable source than the accounts that earlier historians relied on.|unsup",
      "Kenning uses marriages and godparents to overturn the picture of isolated villages. A third is not 'most'.")
    C(7, "Fireflies of the species Lampyra veski flash in synchrony, thousands blinking at once. Biologists assumed that each insect simply "
         "copies its nearest neighbors. But when Takumi Ressler placed single fireflies in a dark tent and showed them a flashing light, the "
         "insects synchronized only when the light flashed at a rhythm close to their own; when it was much faster or slower, they ignored it. "
         "Ressler concludes that synchrony emerges only because each insect already keeps a similar internal rhythm, which its neighbors merely "
         "nudge into line.",
      "Ressler's work suggests the fireflies' synchrony rests on similar inner rhythms, not copying alone.",
      "Ressler found that fireflies kept alone in the dark stop flashing at their usual natural rhythm.|unsup",
      "Ressler's work shows that fireflies do not respond to the flashes of the fireflies near them at all.|ovr",
      "Ressler's experiment shows that fireflies will synchronize with any flashing light placed near them.|opp",
      "Fireflies followed only lights near their own rhythm, so neighbors nudge an existing rhythm. They do respond to flashes, so 'not at all' overreaches.")
    C(6, "When the town of Brisa replaced its parking meters with a phone app, officials expected revenue to rise, since drivers could no "
         "longer avoid paying for lack of coins. Revenue instead fell. Surveys suggested why: many older drivers, unwilling to use the app, "
         "simply stopped driving downtown, and the shops they had visited reported fewer customers. Planner Udo Martel argues that the switch "
         "saved money on meter repairs but at a cost the town had not counted.",
      "Brisa's switch to a parking app brought costs that outweighed what officials hoped to gain.",
      "Brisa's drivers paid for parking more often once the app replaced the town's parking meters.|unsup",
      "Shops in downtown Brisa closed as a direct result of the town's switch to a parking app.|ovr",
      "Brisa's older drivers had long complained to officials about the town's broken parking meters.|unsup",
      "Revenue fell and shops lost customers, costs the town had not counted against its repair savings. Shops lost customers; none are said to have closed.")
    C(6, "The playwright Mattea Corr is remembered for her comedies, and her one tragedy, Ash Road, is usually dismissed as a misstep. Theater "
         "historian Ravi Hollen points out that Ash Road ran for more performances in its first season than any of her comedies, and that her "
         "letters call it the play she was proudest of. Its later neglect, he suggests, owes less to its quality than to the fact that it was "
         "never reprinted after the publisher who held its rights went bankrupt.",
      "Hollen suggests Ash Road's poor reputation owes more to an accident of publishing than to its merits.",
      "Hollen argues that Ash Road is a better play than any of the comedies for which Corr is known.|ovr",
      "Hollen claims that Corr wrote Ash Road to answer the critics who had dismissed her comedies.|unsup",
      "Hollen shows that Corr's comedies were far less popular in their own time than critics now believe.|unsup",
      "Hollen ties the play's neglect to its going out of print, not its quality. Its first-season run and Corr's pride do not make it the better play.")
    C(6, "Coral reefs are usually thought to be harmed by sediment washing in from rivers, which clouds the water and smothers corals. Off the "
         "coast of Velloran, however, marine scientist Abeni Ostrova found that reefs near river mouths survived a 2021 heat wave far better "
         "than reefs in clear offshore water. The cloudy water, she suggests, shaded the corals from the intense sunlight that, combined with "
         "heat, causes bleaching. Ostrova does not dismiss the harm sediment does, but argues that in a warming climate it may also give reefs "
         "some protection.",
      "Ostrova's findings suggest that sediment, though harmful, may help some reefs endure heat.",
      "Ostrova's findings show that sediment carried by rivers does no real harm to coral reefs.|opp",
      "Ostrova found that reefs in clear offshore water bleached because sediment reached them.|rev",
      "Ostrova argues that rivers near Velloran should be allowed to carry more sediment to reefs.|unsup",
      "Ostrova keeps both points: sediment harms reefs, yet its shade helped nearshore reefs survive the heat wave.")
    C(5, _lit("Hollis is visiting the orchard his family once owned.",
              "The new owners had kept the trees but changed everything else: the barn was a cafe now, and the packing shed sold candles. "
              "Hollis walked the rows anyway. At the end of the third row he found the old pear tree his father had grafted, its branches "
              "propped on the same forked poles, and he stood under it longer than he had meant to, until a child asked him politely whether "
              "he was waiting for the tour."),
      "Amid many changes, Hollis finds a reminder of his family's past that holds him.",
      "Hollis is angry that the new owners have turned the old barn into a cafe.|unsup",
      "Hollis decides to join a guided tour of the orchard that his father once owned.|unsup",
      "Hollis learns that the new owners have cut down most of the old fruit trees.|opp",
      "Most has changed, but the pear tree his father grafted holds him longer than he meant. The trees were kept, and the child's question shows he is not on the tour.")
    C(6, "Economists studying the fishing towns of the Cardle coast found that when fish prices rose, fishers did not always work more. Many "
         "instead worked fewer days, reaching their usual weekly income sooner and spending the extra time ashore. Economist Ilse Danner notes "
         "that this pattern held mostly among older fishers who owned their boats outright; younger fishers with loans to repay worked more "
         "when prices rose. Danner argues that how workers respond to higher pay depends on their obligations as much as on the pay itself.",
      "Danner argues that fishers' responses to higher prices varied with their financial obligations.",
      "Danner shows that Cardle fishers worked fewer days every time that fish prices went up.|ovr",
      "Danner found that younger fishers earned more each week than older fishers who owned boats.|unsup",
      "Danner argues that fishers who own their boats outright should be offered loans by their towns.|unsup",
      "Older owners worked less and indebted younger fishers worked more when prices rose: obligations shape the response.")
    C(6, "Bats were long thought to navigate in the dark almost entirely by echolocation. But a study by Femi Larkspur found that Ardena fruit "
         "bats released far from their roosts flew home in straight lines even when their echolocation was blocked. Bats whose view of the "
         "sunset had been hidden on the evening of their release, however, often flew off course. Larkspur concludes that these bats use the "
         "position of the setting sun to set their direction for the night.",
      "Larkspur's study suggests that a visual cue at dusk helps some bats find their way back home.",
      "Larkspur's study shows that fruit bats lose the ability to echolocate when far from their roosts.|unsup",
      "Larkspur found that Ardena fruit bats navigate by the stars rather than by the setting sun.|unsup",
      "Larkspur concludes that echolocation plays no part in how any species of bat finds its way.|ovr",
      "Bats that could not see the sunset got lost, so the setting sun guides them. The study says nothing about all bats.")
    C(7, "The medieval Abbey of Saint Caro kept detailed rent rolls, and historians have used them to argue that the abbey's tenants grew "
         "poorer during the 1300s, since rents paid in grain fell sharply. Economic historian Bruna Telles points out that over the same decades "
         "the abbey converted many rents from grain to coin, and that the coin payments rose. Counting both, she finds that total rents changed "
         "little. The apparent decline, Telles argues, reflects a change in how rent was paid, not in what tenants could afford.",
      "Telles argues that a supposed fall in tenants' means is better explained by a change in how rent was paid.",
      "Telles shows that the abbey's tenants grew steadily richer during the course of the fourteenth century.|ovr",
      "Telles argues that the abbey's rent rolls from the 1300s were kept carelessly and are inaccurate throughout.|unsup",
      "Telles found that grain rents rose in the 1300s while the rents paid in coin fell sharply.|rev",
      "Grain rents fell because they became coin rents; totals held steady. 'Changed little' does not mean tenants grew richer.")
    C(6, "Many people believe that cities are bad for wild bees, but surveys by entomologist Odalys Quist in the city of Kerrow counted more "
         "bee species in residential gardens than in the farmland surrounding the city. Quist cautions that species counts are not the whole "
         "story: many of the city's bees were common generalists, and several rare species found on the farmland's wildflower margins were "
         "absent from the city entirely.",
      "Kerrow's gardens host many kinds of bees but lack some rare species that farmland supports.",
      "Cities are better habitats for wild bees than the farmland that surrounds them, Quist found.|ovr",
      "Rare bee species in Kerrow are being driven out of the city by common generalist species.|unsup",
      "Quist counted fewer bee species in Kerrow's gardens than on the farmland around the city.|opp",
      "More species in gardens, but rare farmland species missing: Quist's caution keeps the city from being judged simply better.")
    return e.items


def evidence() -> list[dict]:
    e = Entries("RW-IAI-02", "RW-IAI2", 7405, start=START)

    def F(d: int, stim: str, who: str, what: str, ok: str, w1: str, w2: str, w3: str, expl: str, weaken: bool = False) -> None:
        stem = (WEAKEN if weaken else SUPPORT).format(who=who, what=what)
        e.add(d, stem, ok, [_w(w) for w in (w1, w2, w3)], expl, stimulus=stim)

    F(7, "Ethnobotanist Arash Kollen hypothesizes that farmers in the Ombre highlands plant a bitter variety of kelu root, which must be soaked "
         "for days before it can be eaten, mainly because the bitter roots are less often stolen from fields, not because the bitter variety "
         "yields more.",
      "Kollen", "hypothesis",
      "Where fields are fenced and guarded, farmers grow mostly sweet kelu, though bitter kelu yields as much.",
      "In most highland fields, bitter kelu produces a larger harvest per hectare than sweet kelu produces.|opp",
      "Sweet kelu takes far less time to prepare for eating than bitter kelu, which must first be soaked.|det",
      "Thieves in the Ombre highlands steal sweet kelu more often than they steal beans or any other field crops.|irr",
      "Where theft is prevented, farmers drop bitter kelu even at equal yield, so theft, not yield, drives the choice. The beans comparison says "
      "nothing about bitter kelu.")
    F(6, "Geologist Sabri Okoro claims that the boulders scattered across the Lindale plain were carried there by glaciers rather than by an "
         "ancient flood.",
      "Okoro", "claim",
      "The boulders are rounded and sorted by size, a pattern that fast water creates but ice does not.",
      "Scratches on the bedrock beneath the boulders run in the direction a glacier would have moved across it.|opp",
      "The boulders are made of a granite found only in mountains two hundred kilometers north of the plain.|irr",
      "Other plains in the same region are also scattered with large boulders of uncertain origin.|scope",
      "Size sorting and rounding are signs of water, not ice. A distant source fits either a glacier or a flood.", weaken=True)
    F(5, "Psychologist Lene Okwu claims that people remember a list of tasks better when they imagine carrying out each task in a specific "
         "place than when they simply repeat the list to themselves.",
      "Okwu", "claim",
      "People who pictured each errand at a particular shop recalled more of them a day later than people who repeated the list.",
      "People who repeated a list aloud recalled it better a day later than people who had only written the list down.|irr",
      "People recalled short lists of tasks better than long lists, whichever method they had used to learn them.|scope",
      "People who imagined a place for each task recalled about as many tasks a day later as people who repeated the list.|opp",
      "Only the first finding compares imagined places against repetition and favors places.")
    F(7, "Historian Okello Brandvold argues that the decline of the salt trade in the river port of Domsk after 1640 resulted from the silting of "
         "the river, which kept larger boats from reaching the port, rather than from the new salt tax imposed in 1638.",
      "Brandvold", "argument",
      "Domsk's trade in timber and grain, untouched by the salt tax, fell as steeply and at the same time as its salt trade.",
      "Domsk's merchants complained bitterly about the 1638 salt tax in letters sent to the provincial governor.|opp",
      "Salt prices across the whole province rose sharply during the decade after the salt tax of 1638 was imposed.|irr",
      "Records from Domsk show that the larger boats carried more salt on each voyage than the smaller boats did.|irr",
      "Untaxed goods fell just as far, which the tax cannot explain but silting, which affects all cargo, can.")
    F(6, "Ecologist Mina Pruett hypothesizes that the decline of hedgehogs in the town of Fennick is due mainly to the spread of garden "
         "fences, which block the long nightly walks that hedgehogs make between gardens in search of food.",
      "Pruett", "hypothesis",
      "Hedgehogs declined as sharply in parts of Fennick where fences have holes cut for them as in other parts.",
      "Hedgehogs fitted with trackers walked shorter distances each night in gardens enclosed by solid fences.|opp",
      "Fennick has more gardens per hectare than most of the towns that surround it in the same county.|irr",
      "Hedgehogs in Fennick eat mostly beetles and worms that they find in the lawns of private gardens.|irr",
      "If fences were the cause, opening them should have slowed the decline. It did not.", weaken=True)
    F(7, "Literary scholar Pavel Ostrom argues that the anonymous novel The Weaver's Daughter (1847) was written by someone who had worked in a "
         "textile mill, pointing to its unusually precise descriptions of looms.",
      "Ostrom", "argument",
      "The novel uses a mill hands' name for a loom fault, 'the drop,' found in no printed source of the time.",
      "Reviewers in 1847 praised the novel for its vivid scenes of daily life in a northern mill town.|irr",
      "Several other novels of the 1840s, by authors who never worked in mills, describe looms just as precisely.|opp",
      "The novel's heroine leaves the mill in its second chapter and never returns to work there.|irr",
      "Spoken mill slang found in no printed source suggests knowledge from inside a mill. Other novels' precision would show it could come from reading.")
    F(6, "Economist Tobias Rendell claims that the 2019 opening of a high-speed rail line raised house prices in the town of Callow by making "
         "it practical to commute to the capital.",
      "Rendell", "claim",
      "Prices rose by the same amount in nearby towns of similar size that the new rail line does not serve.",
      "Ticket sales show that hundreds of Callow residents travel to the capital by train every weekday.|opp",
      "House prices in the capital itself rose more slowly in 2019 than in each of the five years before.|irr",
      "The new rail line also stops at two smaller towns on its way between Callow and the capital.|irr",
      "An equal rise in towns without the line suggests something other than the line raised prices.", weaken=True)
    F(6, "Plant biologist Anouk Ferris hypothesizes that the sundews of the Quarne bog catch more insects on sunny days because the sticky "
         "droplets on their leaves glisten in sunlight, attracting insects that mistake them for nectar.",
      "Ferris", "hypothesis",
      "On sunny days, sundews with shaded droplets caught fewer insects than others, though as many insects flew by.",
      "Sundews caught more insects in summer than in spring, a season when fewer insects of any kind are active.|irr",
      "Most of the insects caught on the sundews belonged to species that never feed on nectar at any stage.|opp",
      "Sundews in sunny parts of the Quarne bog grow larger leaves than sundews in shaded parts do.|irr",
      "Shading only the droplets cut catches with insect numbers held equal, isolating the glisten. Non-nectar feeders would not be fooled by fake nectar.")
    F(6, "Sociologist Fen Arbuckle argues that the rise in volunteering in the city of Harlow after 2015 was caused by a city program that "
         "publicized volunteer opportunities online.",
      "Arbuckle", "argument",
      "Volunteering rose as much among residents who never saw the program's website as among those who did.",
      "Most volunteers in Harlow said they first heard of their current roles through the program's website.|opp",
      "Volunteering in Harlow also rose among residents over the age of 65 during the same period.|irr",
      "Harlow's program cost less to run each year than similar programs did in other cities of its size.|irr",
      "If the program caused the rise, people who never saw it should have volunteered less. They did not.", weaken=True)
    F(6, "Archaeologist Hessa Tiernan argues that the people who built the stone circle at Dunvarr aligned it with the sunrise at midwinter "
         "rather than at midsummer.",
      "Tiernan", "argument",
      "The circle's only gap between stones faces the point where the sun rises on the shortest day.",
      "Pottery found at Dunvarr dates from the same centuries in which the stone circle itself was raised.|irr",
      "Animal bones found inside the circle come mostly from pigs that were killed in late summer.|opp",
      "Most other stone circles in the region face the point where the sun rises at midsummer.|scope",
      "A gap aimed at the midwinter sunrise directly supports the alignment. Late-summer feasting points away from midwinter.")
    F(7, "Linguist Rodrigo Esslin claims that children in bilingual households in the city of Velsmark mix their two languages within sentences "
         "because they lack the vocabulary to express themselves fully in either language.",
      "Esslin", "claim",
      "Children who mixed languages most often scored as high on vocabulary tests in each language as rare mixers.",
      "Children mixed languages most often when talking about topics they had met in only one of their languages.|opp",
      "Children in Velsmark learn to read in only one of their two languages during their first years at school.|irr",
      "The children's vocabulary in each language grew steadily from about the age of three to the age of eight.|irr",
      "If gaps in vocabulary caused mixing, frequent mixers should know fewer words. They know as many.", weaken=True)
    F(6, "Food scientist Eitan Sorell hypothesizes that the bread of the Valtine region stays fresh longer than other breads because of the "
         "sourdough cultures used to make it, not because of the region's dry climate.",
      "Sorell", "hypothesis",
      "Bread made with Valtine cultures in a humid coastal city stayed fresh as long as bread baked in Valtine.",
      "Bread baked in Valtine with commercial yeast stayed fresh about as long as Valtine sourdough bread did.|opp",
      "The climate of Valtine is drier than that of any other bread-making region in the whole country.|irr",
      "Bakers in Valtine have kept and used the very same sourdough cultures for more than two hundred years.|irr",
      "Keeping the cultures and changing the climate left freshness unchanged, which points to the cultures.")
    return e.items


def quantitative() -> list[dict]:
    e = Entries("RW-IAI-03", "RW-IAI3", 7406, start=START)

    def Q(d: int, intro: str, rows: list[list[str]], stem: str, ok: str, w1: str, w2: str, w3: str, expl: str) -> None:
        e.add(d, stem, ok, [_w(w) for w in (w1, w2, w3)], expl, stimulus=intro + "\n\n" + table(rows))

    # 1. retreat relative to length: weaken
    gl = {"Halt": ("north", 8.0, 400), "Brisk": ("south", 12.0, 480), "Orin": ("north", 5.0, 150), "Vael": ("south", 4.0, 360)}
    pct = {k: v[2] / (v[1] * 1000) * 100 for k, v in gl.items()}
    assert pct["Brisk"] < pct["Halt"] and gl["Brisk"][0] == "south" and gl["Halt"][0] == "north"
    assert gl["Brisk"][2] > gl["Halt"][2]
    assert max(pct, key=pct.get) == "Vael" and min(pct, key=pct.get) == "Orin"
    Q(7, "Glaciologist Tarek Lund claims that, relative to their length, north-facing glaciers in the Skarn range retreated less between 2000 "
         "and 2020 than south-facing glaciers did. The table shows data for four Skarn glaciers.",
      [["Glacier", "Faces", "Length in 2000 (km)", "Retreat, 2000-2020 (m)"]] + [[k, v[0], f"{v[1]:.1f}", str(v[2])] for k, v in gl.items()],
      T_WEAKEN.format(who="Lund", what="claim"),
      "Brisk, which faces south, lost a smaller share of its length than Halt, which faces north.",
      "Brisk, which faces south, retreated more meters than Halt, which faces north, retreated.|data",
      "Vael, which faces south, lost a larger share of its length than any other of the glaciers.|opp",
      "Orin, which faces north, lost the smallest share of its length of all four of the glaciers.|opp",
      "Brisk lost 480 m of 12 km (4 percent) and Halt 400 m of 8 km (5 percent): a south-facing glacier lost the smaller share. Meters alone ignore length.")

    # 2. cover crop helps only without plowing: support
    crop = {("Plowed", "No"): 4.1, ("Plowed", "Yes"): 4.0, ("No-till", "No"): 4.2, ("No-till", "Yes"): 5.0}
    assert round(crop[("No-till", "Yes")] - crop[("No-till", "No")], 1) == 0.8
    assert crop[("Plowed", "Yes")] <= crop[("Plowed", "No")]
    assert max(crop, key=crop.get) == ("No-till", "Yes") and crop[("No-till", "No")] > crop[("Plowed", "No")]
    Q(6, "Agronomist Delphine Arouca hypothesizes that planting a winter cover crop raises maize yields only on fields that are not plowed. "
         "She compared four kinds of test plot over three seasons.",
      [["Tillage", "Winter cover crop", "Average maize yield (tonnes per hectare)"]] + [[k[0], k[1], f"{v:.1f}"] for k, v in crop.items()],
      T_SUPPORT.format(who="Arouca", what="hypothesis"),
      "With no-till, the cover crop raised yield by 0.8 tonnes; on plowed plots it did not raise yield.",
      "No-till plots with a winter cover crop had the highest average yield of the four kinds of test plot.|data",
      "No-till plots without a cover crop yielded more on average than plowed plots without one.|data",
      "Plowed plots with a cover crop yielded more on average than plowed plots without a cover crop.|misread",
      "'Only' needs both halves: a gain under no-till (4.2 to 5.0) and none when plowed (4.1 to 4.0). The highest yield alone does not show the "
      "plowed plots got no benefit.")

    # 3. small park with water vs large park without: support
    parks = {"Fenn": (4, "Yes", 31), "Gallow": (25, "No", 29), "Hesk": (6, "No", 14), "Imber": (30, "Yes", 33)}
    assert parks["Fenn"][2] > parks["Gallow"][2] and parks["Fenn"][0] < parks["Gallow"][0]
    assert max(parks, key=lambda k: parks[k][2]) == "Imber" and min(parks, key=lambda k: parks[k][2]) == "Hesk"
    assert parks["Gallow"][2] < parks["Imber"][2]
    Q(6, "Ecologist Rosalind Mbeki claims that a small park can support as many bird species as a large one, provided that the small park "
         "contains open water. The table shows survey results from four parks in the city of Ardley.",
      [["Park", "Area (hectares)", "Pond or stream", "Bird species recorded"]] + [[k, str(v[0]), v[1], str(v[2])] for k, v in parks.items()],
      T_SUPPORT.format(who="Mbeki", what="claim"),
      "Fenn, a 4-hectare park with water, had more bird species than Gallow, a 25-hectare park without it.",
      "Imber, the largest of the four parks, had more bird species recorded than any other park in the survey.|data",
      "Hesk, a small park without any pond or stream, had the fewest bird species of the four parks.|data",
      "Gallow had fewer bird species than Imber, a park of similar size that has a pond or stream.|data",
      "The claim is about small parks with water matching large ones. Only the Fenn-Gallow comparison sets a small park with water against a large one.")

    # 4. more hours, more gain: weaken
    hours = {10: 4, 20: 9, 30: 8, 40: 3}
    assert hours[40] < hours[20] and hours[20] > hours[10] and hours[30] > hours[10]
    assert not hours[10] < min(v for k, v in hours.items() if k != 10)
    Q(6, "Education researcher Colm Adeyemi claims that in the Brightway tutoring program, the more hours students spent in the program, the "
         "more their reading scores improved. The table shows the average gain for four groups of students.",
      [["Hours in program", "Average gain in reading score (points)"]] + [[str(k), str(v)] for k, v in hours.items()],
      T_WEAKEN.format(who="Adeyemi", what="claim"),
      "Students who spent 40 hours gained fewer points on average than students who spent 20 hours.",
      "Students who spent 20 hours gained more points on average than students who spent 10 hours.|opp",
      "Students who spent 30 hours gained more points on average than students who spent 10 hours.|opp",
      "Students who spent 10 hours gained fewer points on average than any of the other three groups.|misread",
      "More hours (40) with a smaller gain than fewer hours (20) runs against the claim. The 10-hour group (4) beat the 40-hour group (3).")

    # 5. withdrawals up about 70 percent: complete
    lake = {2020: (610, 42, "+0.3"), 2021: (640, 71, "-0.5")}
    assert lake[2021][0] > lake[2020][0]
    assert round((lake[2021][1] - lake[2020][1]) / lake[2020][1] * 100) == 69
    assert lake[2021][1] < 2 * lake[2020][1] - 5
    Q(7, "Hydrologist Bela Novak noted that although more rain fell on the Lake Ardis basin in 2021 than in 2020, the lake's level fell in "
         "2021, a change she attributed to _______",
      [["Year", "Rainfall (mm)", "Water withdrawn (million cubic meters)", "Change in lake level (m)"]]
      + [[str(k), str(v[0]), str(v[1]), v[2]] for k, v in lake.items()],
      T_COMPLETE,
      "a rise in the water withdrawn from the lake, which was about 70 percent higher in 2021 than in 2020.",
      "a drop of about 5 percent in the rainfall over the Lake Ardis basin between 2020 and 2021.|misread",
      "a rise in the water withdrawn from the lake, which roughly doubled between 2020 and 2021.|misread",
      "the lake's level having risen by 0.3 meters in 2021 after it had fallen during 2020.|misread",
      "Withdrawals went from 42 to 71 million cubic meters, about 69 percent more, not double. Rainfall rose, and the level rose in 2020, not 2021.")

    # 6. share by age, not count: weaken
    age = {"18-29": (80, 52), "30-49": (120, 54), "50-64": (100, 30), "65 and over": (60, 24)}
    share = {k: v[1] / v[0] for k, v in age.items()}
    assert [round(share[k] * 100) for k in age] == [65, 45, 30, 40]
    assert share["65 and over"] > share["50-64"] and age["65 and over"][1] < age["50-64"][1]
    assert max(age, key=lambda k: age[k][1]) == "30-49" and max(share, key=share.get) == "18-29"
    Q(7, "Linguist Odile Farrant claims that in the Delve valley, the younger an age group is, the larger the share of its speakers who use "
         "a new past-tense ending, -ska. The table shows how many speakers in each group she surveyed and how many used -ska.",
      [["Age group", "Speakers surveyed", "Speakers using -ska"]] + [[k, str(v[0]), str(v[1])] for k, v in age.items()],
      T_WEAKEN.format(who="Farrant", what="claim"),
      "A larger share of speakers aged 65 and over used -ska than of speakers aged 50 to 64.",
      "More speakers aged 30 to 49 used -ska than speakers in any of the other age groups.|data",
      "Speakers aged 18 to 29 were more likely to use -ska than speakers in any other group.|opp",
      "Fewer speakers aged 65 and over used -ska than speakers aged 50 to 64 used it.|data",
      "Shares are 65, 45, 30 and 40 percent. The oldest group's 40 percent beats the 50-64 group's 30, breaking the pattern. Raw counts do not measure share.")

    # 7. cleaning frequency vs output: weaken
    farms = {"Kestrel": (12, 410), "Lumley": (4, 395), "Sandhill": (6, 430), "Thorne": (2, 300)}
    assert farms["Sandhill"][0] < farms["Kestrel"][0] and farms["Sandhill"][1] > farms["Kestrel"][1]
    assert min(farms, key=lambda k: farms[k][0]) == "Thorne" == min(farms, key=lambda k: farms[k][1])
    assert farms["Kestrel"][1] > farms["Lumley"][1] and farms["Lumley"][0] < farms["Sandhill"][0]
    Q(6, "Engineer Wim Castellanos claims that among four solar farms in the Kharun desert, those whose panels were cleaned more often produced "
         "more electricity per panel.",
      [["Solar farm", "Panel cleanings per year", "Electricity per panel (kWh per year)"]] + [[k, str(v[0]), str(v[1])] for k, v in farms.items()],
      T_WEAKEN.format(who="Castellanos", what="claim"),
      "Sandhill, cleaned 6 times a year, produced more per panel than Kestrel, cleaned 12 times.",
      "Thorne, which was cleaned least often, also produced the least electricity per panel.|opp",
      "Kestrel produced more per panel than Lumley, which was cleaned only 4 times a year.|opp",
      "Lumley's panels were cleaned fewer times each year than Sandhill's panels were cleaned.|data",
      "Fewer cleanings with more output (Sandhill against Kestrel) runs against the claim; the other comparisons fit it or ignore output.")

    # 8. only one city rose: complete
    pam = {"Corvo": (120, 95), "Lissen": (88, 140), "Pardo": (150, 130), "Treve": (60, 58)}
    assert [k for k, v in pam.items() if v[1] > v[0]] == ["Lissen"]
    assert max(pam, key=lambda k: pam[k][0]) == "Pardo"
    Q(5, "A historian counted the printed pamphlets that survive from four cities. She noted that pamphlets from the 1790s outnumber "
         "pamphlets from the 1780s in only one of the cities: _______",
      [["City", "Surviving pamphlets, 1780s", "Surviving pamphlets, 1790s"]] + [[k, str(v[0]), str(v[1])] for k, v in pam.items()],
      T_COMPLETE,
      "Lissen, where 140 pamphlets survive from the 1790s and 88 from the 1780s.",
      "Pardo, which has more surviving pamphlets from the 1780s than any other city.|data",
      "Corvo, where 95 pamphlets survive from the 1790s and 120 from the 1780s.|misread",
      "Treve, where about the same number survive from each of the two decades.|data",
      "Only Lissen has more from the 1790s (140) than the 1780s (88). Corvo and Treve fell; Pardo's 1780s lead is beside the point.")

    # 9. ants protect at every site: weaken
    ants = {"North Ridge": (12, 30), "Mill Creek": (9, 25), "Stone Flat": (15, 14), "East Hollow": (11, 28)}
    assert [k for k, v in ants.items() if v[0] >= v[1]] == ["Stone Flat"]
    assert min(v[0] for v in ants.values()) == ants["Mill Creek"][0] and ants["North Ridge"][1] > 2 * ants["North Ridge"][0]
    assert ants["East Hollow"][1] < ants["North Ridge"][1]
    Q(6, "Entomologist Yaw Brightman hypothesized that at each of four sites, tarrow shrubs guarded by ants would lose less of their leaf "
         "area to beetles than shrubs from which the ants had been removed.",
      [["Site", "Leaf area lost, shrubs with ants (%)", "Leaf area lost, shrubs without ants (%)"]]
      + [[k, str(v[0]), str(v[1])] for k, v in ants.items()],
      T_WEAKEN.format(who="Brightman", what="hypothesis"),
      "At Stone Flat, shrubs with ants lost slightly more leaf area than shrubs without ants.",
      "At Mill Creek, shrubs with ants lost less leaf area than any other group of shrubs.|opp",
      "At North Ridge, shrubs without ants lost over twice the leaf area of shrubs with ants.|opp",
      "Shrubs without ants lost less leaf area at East Hollow than at North Ridge.|data",
      "The hypothesis covers every site; Stone Flat (15 against 14 percent) is the one exception. Comparing sites says nothing about ants.")

    # 10. exports per worker: complete
    reg = {"Rasel": (200, 900), "Bellam": (120, 660), "Corrin": (300, 1200), "Dunst": (80, 400)}
    per = {k: v[1] * 1_000_000 / (v[0] * 1000) for k, v in reg.items()}
    assert per == {"Rasel": 4500, "Bellam": 5500, "Corrin": 4000, "Dunst": 5000}
    assert max(per, key=per.get) == "Bellam" and max(reg, key=lambda k: reg[k][1]) == "Corrin"
    assert min(reg, key=lambda k: reg[k][0]) == "Dunst" and max(reg, key=lambda k: reg[k][0]) == "Corrin"
    Q(6, "An economist noted that although Corrin had the largest total exports of the four regions in 2023, the region with the highest "
         "exports per worker was _______",
      [["Region", "Workers (thousands)", "Exports (millions of dollars)"]] + [[k, str(v[0]), f"{v[1]:,}"] for k, v in reg.items()],
      T_COMPLETE,
      "Bellam, which exported about $5,500 per worker.",
      "Corrin, which had the most workers of the four.|data",
      "Dunst, which had the fewest workers of the four.|misread",
      "Rasel, which exported about $4,500 per worker.|misread",
      "Per worker: Rasel $4,500, Bellam $5,500, Corrin $4,000, Dunst $5,000. Bellam is highest.")
    return e.items


def inferences() -> list[dict]:
    e = Entries("RW-IAI-04", "RW-IAI4", 7407, start=START)

    def N(d: int, stim: str, ok: str, w1: str, w2: str, w3: str, expl: str) -> None:
        assert stim.endswith("_______"), stim[-30:]
        e.add(d, INFER, ok, [_w(w) for w in (w1, w2, w3)], expl, stimulus=stim)

    N(7, "Sediment cores from Lake Ombra contain pollen from oaks and from grasses. Grass pollen rose sharply in layers dating to about "
         "3200 BCE while oak pollen fell, a shift often read as a sign that people cleared the forest for farming. But charcoal, which would "
         "mark the burning that early farmers used to clear land, does not increase in the cores until about 2900 BCE. If clearing by fire was "
         "the usual practice of farmers in the region, these findings suggest that _______",
      "the forest decline around 3200 BCE may have had a cause other than farmers clearing land.",
      "oaks around Lake Ombra recovered after 2900 BCE, once farmers had abandoned the area.|unsup",
      "grasses spread around Lake Ombra only after farmers had begun burning the oak forest there.|rev",
      "farmers reached Lake Ombra well before 3200 BCE and cleared its forest by burning.|opp",
      "Farmers cleared by fire, yet no charcoal appears until 300 years after the oaks fell, so the decline likely had another cause.")
    N(6, "In a survey of 1,500 employees of the Halvane company, those who used the company gym reported fewer sick days than those who did "
         "not. The gym, however, is open only to staff at the company's headquarters, where jobs are mostly desk-based, while many employees "
         "at its warehouses do physical work that often leads to injuries. The survey's result may therefore _______",
      "reflect the kinds of jobs the two groups hold rather than an effect of the gym.",
      "show that desk-based work causes more illness and injury than physical work in warehouses.|rev",
      "prove that using the gym reduces the number of sick days taken by warehouse employees.|ovr",
      "indicate that most of the employees at the headquarters do not in fact use the gym.|unsup",
      "Gym users are all desk workers, and non-users include injury-prone warehouse staff, so job type could explain the gap.")
    N(6, "The gray tinkerbird sings a song of two notes across most of its range. In the valley of the Sarrel River, where a closely related "
         "species with a similar two-note song also lives, tinkerbirds sing three notes. In valleys where the related species is absent, "
         "tinkerbirds sing the usual two. Since females of both species choose mates partly by song, the three-note song most plausibly _______",
      "helps female tinkerbirds in the Sarrel valley avoid choosing mates of the wrong species.",
      "arose because the Sarrel valley carries three-note songs farther than two-note songs.|unsup",
      "was learned by Sarrel tinkerbirds from the related species that shares their valley.|opp",
      "makes male tinkerbirds in the Sarrel valley less attractive to females of their species.|unsup",
      "The extra note appears only where a similar-sounding species lives, and females choose by song, so it helps females tell the species apart.")
    N(7, "Scribes at the monastery of Dunmarra ruled the lines on their pages with a hard point, which left grooves rather than marks. Around 1180 "
         "the scribes switched to ruling with lead, which leaves a gray line. A book of sermons attributed to Dunmarra's abbot Oswin, who died in "
         "1162, is ruled in lead throughout and written in a single hand. Unless the switch to lead happened earlier than the records indicate, "
         "the book _______",
      "was probably copied after Oswin's death rather than during his lifetime.",
      "contains sermons that Oswin himself could not have composed before 1162.|ovr",
      "was written out by Oswin in his own hand in the years before his death.|opp",
      "was produced in a monastery other than Dunmarra at some point around 1180.|unsup",
      "Lead ruling dates the copy to about 1180 or later, after Oswin died. A later copy can still hold sermons he wrote, so the second option overreaches.")
    N(6, "Bumblebees of the species Bombus arlen can learn to pull strings to reach artificial flowers. In experiments by Talia Nwosu, bees that "
         "watched a trained bee perform the task learned it faster than bees that had to work it out alone. Bees that watched an untrained bee "
         "simply sitting beside the string learned no faster than bees alone, although the untrained bee drew their attention to the string "
         "just as well. This suggests that the observers learned faster because of _______",
      "seeing the task performed, not merely having their attention drawn to the string.",
      "the presence of another bee near the string, whatever that bee happened to be doing.|opp",
      "practice with real flowers that the observing bees had before the experiment began.|unsup",
      "their own trial and error, which the trained bee's actions did nothing to influence.|rev",
      "Attention to the string was equal in both observer groups, but only watching the task helped, so the demonstration is what mattered.")
    N(6, "The economy of Pellmar depends heavily on exports of copper. When the world price of copper falls, the value of Pellmar's currency "
         "typically falls too, which makes the country's other exports, mainly textiles, cheaper for foreign buyers. Economists studying "
         "Pellmar's textile firms would therefore expect the firms' foreign sales to rise _______",
      "in years when the world price of copper is low.",
      "in years when Pellmar's currency gains in value.|rev",
      "only when Pellmar exports more cloth than copper.|unsup",
      "whenever foreign buyers purchase more copper.|unsup",
      "Low copper prices weaken the currency, which makes textiles cheaper abroad and should raise their sales.")
    N(7, "Literary historians have assumed that the poet Anneke Varr wrote 'Harbor Hymn' during her stay in the port of Lusk in 1891, because "
         "the poem describes Lusk's harbor. But the description includes the lighthouse on the breakwater, which municipal records show was "
         "completed in 1894. Varr is not known to have returned to Lusk after 1891, and the poem was first published in 1896. If the "
         "description is accurate and based on Varr's own observation, it is likely that _______",
      "Varr saw Lusk again after 1894, though no record of that visit is known.",
      "Varr wrote the poem in 1891 and took the lighthouse from drawings published later on.|opp",
      "the lighthouse on Lusk's breakwater was in fact finished before Varr's 1891 stay.|unsup",
      "the poem was written not by Varr but by another poet who was living in Lusk.|unsup",
      "Seeing a lighthouse finished in 1894 requires being in Lusk after 1894, so an unrecorded visit is the likely answer. Drawings break the 'own observation' condition.")
    N(5, "Herring gulls in the town of Skelby have learned to wait at the fish market's back door at closing time, when scraps are thrown out. "
         "When the market moved its closing time from 6 p.m. to 5 p.m. for the winter, the gulls kept arriving at 6 for the first week, but by "
         "the third week most arrived just before 5. This suggests that the gulls _______",
      "adjust their arrival to when scraps have recently been appearing.",
      "arrive at the market at a fixed hour each day, whenever the scraps appear.|opp",
      "prefer the fish market's scraps to the other kinds of food found in Skelby.|unsup",
      "were driven away from the fish market for good by its earlier winter closing.|unsup",
      "The gulls kept the old time at first, then shifted to the new one: they track when food has been appearing.")
    N(6, "Satellite images show that the Mavro glacier lost ice steadily from 2000 to 2015 and then lost ice three times as fast from 2015 "
         "to 2020. Some glaciologists blamed warmer summers for the acceleration. Yet air temperatures over the Mavro were no higher after 2015 "
         "than before. In those same years, however, the glacier's front came to rest in a deepening lake of meltwater, and ice in contact "
         "with water melts far faster than ice in contact with air. These observations suggest that _______",
      "the faster loss after 2015 may owe more to the lake than to the air above it.",
      "summers over the Mavro will become warmer once its meltwater lake stops growing deeper.|unsup",
      "the Mavro glacier will stop losing ice altogether once its meltwater lake drains away.|ovr",
      "warmer summers caused the Mavro glacier to lose its ice between 2000 and 2015.|unsup",
      "Temperatures did not change, but the lake appeared just as the loss sped up, and water melts ice fast.")
    N(6, "In the city-state of Arvel in the 1600s, a house was taxed according to the number of its windows that faced the street. Houses "
         "surviving from that period commonly have narrow fronts and long side walls, and their side walls hold many more windows than their "
         "fronts. Historians have suggested that the houses' shape reflects the scarcity of land along Arvel's crowded streets, but the "
         "placement of the windows suggests that the shape may also _______",
      "have let owners admit light while limiting the windows on which they were taxed.",
      "have been required by a law that limited the length of the houses' side walls.|unsup",
      "have made the houses more costly to tax than houses with wider fronts would be.|rev",
      "have resulted from a shortage of window glass in Arvel during the seventeenth century.|unsup",
      "Only street-facing windows were taxed, and narrow fronts with window-filled sides keep those few while still admitting light.")
    N(5, "Winemakers in the Calda region traditionally harvest grapes at night. Grapes picked in the heat of the day begin to ferment on the "
         "way to the press, and wine made from them tastes slightly bitter. Since 2010 several Calda wineries have used refrigerated trucks "
         "that chill grapes within minutes of picking. If these wineries were to begin harvesting in the daytime, their wine would most "
         "likely _______",
      "show little of the bitterness that daytime picking usually brings.",
      "taste more bitter than wine from unrefrigerated grapes picked at night.|unsup",
      "taste noticeably bitter, since the grapes would be picked in the heat.|opp",
      "cost less to produce than wine made from grapes harvested at night.|unsup",
      "Bitterness comes from fermentation in transit, and the trucks chill grapes at once, so daytime picking should do little harm.")
    N(7, "In 1923 the city of Morvale began requiring that all new buildings be set back five meters from the street. Photographs of "
         "Morvale's main avenue taken in 1950 show buildings flush with the sidewalk along its north side and set back along its south side. "
         "City records show that every building on the south side was demolished and rebuilt between 1925 and 1940. Together, these facts "
         "suggest that the buildings on the avenue's north side _______",
      "were most likely built before 1923 and still not replaced by 1950.",
      "were built after 1923 in open violation of the city's new rule on setbacks.|unsup",
      "were demolished and rebuilt in the same years as those on the south side were.|opp",
      "were set back from the street when they were put up during the 1930s.|rev",
      "Buildings flush with the street could not have gone up legally after 1923, so they likely predate the rule and survived to 1950.")
    N(7, "In the dialect spoken on the island of Hesk, the word for 'boat' is borrowed from the language of traders who arrived in the 1700s, "
         "while the word for 'net' is native. On the neighboring island of Tull, both words are native. Records from Hesk describe a period "
         "in which its people bought boats from the traders but went on making their own nets. If borrowed words often enter a language along "
         "with the objects they name, these facts suggest that the people of Tull, unlike those of Hesk, _______",
      "probably did not get their boats from the traders.",
      "made their nets from materials the traders sold.|unsup",
      "never had any contact at all with the traders.|ovr",
      "took the traders' word for 'net' before the 1700s.|opp",
      "Hesk borrowed 'boat' with the boats; Tull kept its own word, so it likely did not buy the traders' boats. That need not mean no contact at all.")
    N(6, "Pharmacologist Ruth Abiola tested whether a compound from the bark of the hollen tree reduces fever in mice. Mice given the compound "
         "recovered from fever faster than untreated mice. However, the compound was dissolved in an alcohol solution, and Abiola did not give "
         "the untreated mice the alcohol solution by itself. Because alcohol can affect body temperature, the faster recovery _______",
      "cannot yet be attributed with confidence to the compound from the bark.",
      "shows that the compound from the bark has no effect on fever in mice.|ovr",
      "was most likely caused by the alcohol rather than by the bark compound.|ovr",
      "proves that hollen bark would also reduce fever in people who took it.|unsup",
      "Without an alcohol-only group, the alcohol and the compound cannot be separated. That leaves the cause open; it does not point to either.")
    return e.items


def transitions() -> list[dict]:
    e = Entries("RW-EOI-01", "RW-EOI1", 7408, start=START)

    def T(d: int, text: str, ok: str, w1: str, w2: str, w3: str, expl: str) -> None:
        assert "_______" in text
        e.add(d, TRN, ok, [(w, trn_trap(w, ok)) for w in (w1, w2, w3)], expl, stimulus=text)

    T(6, "Ferns reproduce by spores rather than seeds, and their spores need a film of water to complete the plant's life cycle. _______ ferns "
         "are rare in deserts. The Kessa fern, however, thrives on dry cliffs, finishing its reproduction in the few wet weeks after the spring "
         "rains.",
      "Unsurprisingly,", "Nevertheless,", "For example,", "Meanwhile,",
      "Rarity in deserts is just what the need for water would predict. 'Nevertheless' would treat it as unexpected.")
    T(6, "Historians have noted that the first public fountains in the towns of the Sellow valley were often built by merchants rather than by "
         "churches or town councils. _______ the fountain in Sellowford's market square, completed in 1412, was paid for by the wool traders' "
         "guild, whose members needed clean running water for washing fleeces.",
      "For instance,", "Even so,", "Instead,", "Likewise,",
      "The Sellowford fountain is a case of the general pattern. 'Likewise' would need an earlier specific case to match.")
    T(7, "The proposed wind farm off the coast of Brenna would, by its developers' estimate, supply power to 200,000 homes. That figure assumes, "
         "_______ that the turbines run at full capacity for 40 percent of the year, a rate no wind farm in the region has yet achieved.",
      "however,", "therefore,", "similarly,", "in short,",
      "The sentence casts doubt on the estimate just given, so it contrasts with it.")
    T(5, "The new rules change how the city's water utility sets its prices. _______ households will now pay a higher rate for each liter once "
         "their monthly use passes 10,000 liters, rather than a single rate for all the water they use.",
      "Specifically,", "Nevertheless,", "Similarly,", "In contrast,",
      "The second sentence spells out exactly how the pricing changes.")
    T(7, "The Teller Prize jury does not, as is often claimed, reward novels about rural life. _______ it rewards novels set wherever their "
         "authors grew up, which for most recent winners happened to be the countryside.",
      "Rather,", "Similarly,", "For example,", "As a result,",
      "After denying a claim, the text substitutes the correct account: 'Rather.' The rural settings are a side effect, not an example of the denial.")
    T(6, "The Ombre manuscripts were copied by at least six different scribes, and their spellings vary accordingly. _______ certain spellings "
         "appear in every one of them, which suggests that the scribes were working from a shared model.",
      "Even so,", "Accordingly,", "For instance,", "In other words,",
      "Spellings shared by every copy cut against the variation just described.")
    T(6, "In Laila Brandt's experiments, plants grown in soil rich in nitrogen put more of their growth into leaves and less into roots. "
         "_______ plants grown in nitrogen-poor soil grew long roots and comparatively few leaves.",
      "Conversely,", "Consequently,", "Specifically,", "Likewise,",
      "The poor-soil plants show the reverse pattern of the rich-soil plants.")
    T(7, "The town's new library has been praised as a model of energy-efficient design. _______ its heating costs in the first winter were "
         "higher than predicted. But the excess, engineers found, came from a faulty valve, since replaced, rather than from any flaw in the "
         "design.",
      "To be sure,", "Therefore,", "Similarly,", "In particular,",
      "The writer concedes a fact against the praise before 'But' explains it away.")
    T(6, "The committee spent three years debating where the new bridge should cross the Lenne River, weighing eleven sites and commissioning "
         "studies of each. _______ it chose the site that had been proposed first, at the narrowest point of the river.",
      "In the end,", "For example,", "By contrast,", "Meanwhile,",
      "The choice is the outcome of the long process just described.")
    T(6, "Lowland gorillas eat mostly fruit when it is available, and fruit in the Ossa forest ripens in a single short season. _______ the "
         "gorillas there spend much of the year eating leaves and bark, which are less nutritious but always at hand.",
      "Hence,", "Even so,", "Similarly,", "Previously,",
      "A short fruit season is the reason the gorillas eat leaves for the rest of the year.")
    return e.items


def synthesis() -> list[dict]:
    e = Entries("RW-EOI-02", "RW-EOI2", 7409, start=START)

    def S(d: int, goal: str, notes: list[str], ok: str, w1: str, w2: str, w3: str, expl: str) -> None:
        stim = NOTES_INTRO + "\n".join(f"- {n}" for n in notes)
        e.add(d, SYNTH.format(goal=goal), ok, [_w(w) for w in (w1, w2, w3)], expl, stimulus=stim)

    S(5, "The student wants to emphasize a difference in how the two bridges were built.",
      ["The Harrow Bridge and the Selden Bridge both cross the Avel River.", "The Harrow Bridge opened in 1887; the Selden Bridge opened in 1931.",
       "The Harrow Bridge was built of stone blocks cut at a quarry upstream.", "The Selden Bridge was built of concrete poured on site into wooden forms.",
       "Both bridges still carry road traffic."],
      "The Harrow Bridge was built of quarried stone, but the Selden Bridge was made of concrete poured on site.",
      "The Harrow Bridge opened in 1887, more than forty years before the Selden Bridge opened in 1931.|goal",
      "Both the Harrow Bridge and the Selden Bridge cross the Avel River and still carry road traffic.|goal",
      "The Selden Bridge, which opened in 1931, was made of concrete poured into wooden forms on site.|goal",
      "Only the first choice sets the two methods side by side. The others give dates, similarities, or one bridge's method.")
    S(6, "The student wants to present the study's finding to an audience unfamiliar with the Kessin lizard.",
      ["The Kessin lizard lives only on the volcanic island of Pira.", "Its skin darkens in cool weather and lightens in heat.",
       "Herpetologist Ama Duarte tested whether the color change helps the lizard control its temperature.",
       "Lizards whose color change was blocked with a harmless dye warmed up 30 percent more slowly in the morning sun.",
       "Duarte concluded that darkening helps the lizards warm up in cool weather."],
      "Duarte found that the Kessin lizard, found only on Pira, darkens in cool weather to help it warm up.",
      "Duarte found that Kessin lizards unable to change color warmed up 30 percent more slowly in the sun.|goal",
      "The Kessin lizard, which lives only on the island of Pira, changes its color as temperatures change.|goal",
      "Duarte tested whether the Kessin lizard's color change helps it to control its body temperature.|goal",
      "The goal needs both an introduction to the lizard and the finding. The others give only one, or the question instead of the answer.")
    S(6, "The student wants to explain why the composer revised the opera.",
      ["Composer Liesl Arnaut's opera The Copper Shore premiered in Kessel in 1902.", "Critics praised the music but found the third act too long.",
       "The opera closed after six performances.", "In 1905 Arnaut cut the third act by half and added a new final aria.",
       "The revised version ran for two seasons."],
      "After critics found its third act too long and the opera closed early, Arnaut cut that act by half.",
      "Arnaut's revised version of The Copper Shore, which included a new final aria, ran for two full seasons.|goal",
      "The Copper Shore premiered in Kessel in 1902, and Arnaut revised the opera three years later, in 1905.|goal",
      "Critics praised the music of Arnaut's opera The Copper Shore when it premiered in Kessel in 1902.|goal",
      "The reason for the revision is the critics' complaint and the early closing. The others give the result, the dates, or the praise.")
    S(7, "The student wants to make the point that the two studies reached the same conclusion by different methods.",
      ["Researchers have asked whether the Lindell salamander can sense Earth's magnetic field.",
       "Ines Carvalho tested salamanders in a tank surrounded by magnetic coils.",
       "Carvalho found that the salamanders turned toward home only when the coils' field matched that of their pond.",
       "Omar Teague fitted wild salamanders with tiny magnets that disrupted their magnetic sense.",
       "Teague found that salamanders carrying magnets got lost, while those carrying non-magnetic weights did not."],
      "Carvalho, using coils, and Teague, using magnets, both found that the salamanders sense magnetic fields.",
      "Carvalho tested salamanders in a tank with coils, while Teague studied wild salamanders carrying magnets.|goal",
      "Teague found that salamanders carrying magnets got lost, while those carrying plain weights did not.|goal",
      "Both Carvalho and Teague set out to learn whether the Lindell salamander can sense Earth's magnetic field.|goal",
      "The key states the shared conclusion and the two methods. One choice gives only the methods, one gives one result, one gives the shared question.")
    S(6, "The student wants to introduce the archive to an audience unfamiliar with it.",
      ["The Tennick Archive is held at the public library in Calder.", "It contains about 12,000 letters written by sailors to their families.",
       "The letters date from 1840 to 1910.", "Historian Rasa Vell used the letters to study sailors' diets.",
       "Vell found that sailors ate fresh fruit far more often than ship records suggest."],
      "Calder's public library holds the Tennick Archive, about 12,000 letters sailors wrote home from 1840 to 1910.",
      "Using letters in the Tennick Archive, Rasa Vell found that sailors ate fresh fruit more often than once thought.|goal",
      "The letters in the Tennick Archive show that ship records understate how often sailors ate fresh fruit.|goal",
      "Historian Rasa Vell has used the Tennick Archive in Calder to study the diets of sailors at sea.|goal",
      "An introduction says what the archive is and holds. The others assume the reader already knows and move to Vell's research.")
    S(6, "The student wants to compare the amounts of electricity the two dams generate, using a precise figure.",
      ["The Osso Dam and the Vell Dam are both on the Tarra River.", "The Osso Dam generates about 1,200 gigawatt-hours of electricity a year.",
       "The Vell Dam generates about 400 gigawatt-hours a year.", "The Osso Dam is 140 meters tall; the Vell Dam is 85 meters tall.",
       "The Vell Dam is the older of the two, having opened in 1958."],
      "The Osso Dam generates about three times as much electricity each year as the Vell Dam does.",
      "At 140 meters, the Osso Dam stands 55 meters taller than the 85-meter Vell Dam on the Tarra.|goal",
      "The Osso Dam generates far more electricity each year than the older Vell Dam on the Tarra.|goal",
      "The Vell Dam, which opened in 1958, generates about 400 gigawatt-hours of electricity a year.|goal",
      "1,200 is three times 400: a precise comparison of output. 'Far more' is not precise, and height is not electricity.")
    S(6, "The student wants to emphasize an advantage of the newer method over netting.",
      ["Ecologists often estimate the fish in a lake by netting.", "Netting can injure fish and takes several days per lake.",
       "A newer method detects fragments of fish DNA in samples of lake water.",
       "Ece Torvik compared both methods in 20 lakes in the Brenmoor region.",
       "In a single afternoon per lake, DNA sampling detected every species that netting found, plus two that netting missed."],
      "In one afternoon per lake, DNA sampling found every species that days of netting found, plus two more.",
      "Torvik compared netting with DNA sampling as ways of estimating the fish in 20 Brenmoor lakes.|goal",
      "Netting, the usual way of estimating the fish in a lake, can injure fish and takes several days.|goal",
      "A newer method estimates the fish in a lake by detecting fragments of fish DNA in its water.|goal",
      "Only the key states what the DNA method does better. The others describe the study, netting's drawbacks alone, or the method alone.")
    S(7, "The student wants to emphasize that the painting's attribution remains uncertain.",
      ["The painting Woman at a Loom hangs in the Reeve Museum.", "It was long attributed to Hedda Sjoberg, a painter active in the 1660s.",
       "In 2018 a conservator found that its signature had been added in the 1800s.",
       "Some experts still attribute the painting to Sjoberg on grounds of style.",
       "Others believe it is the work of one of her students."],
      "Some experts still credit Sjoberg with Woman at a Loom, but others think one of her students painted it.",
      "Woman at a Loom, which hangs in the Reeve Museum, was long attributed to the painter Hedda Sjoberg.|goal",
      "In 2018 a conservator found that the signature on Woman at a Loom had been added in the 1800s.|goal",
      "Hedda Sjoberg, the painter of Woman at a Loom, was active in the 1660s and worked with students.|goal",
      "Ongoing expert disagreement shows the question is open. The signature finding is a reason for doubt but does not say the matter is unsettled.")
    S(6, "The student wants to explain why the railway closed.",
      ["The Varden Light Railway ran between Varden and the port of Esk from 1902.", "It carried mainly fish and passengers.",
       "After a new road opened in 1951, most fish was carried by truck.", "Passenger numbers also fell as more families bought cars.",
       "With both freight and passenger income falling, the line closed in 1958."],
      "Having lost its fish freight to trucks and its passengers to cars, the railway closed in 1958.",
      "The Varden Light Railway carried fish and passengers between Varden and Esk from 1902 until 1958.|goal",
      "After a new road opened in 1951, most of the fish landed at Esk was carried away by truck instead.|goal",
      "The Varden Light Railway opened in 1902 and closed in 1958, seven years after the new road opened.|goal",
      "The notes give two causes: lost freight and lost passengers. One choice gives only half the cause; the others give dates.")
    S(6, "The student wants to emphasize how unusual the Sesma spider's way of life is.",
      ["Most spiders live alone and will attack others of their species.", "The Sesma spider lives in colonies of up to 2,000 individuals.",
       "Colony members share one large web and hunt together.", "Arachnologist Tove Brisk studied 40 Sesma colonies in the forests of Kenzo.",
       "Brisk found that larger colonies caught larger prey."],
      "Unlike most spiders, which live alone and attack their own kind, Sesma spiders live in large colonies.",
      "Sesma spiders share one large web and hunt together, and their larger colonies catch larger prey.|goal",
      "Arachnologist Tove Brisk studied 40 colonies of Sesma spiders living in the forests of Kenzo.|goal",
      "Larger colonies of Sesma spiders, Brisk found, catch larger prey than do the smaller colonies of that species.|goal",
      "Unusualness needs the contrast with most spiders. The others describe the Sesma spider without saying it differs from the norm.")
    S(6, "The student wants to present the historian's conclusion along with the evidence that supports it.",
      ["The Gilded Charter of Ressa granted the town the right to hold a market.", "The charter is dated 1214.",
       "Historian Pia Lund examined the charter's parchment and ink.", "The ink contains a pigment not used in the region before about 1300.",
       "Lund concluded that the surviving charter is a later copy, not the 1214 original."],
      "Because its ink has a pigment not used there before about 1300, Lund judged the charter a later copy.",
      "Lund concluded that the Gilded Charter of Ressa, dated 1214, is a later copy and not the original.|goal",
      "Historian Pia Lund examined the parchment and the ink of the Gilded Charter, which is dated 1214.|goal",
      "The ink of the Gilded Charter contains a pigment that was not used in the region before about 1300.|goal",
      "Only the key joins the conclusion to its evidence. One choice gives the conclusion alone, one the evidence alone, one only the method.")
    S(5, "The student wants to contrast the costs of the two towns' approaches.",
      ["Two towns on the Dunmere coast protect themselves from storm waves.", "Pennock built a concrete sea wall in 2009 at a cost of $40 million.",
       "Arrow restored 3 kilometers of salt marsh in 2011 at a cost of $9 million.",
       "Neither town had major flood damage in the 2019 storm.", "The marsh at Arrow also provides habitat for wading birds."],
      "Pennock spent $40 million on a sea wall, while Arrow spent $9 million restoring a salt marsh.",
      "Neither Pennock nor Arrow had major flood damage when the 2019 storm struck the Dunmere coast.|goal",
      "Arrow's restored salt marsh both protects the town and provides a habitat for wading birds.|goal",
      "Pennock built its concrete sea wall in 2009, two years before Arrow restored its salt marsh.|goal",
      "Only the key gives both costs. The others give results, a side benefit, or dates.")
    return e.items


def boundaries() -> list[dict]:
    e = Entries("RW-SEC-01", "RW-SEC1", 7410, start=START)

    def B(d: int, text: str, ok: str, w1: str, w2: str, w3: str, expl: str) -> None:
        assert "_______" in text
        e.add(d, CONV, ok, [(w, "punct") for w in (w1, w2, w3)], expl, stimulus=text)

    B(6, "The first excavation season at Tell Marun yielded only pottery _______ the second season, by contrast, uncovered a sealed tomb "
         "with its contents intact.",
      "fragments;", "fragments,", "fragments", "fragments, which",
      "Two independent clauses need a semicolon. A comma alone splices them, no mark runs them together, and 'which' leaves the second clause broken.")
    B(7, "Hydrologist Keira Moss wanted to know whether the spring's water came from recent rain or from ancient groundwater stored deep in "
         "the _______ find out, she measured the tritium in samples drawn from the spring each month.",
      "rock. To", "rock? To", "rock, to", "rock to",
      "'Wanted to know whether...' is a statement containing an indirect question, so it ends with a period, not a question mark. A comma "
      "would splice it to the next sentence.")
    B(6, "The fishing boats that had been anchored in the bay since the storm of early _______ finally put out to sea on the fourteenth.",
      "March", "March,", "March;", "March:",
      "The long subject 'The fishing boats... early March' runs straight into its verb 'put out' with no punctuation.")
    B(5, "Trained in both botany and _______ Ruth Okonkwo was well placed to study how medicinal plants were traded along the old caravan routes.",
      "history,", "history;", "history:", "history",
      "An introductory participial phrase is followed by a comma before the subject it describes.")
    B(7, "The council approved the plan for the new harbor in _______ construction did not begin until the government released the funds "
         "four years later.",
      "1962, but", "1962, however,", "1962 however,", "1962, yet,",
      "A comma plus 'but' joins the two clauses. 'However' cannot join clauses after a comma, and no comma follows 'yet' when it joins them.")
    B(6, "Most of the archive's photographs are labeled with the date and place they were _______ none of them names the photographer.",
      "taken; however,", "taken, however,", "taken; however", "taken however,",
      "'However' between two independent clauses takes a semicolon before it and a comma after it.")
    B(6, "The Harlow Canal, which was dug by hand in the 1790s and widened twice in the century that _______ still carries barges of grain to "
         "the coast.",
      "followed,", "followed", "followed;", "followed:",
      "The 'which' clause opened with a comma after 'Canal' must close with a comma before the main verb 'carries'.")
    B(7, "Asked about her new novel, the author told her publisher only that the book was _______ 'long, strange and, at last, finished.'",
      "simply", "simply:", "simply,", "simply;",
      "The quotation completes 'the book was,' so it is part of the sentence and needs no mark before it.")
    B(6, "In 1903 the island's only school moved from the harbor to the hilltop _______ the move meant a two-kilometer climb each morning for "
         "children from the fishing families.",
      "village;", "village,", "village", "village, which",
      "Two independent clauses need a semicolon; a comma splices them, and 'which' would leave 'the move meant...' without a place in the sentence.")
    B(6, "Medieval cooks prized spices that had to be carried from distant lands, such _______ cloves, nutmeg and pepper.",
      "as", "as:", "as,", "as;",
      "'Such as' leads straight into its examples with no punctuation after it.")
    B(6, "The river changed its course in _______ leaving the old town of Kessel stranded two kilometers from its own harbor.",
      "1704,", "1704", "1704;", "1704:",
      "A comma sets off the participial phrase 'leaving...' that describes the result. A semicolon or colon would leave that phrase as a fragment.")
    B(7, "After months of testing, the engineers identified the cause of the cracks in the dam's spillway _______ water freezing and expanding "
         "in tiny gaps in the concrete.",
      "gate:", "gate;", "gate", "gate, it was",
      "A colon after a complete clause introduces the cause it names. A semicolon needs a clause after it, and 'it was' creates a comma splice.")
    return e.items


def form() -> list[dict]:
    e = Entries("RW-SEC-02", "RW-SEC2", 7411, start=START)

    def F(d: int, text: str, ok: str, w1: str, w2: str, w3: str, expl: str) -> None:
        e.add(d, CONV, ok, [_w(w) for w in (w1, w2, w3)], expl, stimulus=text)

    F(7, "Ingrid Olsen is one of the few historians who _______ the abbey's account books in their original Latin.",
      "have studied", "has studied|agr", "studying|tense", "was studying|agr",
      "'Who' refers to 'historians,' which is plural, so the verb is 'have studied'.")
    F(6, "The committee of engineers and city planners _______ expected to release its report on the flood barrier next spring.",
      "is", "are|agr", "were|agr", "have been|agr",
      "The subject is the singular 'committee', as 'its report' confirms; 'engineers and city planners' sits inside a prepositional phrase.")
    F(6, "The researchers found that the bacteria in the soil samples _______ able to break down the pesticide within a week.",
      "were", "was|agr", "is|agr", "has been|agr",
      "'Bacteria' is plural (the singular is 'bacterium'), so the verb is 'were'.")
    F(6, "Buried beneath three meters of volcanic ash, _______",
      "the hillside villa was preserved almost intact, down to the paint on its walls.",
      "archaeologists found the hillside villa almost intact, down to the paint on its walls.|mod",
      "the hillside villa's walls still held their paint, and its rooms were almost intact.|mod",
      "it was almost intact, the hillside villa, down to the paint on its walls.|mod",
      "The villa was buried, so 'the hillside villa' must come right after the comma.")
    F(6, "Long before the first European ships arrived, traders from the islands _______ a network of sea routes stretching more than two "
         "thousand kilometers.",
      "had established", "establish|tense", "will have established|tense", "are establishing|tense",
      "An action completed before another past event takes the past perfect.")
    F(6, "Each seed in the vault is stored in a sealed foil packet that protects _______ from moisture.",
      "it", "them|agr", "they|agr", "itself|word",
      "The pronoun refers to 'each seed', which is singular, so 'it'. 'Itself' would mean the packet protects itself.")
    F(6, "The new trains are designed not only to run faster than the old ones but also _______",
      "to use about a third less electricity per passenger.",
      "they use about a third less electricity per passenger.|par",
      "using about a third less electricity per passenger.|par",
      "about a third less electricity per passenger is used.|par",
      "'Not only to run' must be matched by 'but also to use'.")
    F(7, "Had the treaty been ratified in 1921, historians argue, the border dispute _______ settled a generation earlier.",
      "would have been", "would be|tense", "was|tense", "will have been|tense",
      "A condition contrary to past fact ('Had the treaty been ratified') takes 'would have been' in the result.")
    F(6, "The number of species recorded in the reserve _______ every year since monitoring began in 2004.",
      "has risen", "have risen|agr", "are rising|agr", "were rising|agr",
      "'The number' is singular; 'of species' is a prepositional phrase.")
    F(6, "The archivist to _______ the letters were first entrusted kept them in a locked trunk for forty years.",
      "whom", "who|word", "which|word", "whose|word",
      "The object of 'to' is the objective-case 'whom'; 'which' cannot refer to a person.")
    F(5, "By the time the rescue team reached the summit, the climbers had already _______ down the eastern ridge.",
      "begun", "began|tense", "beginning|tense", "begin|tense",
      "After 'had', the past participle 'begun' is needed, not the simple past 'began'.")
    F(7, "The lead author of the study, as well as her two assistants, _______ that the sample was too small to support firm conclusions.",
      "acknowledges", "acknowledge|agr", "have acknowledged|agr", "are acknowledging|agr",
      "The subject is 'the lead author'; a phrase set off by 'as well as' does not make it plural.")
    return e.items


ALL = (words, structure, cross, central, evidence, quantitative, inferences, transitions, synthesis, boundaries, form)
