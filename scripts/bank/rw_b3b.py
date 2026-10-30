"""Batch 3 (transitions, words in context). IDs continue after batch 2."""
from rw_build import TRN, WIC, Entries


def _w(ws):
    return [tuple(w.rsplit("|", 1)) for w in ws]


def eoi1() -> list[dict]:
    e = Entries("RW-EOI-01", "RW-EOI1", 323, start=74)

    def T(d, text, ok, w1, w2, w3, expl):
        e.add(d, TRN, ok, [(w1, "rel"), (w2, "rel"), (w3, "rel")], expl, stimulus=text)

    T(1, "The pool was closed for repairs. _______ the swim team practiced at the school gym.", "Instead,", "For example,", "Likewise,", "Moreover,", "The gym replaced the closed pool as the practice site.")
    T(1, "Ravi forgot his lunch at home. _______ he bought a sandwich from the cafeteria.", "Therefore,", "However,", "For example,", "Similarly,", "Buying lunch is the result of forgetting it.")
    T(2, "Penguins cannot fly through the air. _______ they are excellent swimmers.", "However,", "Therefore,", "For example,", "Likewise,", "Swimming ability contrasts with the inability to fly.")
    T(2, "Many fruits are rich in vitamin C. _______ oranges, kiwis, and strawberries all contain large amounts.", "For instance,", "However,", "Consequently,", "Otherwise,", "The fruits named are examples.")
    T(2, "The team practiced for months. _______ it won the regional championship.", "As a result,", "In contrast,", "For example,", "Meanwhile,", "Winning followed from practicing.")
    T(3, "Some animals, such as bears, hibernate through winter. _______ others, such as squirrels, remain active and store food.", "By contrast,", "Therefore,", "In particular,", "Accordingly,", "The two animal groups behave differently.")
    T(3, "The town's population doubled in ten years. _______ the school district had to build three new schools.", "Consequently,", "However,", "For instance,", "Alternatively,", "The need for schools resulted from growth.")
    T(3, "Dr. Cho's first experiment failed to produce the expected result. _______ she changed the temperature and tried again.", "Next,", "For example,", "Likewise,", "In contrast,", "The retry follows the failure in sequence.")
    T(3, "Cats spend much of the day sleeping. _______ they are often most active at dawn and dusk.", "Even so,", "Therefore,", "For example,", "Likewise,", "Activity at dawn and dusk contrasts with the sleeping.")
    T(4, "Early radio broadcasts reached only a few thousand listeners. _______ by the 1930s, radios were in most American homes.", "However,", "Similarly,", "For example,", "Thus,", "The later wide adoption contrasts with the small early audience.")
    T(4, "The architect designed the library to use natural light wherever possible. _______ large skylights illuminate the main reading room.", "For example,", "Nevertheless,", "Otherwise,", "In contrast,", "The skylights illustrate the design principle.")
    T(4, "Antarctica is often called a desert. _______ it receives less than 200 millimeters of precipitation a year on average.", "Indeed,", "Instead,", "Nevertheless,", "For example,", "The sentence supports the description by offering confirming data.")
    T(4, "The recipe was a family secret for generations. _______ the grandson published it online last year.", "Eventually,", "Similarly,", "For example,", "Nevertheless,", "The publication occurred late in the sequence of events.")
    T(5, "Most historians agree that the treaty was a turning point. _______ they disagree about whether it was a success.", "Yet", "Therefore,", "Likewise,", "For instance,", "Disagreement contrasts with the agreement just stated.")
    T(5, "The first prototype was too heavy to carry. _______ the team replaced its steel frame with aluminum.", "Accordingly,", "Likewise,", "For example,", "In contrast,", "Replacing the frame was a response to the weight problem.")
    T(5, "The festival draws visitors from across the country. _______ local hotels are often fully booked months in advance.", "As a result,", "In contrast,", "Alternatively,", "For instance,", "Booked hotels are an effect of the visitors.")
    T(5, "Critics praised the film's cinematography. _______ they found its script uneven and its ending rushed.", "Yet", "Therefore,", "For example,", "Similarly,", "The criticism contrasts with the praise.")
    T(6, "The explorer's diary describes the journey as uneventful. _______ the ship's logbook records a mutiny, two storms, and a month without fresh water.", "In fact,", "Likewise,", "For example,", "Therefore,", "The logbook corrects the diary's account.")
    T(6, "Linguists disagree about when language emerged. _______ most accept that it predates the earliest cave paintings.", "Still,", "Therefore,", "For example,", "Likewise,", "Common ground tempers the disagreement.")
    T(6, "Rainfall in the valley has declined for decades. _______ farmers have shifted from thirsty crops like rice to drought-tolerant sorghum.", "Accordingly,", "Likewise,", "Nevertheless,", "For example,", "Shifting crops is a response to declining rain.")
    return e.items


def cas1() -> list[dict]:
    e = Entries("RW-CAS-01", "RW-CAS1", 424, start=62)

    def W(d, text, ok, w1, w2, w3, expl):
        e.add(d, WIC, ok, _w([w1, w2, w3]), expl, stimulus=text)

    W(1, "The soccer team was _______ about the final match, since it had lost only once all season.", "confident", "nervous|opp", "bored|irr", "angry|irr", "A strong record explains confidence.")
    W(1, "Because the instructions were clear and simple, the puzzle was _______ to solve.", "easy", "impossible|opp", "expensive|irr", "loud|irr", "Clear instructions make a puzzle easy.")
    W(2, "The mayor's _______ speech inspired the crowd, and many people cheered long after it ended.", "stirring", "dull|opp", "confusing|opp", "private|irr", "Cheering suggests the speech was inspiring.")
    W(2, "The scientist _______ her results carefully, writing down every measurement so that others could repeat the experiment.", "recorded", "hid|opp", "ignored|opp", "invented|word", "Writing down measurements is recording them.")
    W(2, "Although the map looked simple, finding the hidden cave was surprisingly _______.", "difficult", "easy|opp", "quick|opp", "colorful|irr", "'Although' and 'surprisingly' signal a contrast with a simple-looking map.")
    W(3, "The explorers were _______ by the dense jungle, which slowed their progress to only a mile a day.", "hampered", "assisted|opp", "amused|irr", "inspired|tone", "Slowed progress means they were hampered.")
    W(3, "Her _______ remarks about the project left the team unsure whether she liked it or not.", "equivocal", "decisive|opp", "enthusiastic|opp", "angry|irr", "Leaving the team unsure signals unclear, equivocal remarks.")
    W(3, "The old bridge, though _______ in appearance, was built to last, and it still carries traffic after a century.", "unremarkable", "spectacular|opp", "fragile|opp", "modern|irr", "'Though' contrasts a plain appearance with a lasting design.")
    W(3, "The author's _______ prose, free of ornament, makes even technical subjects easy to follow.", "plain", "ornate|opp", "cryptic|opp", "hurried|irr", "Prose free of ornament is plain.")
    W(3, "The sudden storm forced the festival organizers to _______ the concert until the following weekend.", "postpone", "advertise|irr", "repeat|word", "expand|irr", "Moving an event to a later date is postponing it.")
    W(4, "Volunteers were _______ in their efforts, returning to the flooded neighborhood day after day until every home was cleared.", "tireless", "halfhearted|opp", "reluctant|opp", "careless|irr", "Returning day after day shows tirelessness.")
    W(4, "The senator's refusal to comment was widely seen as a tacit _______ that the rumors were true.", "acknowledgment", "denial|opp", "complaint|irr", "invitation|irr", "A silent confirmation is a tacit acknowledgment.")
    W(4, "The committee's report was notable for its _______ tone; it criticized both sides evenly and favored neither.", "evenhanded", "partisan|opp", "hostile|opp", "sentimental|irr", "Criticizing both sides evenly is evenhanded.")
    W(4, "The play's _______ humor, quiet and dry rather than loud, appealed to audiences who tired of slapstick.", "understated", "boisterous|opp", "crude|word", "obvious|opp", "Quiet and dry describes understated humor.")
    W(4, "Faced with conflicting reports, the editor decided to _______ publication until the facts could be confirmed.", "withhold", "hasten|opp", "celebrate|irr", "expand|irr", "Waiting for confirmation means withholding publication.")
    W(5, "The mayor's _______ promise to fix every road in the city was dismissed by residents who recalled similar pledges that had gone unfulfilled.", "sweeping", "modest|opp", "specific|opp", "private|irr", "A promise to fix every road is sweeping, and residents doubted it.")
    W(5, "Rather than a sudden break, the empire's collapse was a(n) _______ process, unfolding over two centuries of slow decline.", "gradual", "abrupt|opp", "peaceful|word", "voluntary|word", "Two centuries of slow decline is gradual.")
    W(5, "The painter's late style is often described as _______: she abandoned detail and let color alone carry the emotion of a scene.", "austere", "elaborate|opp", "cluttered|opp", "playful|word", "Abandoning detail suggests an austere style.")
    W(5, "Because the witness had a financial stake in the outcome, the lawyer argued that her testimony should be viewed with _______.", "suspicion", "admiration|opp", "indifference|word", "affection|irr", "A financial stake invites suspicion of bias.")
    W(5, "The scholar's argument is _______: even those who reject its conclusion admit that its logic is hard to fault.", "compelling", "feeble|opp", "obscure|irr", "evasive|irr", "Hard-to-fault logic makes an argument compelling.")
    W(6, "The new policy was meant to _______ tensions between the two departments, but by assigning each a separate budget it only deepened their rivalry.", "defuse", "inflame|opp", "document|irr", "predict|irr", "'But... only deepened' signals the intended effect was to reduce tension.")
    W(6, "Though the lecturer's claims were bold, they were not _______; each rested on years of careful fieldwork.", "unfounded", "original|word", "controversial|word", "memorable|word", "'Each rested on fieldwork' shows the claims were not unfounded.")
    W(6, "The memoir is remarkable for its _______: the author recounts painful episodes of her life without self-pity or the wish to excuse her own mistakes.", "candor", "secrecy|opp", "eloquence|word", "brevity|word", "Honest recounting without excuses is candor.")
    W(6, "Historians once regarded the king as a(n) _______ ruler, but recently discovered letters show him deliberating at length over every major decision.", "impulsive", "deliberate|opp", "absent|word", "benevolent|word", "The letters contradict the earlier view of him as impulsive.")
    return e.items

