"""Top-up batch 13 (2026-11-11): easy Reading and Writing drafts (difficulty 2-3) for the easier modules.

SAT Reading and Writing mocks are now limited by the supply of easy items. These 130 drafts are written to be easy in
the honest sense: short passages (about 25-90 words), one clear clue, common vocabulary and one-step reasoning, with
wrong options that are clearly wrong on a careful read. Quantitative-evidence keys are checked against the table in
code. Invented people, places, works and studies throughout. All drafts that need an independent blind solve and
human review.

Ids start at 600 for every tag, above batch 12 (500-514) and every generated id on 2026-11-11.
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
START = 600


def _w(s: str) -> tuple[str, str]:
    text, code = s.rsplit("|", 1)
    return text, code


def _lit(context: str, excerpt: str) -> str:
    return f"The following text is from a short story. {context}\n\n{excerpt}"


def table(rows: list[list[str]]) -> str:
    return "\n".join("| " + " | ".join(r) + " |" for r in rows)


def words() -> list[dict]:
    e = Entries("RW-CAS-01", "RW-CAS1", 7301, start=START)

    def W(d: int, text: str, ok: str, w1: str, w2: str, w3: str, expl: str) -> None:
        assert "_______" in text
        e.add(d, WIC, ok, [_w(w) for w in (w1, w2, w3)], expl, stimulus=text)

    W(2, "Volunteers at the Marlow Creek cleanup expected to fill a few bags, but the amount of trash they found was _______: by noon they had "
         "collected more than two hundred bags of litter from the banks.",
      "enormous", "minor|opp", "invisible|unsup", "familiar|irr",
      "Two hundred bags, against an expectation of a few, is an enormous amount. 'Minor' is the opposite.")
    W(2, "Because the trail to Hessel Falls is steep and rocky, park rangers advise hikers to wear sturdy boots and to _______ plenty of time "
         "for the return walk.",
      "allow", "waste|opp", "skip|opp", "lend|word",
      "A steep, rocky trail is slow going, so hikers should allow (set aside) plenty of time.")
    W(3, "Writer Tomas Ilver is known for his _______ style. His stories rarely run longer than three pages, and he cuts any sentence that does "
         "not move the plot forward.",
      "concise", "wordy|opp", "playful|unsup", "formal|unsup",
      "Very short stories with every extra sentence cut describe a concise style. 'Wordy' is the opposite.")
    W(2, "The town of Brenwick once had six busy factories. Today only one remains, and many of the old brick buildings now stand _______, their "
         "windows boarded up and their doors locked.",
      "empty", "crowded|opp", "repaired|opp", "famous|irr",
      "Boarded windows and locked doors show the buildings are empty, not crowded or repaired.")
    W(3, "Biologist Rena Okafor found that the snails in the pond were _______ to changes in water temperature: even a rise of one degree caused "
         "them to stop feeding for several hours.",
      "sensitive", "immune|opp", "attracted|word", "unrelated|irr",
      "A strong reaction to a one-degree change means the snails are sensitive to temperature. 'Immune' means unaffected.")
    W(2, "At first the two neighbors disagreed about where the new fence should go, but after a long talk they reached an _______ that satisfied "
         "them both.",
      "agreement", "argument|opp", "estimate|word", "accident|word",
      "A result that satisfies both sides after a disagreement is an agreement.")
    W(3, "The museum's guide to the exhibit is written for young visitors, so it explains each painting in _______ language, avoiding technical "
         "terms that children might not know.",
      "simple", "complex|opp", "foreign|irr", "formal|tone",
      "Avoiding technical terms for children means using simple language.")
    W(2, "Farmers in the Ardel Valley rely on the river to water their crops. When rainfall is low and the river shrinks, the harvest is often "
         "_______.",
      "poor", "plentiful|opp", "early|unsup", "colorful|irr",
      "Less water for crops leads to a poor harvest. 'Plentiful' is the opposite.")
    W(3, "Historian Lise Varga describes the old market as the _______ of the town: nearly every road led to it, and most of the town's business "
         "took place there.",
      "center", "edge|opp", "border|opp", "rival|irr",
      "A place where every road leads and most business happens is the town's center, not its edge.")
    W(3, "Though the inventor's first engine often broke down, she did not give up. Her _______ paid off when, after six years of changes, the "
         "engine finally ran for a full day without failing.",
      "persistence", "hesitation|opp", "carelessness|unsup", "generosity|irr",
      "Not giving up and working for six years shows persistence.")
    W(2, "The library's old roof leaked every winter, so the town voted to _______ it with a new one made of metal.",
      "replace", "repeat|word", "reject|word", "remember|irr",
      "Swapping a leaking roof for a new one is replacing it.")
    W(3, "Some critics called the young chef's menu _______ because it mixed dishes from five different countries, but diners loved the "
         "unexpected combinations.",
      "strange", "boring|opp", "cheap|irr", "healthy|irr",
      "'But diners loved the unexpected combinations' contrasts with the critics' view that the mix was strange. 'Boring' clashes with 'unexpected'.")
    W(3, "The new bridge _______ the trip from Corran Island to the mainland. Before it opened, travelers waited up to an hour for a ferry; now the "
         "crossing takes five minutes by car.",
      "shortened", "lengthened|opp", "described|irr", "prevented|unsup",
      "An hour's wait became five minutes, so the bridge shortened the trip.")
    W(2, "Because the seeds of the river birch are tiny and light, they are easily _______ by the wind and can land far from the parent tree.",
      "carried", "planted|word", "damaged|unsup", "hidden|irr",
      "Seeds that land far away have been carried by the wind.")
    return e.items


def structure() -> list[dict]:
    e = Entries("RW-CAS-02", "RW-CAS2", 7302, start=START)

    def S(d: int, stim: str, stem: str, ok: str, w1: str, w2: str, w3: str, expl: str) -> None:
        if stem.startswith("Which choice best describes the function"):
            start = stem.split("'")[1]
            assert start in stim, start
        e.add(d, stem, ok, [_w(w) for w in (w1, w2, w3)], expl, stimulus=stim)

    S(2, "Each spring, the Halden Garden Club gives away free tomato seedlings at the town library. Last year, members handed out more than 800 "
         "plants. Many people who took seedlings had never grown food before, and several have since joined the club to learn more about gardening.",
      PURPOSE, "To describe a club's yearly event and some of its effects on the town.",
      "To explain the steps for growing tomato plants from seed at home.|unsup",
      "To argue that the town library should start a gardening club of its own.|unsup",
      "To compare the Halden Garden Club with clubs in nearby towns.|unsup",
      "The text describes the giveaway and what followed (new gardeners, new members). It gives no growing steps, argument or comparison.")
    S(3, "Many people assume that all wild cats avoid water. The marsh cat of the Corvo Delta is an exception. It swims easily, hunts fish in shallow "
         "pools and will even dive briefly to catch frogs. Researchers think its webbed toes help it move through the water.",
      STRUCTURE, "It presents a common belief and then describes an animal that does not fit it.",
      "It describes an animal's habits and then explains why those habits are changing.|unsup",
      "It compares two kinds of wild cats and then argues that one hunts better.|unsup",
      "It raises a question about wild cats and then says it cannot be answered.|unsup",
      "The first sentence gives the belief; the rest shows the marsh cat as an exception. Nothing changes, no second cat is compared, and nothing is left unanswered.")
    S(2, "The Dovner Bridge was built in 1911 to carry horse-drawn carts. By the 1960s, it was carrying heavy trucks every day. Engineers found cracks "
         "in its supports in 1972. The bridge was closed the next year and replaced with a wider, stronger one.",
      FUNCTION.format(start="Engineers found cracks"),
      "It gives the reason the bridge was closed and replaced the next year.",
      "It explains why the bridge was first built to carry horse-drawn carts.|unsup",
      "It describes the kind of traffic that the bridge carried in the 1960s.|det",
      "It names the engineers who later designed the replacement bridge.|unsup",
      "Cracks in the supports explain the closure and replacement that follow. The traffic is described in the sentence before.")
    S(3, "Poet Ama Larsen wrote most of her poems on the backs of receipts during quiet hours at the grocery store where she worked. She kept the receipts in a shoebox, and only "
         "after her death did her niece find them and arrange for them to be published. The collection, Receipts, became a bestseller.",
      PURPOSE, "To describe how a poet's work came to be written and later published.",
      "To argue that poets usually do their best work at ordinary jobs.|unsup",
      "To explain why readers today enjoy the poems in Larsen's collection.|unsup",
      "To describe the life of Larsen's niece and her career as an editor.|unsup",
      "The text follows the poems from store counter to shoebox to publication. It makes no general claim and never says why readers like them.")
    S(2, "The town of Pell Harbor once relied on fishing. When fish stocks fell in the 1990s, many boats were sold and young people moved away. Then "
         "the town turned its old fish market into a crafts hall. Today, visitors come from across the region to buy pottery and woven goods there.",
      STRUCTURE, "It describes a town's difficulties and then explains how the town found a new kind of business.",
      "It explains how fishing works and then lists the kinds of fish caught near the town.|unsup",
      "It praises a town's past and then argues that the town is much worse off today.|rev",
      "It describes a crafts hall and then explains how the pottery sold there is made.|unsup",
      "The text moves from the fishing decline to the crafts hall that now draws visitors. It never explains how pottery is made.")
    S(3, "Ecologist Mira Toledo wanted to know why the Blue Hollow pond had so few frogs. She first tested the water and found it clean. She then "
         "counted the fish and found large numbers of perch, which eat frog eggs. Toledo concluded that the perch, not pollution, were keeping the "
         "frog population low.",
      FUNCTION.format(start="She first tested the water"),
      "It shows that Toledo ruled out one possible cause before finding another.",
      "It explains how the perch first came to live in the Blue Hollow pond.|unsup",
      "It describes a problem with the pond that Toledo was later able to fix.|unsup",
      "It suggests that pollution is the main reason the pond has so few frogs.|opp",
      "Clean water rules out pollution, so Toledo turns to the fish. The text concludes that pollution is not the cause.")
    S(2, "Before 2019, school playgrounds in the city of Tarvin were locked on weekends. A 2019 rule opened them to the public on Saturdays and "
         "Sundays. Within a year, families in neighborhoods without parks said they used the playgrounds most weekends, and local doctors noted "
         "that children were spending more time outdoors.",
      PURPOSE, "To report the results that followed a change in a city's rules on playgrounds.",
      "To argue that every city should build more public parks in its neighborhoods.|unsup",
      "To explain why outdoor play is important for children's health and growth.|unsup",
      "To describe how Tarvin decided which school playgrounds to open first.|unsup",
      "The text reports what happened after the playgrounds opened: more weekend use and more time outdoors. It argues for nothing.")
    S(3, _lit("Nell is waiting for her brother at a train station.",
              "The station clock said ten past four. Nell checked the arrivals board again: the train from Ostend was late, still late, now forty "
              "minutes late. She bought a coffee she did not drink. Then, across the hall, a tall figure in a green coat stepped off the platform, "
              "and Nell was running before she knew she had stood up."),
      STRUCTURE, "It shows a character's growing impatience and then a sudden burst of joy.",
      "It describes a whole train journey through the eyes of one passenger.|unsup",
      "It contrasts a character's calm at the start with her anger at the end.|opp",
      "It describes a busy station and then explains why its trains run late.|unsup",
      "Nell checks the board and leaves her coffee as the delay grows, then runs when the figure appears. The ending is joyful, not angry.")
    S(2, "Honeybees cannot see the color red. To a bee, a red flower looks dark gray, much like the leaves around it. Many flowers that bees visit are "
         "blue, purple or yellow, colors bees see well. Many red flowers, by contrast, are visited mainly by hummingbirds, which see red easily.",
      FUNCTION.format(start="To a bee, a red flower"),
      "It shows what the first sentence means for how a bee sees a red flower.",
      "It gives an example of a flower that honeybees visit very often.|unsup",
      "It contrasts honeybees with other insects that are able to see the color red.|unsup",
      "It explains which animals visit most red flowers instead of bees.|det",
      "The sentence spells out the first one: a red flower looks gray to a bee. The hummingbirds come in the last sentence.")
    S(3, "Most maps of the Kessa Mountains show the old mining road as a through route. In fact, a landslide in 2016 buried a section of the road "
         "near Gray Pass, and it has not been cleared. Hikers who follow older maps often reach the slide and must turn back, adding hours to their trip.",
      PURPOSE, "To warn that a road shown on many maps can no longer be fully traveled.",
      "To describe how the old mining road through the mountains was first built.|unsup",
      "To argue that the landslide near Gray Pass should be cleared away soon.|unsup",
      "To compare hiking routes in the Kessa Mountains by how hard they are.|unsup",
      "The text points out that maps show a route the landslide has blocked. It never calls for clearing the slide.")
    return e.items


def cross() -> list[dict]:
    e = Entries("RW-CAS-03", "RW-CAS3", 7303, start=START)

    def X(d: int, t1: str, t2: str, stem: str, ok: str, w1: str, w2: str, w3: str, expl: str) -> None:
        e.add(d, stem, ok, [_w(w) for w in (w1, w2, w3)], expl, stimulus=f"Text 1\n{t1}\n\nText 2\n{t2}")

    X(3, "Coach Lina Bracht argues that young athletes should focus on a single sport from an early age. Practicing one sport all year, she "
         "says, builds skill faster than dividing time among several.",
      "Sports scientist Omar Saleh followed 600 young athletes in the town of Dunmore for eight years. Those who played several sports as "
         "children reached the same skill level by age 16 as those who had focused on one sport early, and they were injured less often.",
      RESPOND.format(who="Saleh", claim="Bracht's argument"),
      "By noting that, in his study, athletes who played several sports did just as well.",
      "By agreeing that young athletes should play only one sport from an early age.|opp",
      "By arguing that young athletes should not play any sport at all until age 16.|unsup",
      "By claiming that coaches have caused most of the injuries to young athletes.|unsup",
      "Saleh found that athletes who played several sports reached the same skill level, which goes against Bracht's claim that one sport builds skill faster.")
    X(2, "The Corrin Lighthouse has stood on its cliff since 1854. Local historian Peter Ames believes it should be restored and opened to visitors, "
         "since it is one of the oldest buildings in the county.",
      "Engineer Sun Lee inspected the Corrin Lighthouse last year. She found that the cliff beneath it is wearing away quickly and warns that "
         "opening the building to visitors would be unsafe until the cliff is made stable.",
      RELATION, "Text 2 raises a safety concern about the plan proposed in Text 1.",
      "Text 2 gives historical details that confirm the date given in Text 1.|unsup",
      "Text 2 agrees with Text 1 that visitors should be welcomed right away.|opp",
      "Text 2 describes a different lighthouse from the one in Text 1.|irr",
      "Ames wants visitors; Lee warns that visits would be unsafe for now. Both texts are about the same lighthouse.")
    X(3, "Nutritionist Ana Ruiz says that eating breakfast helps students focus in morning classes. She points to a study in which students who ate "
         "breakfast scored higher on morning quizzes than students who did not.",
      "Nutritionist Keld Varn agrees that eating in the morning can help students concentrate. But he argues that what students eat matters more "
         "than when they eat it: a sugary pastry may help for an hour and then leave students tired.",
      SHARED, "Eating in the morning can help students concentrate in class.",
      "Sugary foods are the best choice for a student's breakfast.|opp",
      "Students who skip breakfast always do worse on morning quizzes.|ovr",
      "When a meal is eaten matters more than what it contains.|rev",
      "Ruiz says breakfast helps focus, and Varn 'agrees that eating in the morning can help students concentrate.'")
    X(2, "Architect Della Marsh believes that flat roofs are a poor choice for homes in rainy regions, because water collects on them and leaks into "
         "the building.",
      "Builder Jorn Aske has put flat roofs on dozens of houses in the rainy town of Wellby. He says that leaks happen only when such roofs are "
         "built perfectly level. A roof that slopes just slightly, too little to notice from the street, lets rain drain away.",
      RESPOND.format(who="Aske", claim="Marsh's view"),
      "By saying that flat roofs can work in rainy places if built with a slight slope.",
      "By agreeing that flat roofs should never be built in places with heavy rain.|opp",
      "By saying that roof leaks are caused mainly by poor building materials.|unsup",
      "By arguing that rainy regions get less rain than most people believe.|irr",
      "Aske has built many flat roofs in a rainy town and says a slight slope stops leaks, so he would say Marsh's concern can be solved.")
    X(3, "For decades, scientists believed that the Varro beetle ate only the leaves of the silver oak. Guidebooks still describe the beetle as "
         "completely dependent on this one tree.",
      "In 2021, ecologist Hana Iles spent a summer watching Varro beetles in the Pellan Forest. When silver oaks were scarce, she saw the beetles "
         "feeding on the leaves of three other kinds of trees.",
      RELATION, "Text 2 presents observations that challenge the belief described in Text 1.",
      "Text 2 explains why the belief described in Text 1 was first formed by scientists.|unsup",
      "Text 2 gives new observations that fully confirm the belief in Text 1.|opp",
      "Text 2 describes the full life cycle of the beetle discussed in Text 1.|unsup",
      "Text 1 says the beetle eats only silver oak; Text 2 reports it eating three other trees, which challenges that belief.")
    X(2, "Teacher Rosa Pike believes that learning to play an instrument teaches children patience, since progress comes slowly and only with daily "
         "practice.",
      "Music instructor Theo Banks agrees that regular practice is essential. However, he thinks that group lessons work better than private ones, "
         "because children enjoy learning alongside their friends.",
      SHARED, "Regular practice is an important part of learning an instrument.",
      "Private music lessons are better for children than group lessons.|opp",
      "Children should begin music lessons at a very young age.|unsup",
      "Learning an instrument is mostly a way to make new friends.|ovr",
      "Pike stresses daily practice, and Banks 'agrees that regular practice is essential.' Only Banks discusses group lessons.")
    X(3, "Many city planners claim that adding bike lanes hurts local shops. When a bike lane replaces parking spaces, they argue, drivers stop "
         "visiting the shops on that street.",
      "When the city of Arnholt added bike lanes on Mill Street, economist Pia Rand tracked sales at the street's 40 shops. In the following year, "
         "total sales rose by 8 percent. Rand found that cyclists visited the shops more often than drivers did.",
      RESPOND.format(who="Rand", claim="the planners' claim"),
      "By pointing out that sales on one street went up after bike lanes were added.",
      "By agreeing that shops lose business when parking spaces are taken away.|opp",
      "By arguing that drivers visit shops more often than cyclists usually do.|rev",
      "By suggesting that planners should remove parking from every city street.|unsup",
      "Sales rose 8 percent after the lanes were added, the opposite of what the planners predict. Rand found cyclists visited more often, not less.")
    X(2, "The novel The Copper Plain, by Ilse Moran, is often praised for its descriptions of desert life. Critic Abel Tan calls it \"the most realistic "
         "desert novel ever written.\"",
      "Critic Vera Holm admires the language of The Copper Plain. However, she points out that Moran never visited a desert and that several details "
         "in the novel, such as rain falling in the wrong season, are inaccurate.",
      RELATION, "Text 2 questions the claim in Text 1 that the novel is highly realistic.",
      "Text 2 agrees with Text 1 that the novel is accurate in every single detail.|opp",
      "Text 2 explains how Moran studied deserts before writing the novel.|opp",
      "Text 2 compares The Copper Plain with other novels set in deserts.|unsup",
      "Tan calls the novel the most realistic; Holm lists inaccurate details, which questions that claim. She says Moran never visited a desert.")
    return e.items


def central() -> list[dict]:
    e = Entries("RW-IAI-01", "RW-IAI1", 7304, start=START)

    def C(d: int, stim: str, ok: str, w1: str, w2: str, w3: str, expl: str, stem: str = MAIN) -> None:
        e.add(d, stem, ok, [_w(w) for w in (w1, w2, w3)], expl, stimulus=stim)

    C(2, "Shopkeepers in the village of Orla used to close at noon every Wednesday. When a large supermarket opened nearby in 2018, most of them "
         "began staying open all week so that they would not lose customers. Now only the bakery still closes on Wednesday afternoons.",
      "Most Orla shops changed their hours after a supermarket opened nearby.",
      "The bakery has become the most popular shop in the village of Orla.|unsup",
      "The new supermarket near Orla closes early every Wednesday afternoon.|unsup",
      "Shoppers in Orla now prefer the supermarket to the shops in the village.|unsup",
      "The text is about the shops dropping their Wednesday closing because of the supermarket. The bakery is the one exception.")
    C(3, "Researcher Kemi Dale studied how well people remember a list of 20 words. Those who said the words aloud while studying remembered about "
         "six more words a day later than those who read silently. Dale believes that speaking adds a second way of storing the words: people "
         "remember both seeing them and saying them.",
      "Saying words aloud while studying seems to help people remember them.",
      "Reading silently is the best way for people to study a list of words.|opp",
      "Most people can remember only six words from a list of twenty words.|unsup",
      "Dale's study tested how well people remember pictures as well as words.|unsup",
      "Speakers remembered more words, and Dale explains why. The text does not say how many words people recall in total.")
    C(2, _lit("Owen has just moved to a new city.",
              "Owen unpacked the last box and looked around the small apartment. The walls were bare, and the only chair was the one he had carried "
              "up the stairs himself. Through the window he could hear voices from the street, laughter, a dog barking. He did not know a single "
              "person here yet. Still, he smiled, opened the window wider and let the noise of the city in."),
      "Although Owen is alone in a new place, he feels hopeful about it.",
      "Owen regrets moving and wants to return to his old home soon.|opp",
      "Owen is annoyed by the noise coming up from the street below.|opp",
      "Owen has many friends in the city who will visit him soon.|unsup",
      "He knows no one yet, but he smiles and opens the window wider to let the city in: a hopeful response.")
    C(3, "The Tamsin Glacier in the northern Lirra Range has shrunk by about a third since 1950. Hydrologist Jun Park points out that the glacier "
         "supplies most of the summer water for three valley towns. As it melts away, Park warns, those towns may face water shortages in dry "
         "summers unless they find new sources.",
      "A shrinking glacier may leave nearby towns short of water in summer.",
      "The Tamsin Glacier has grown by about a third since the year 1950.|opp",
      "Three valley towns near the glacier have already run out of water.|ovr",
      "Jun Park studies how glaciers form high in mountain ranges.|unsup",
      "The glacier is shrinking, and Park warns the towns that depend on it may run short. He says 'may face', not that they already have.")
    C(2, "Many people think of crows as pests, but the crows in the town of Fallow have become helpers. A local program has trained the birds to "
         "drop litter into special bins in exchange for peanuts. In the program's first year, the crows collected more than 5,000 bottle caps from "
         "the town's parks.",
      "Crows in Fallow have been trained to help clean up the town's parks.",
      "Crows are pests that cause damage to the parks in most towns.|opp",
      "Children in Fallow are paid to pick up bottle caps in the parks.|unsup",
      "Peanuts are the favorite food of the crows that live in Fallow.|unsup",
      "The text is about crows trained to collect litter. The pest view is mentioned only to be contrasted.")
    C(3, _lit("Rosa's grandmother is teaching her to make bread.",
              "\"Not yet,\" said Grandmother, as Rosa reached to take the dough from the bowl. \"Feel it first.\" Rosa pressed a finger into it. The "
              "dough was sticky and cold. Grandmother added a handful of flour and folded it in, then folded it again, slowly, as if there were "
              "nothing else in the world to do. \"Now,\" she said. Rosa pressed again, and this time the dough sprang back."),
      "Grandmother shows Rosa that making bread takes patience and care.",
      "Rosa is already better at making bread than her grandmother is.|unsup",
      "Grandmother grows impatient with how slowly Rosa is learning.|opp",
      "Rosa and her grandmother are baking bread for a family holiday.|unsup",
      "Grandmother stops Rosa, works the dough slowly and lets her feel the change: a lesson in patience and care.")
    C(2, "In 2020, the town of Lowick replaced its streetlights with lamps that point light straight down instead of in every direction. The new "
         "lamps use less electricity. They also keep light from spilling into the sky, and residents report that they can now see far more stars "
         "at night.",
      "Lowick's new streetlights save power and make the stars easier to see.",
      "Lowick's residents asked the town council for much brighter streetlights.|unsup",
      "Lowick's old streetlights used less electricity than the new ones.|opp",
      "Lowick has long been famous for its views of the night sky.|unsup",
      "The text gives two benefits of the new lamps: less electricity and more visible stars.")
    C(3, "For years, the Westholm Zoo kept its otters in a single concrete pool. In 2017, the zoo built a new enclosure with a stream, rocks and "
         "plants. Keepers soon noticed changes: the otters spent more time swimming and searching for food, and they stopped pacing along the fence, "
         "a sign of stress in captive animals.",
      "The otters behaved in healthier ways after moving to a more natural home.",
      "Otters living in the wild spend most of their time pacing back and forth.|unsup",
      "The zoo's old concrete pool was too small for the otters to swim in.|unsup",
      "Keepers found it hard to feed the otters once they moved to the new space.|unsup",
      "In the new enclosure the otters swam and foraged more and stopped pacing, a stress sign.")
    C(2, "Writer Hal Brenner did not publish his first novel until he was 61. Before that, he worked for forty years as a postal carrier, and he says "
         "that walking the same route each day gave him time to imagine his characters. His novel, The Long Route, follows a mail carrier through "
         "a single day.",
      "Brenner's long career as a postal carrier helped shape his first novel.",
      "Brenner wrote several novels while he was still working as a carrier.|unsup",
      "Most novelists publish their first book well before the age of 40.|irr",
      "Brenner left his job early so that he could write books full time.|unsup",
      "His walks gave him time to imagine characters, and the novel is about a mail carrier. Nothing says he left early.")
    C(3, "Some people believe that houseplants clean indoor air. Engineer Dana Kroll tested this claim in an ordinary office. She found that it "
         "would take hundreds of plants in a single room to remove as much pollution as an open window or a simple fan removes in an hour.",
      "Houseplants do little to clean indoor air compared with fresh airflow.",
      "Houseplants are the most effective way to remove pollution from indoor air.|opp",
      "Kroll's office had too few windows for her to finish her test.|unsup",
      "Fans cost more to run in an office than a room full of plants.|unsup",
      "Hundreds of plants would be needed to match an open window or fan, so plants do little by comparison.")
    C(2, "The first Ferrel Street Library was a single room above a shoe shop. It opened in 1902 with 300 books donated by local families. As more "
         "people used it, the town raised money for a building of its own, and by 1930 the library held more than 20,000 books.",
      "The library grew from a small start into a large one.",
      "The shoe shop gave the library its first 300 books in 1902.|unsup",
      "The library closed after its single room became too small.|unsup",
      "Local families stopped giving books to the library after 1930.|unsup",
      "From one room and 300 books to its own building and 20,000 books: the text traces the library's growth.")
    C(3, _lit("Mr. Halloran has run a small hardware shop for many years.",
              "Mr. Halloran knew every drawer in the shop by heart. When a customer asked for a brass hinge or a small washer, he did not need to "
              "look; his hand went straight to the right drawer and came back with exactly the part. Younger clerks had tried to learn the system "
              "and given up. \"It's not written down anywhere,\" he liked to say, tapping his head. \"It's all up here.\""),
      "Mr. Halloran knows his shop so well that he can find any item at once.",
      "Mr. Halloran's shop is too messy for customers to find what they need.|opp",
      "The younger clerks have written down where every item in the shop is kept.|opp",
      "Mr. Halloran plans to retire soon and leave the shop to a younger clerk.|unsup",
      "His hand goes 'straight to the right drawer', and the system lives only in his head.")
    return e.items


def evidence() -> list[dict]:
    e = Entries("RW-IAI-02", "RW-IAI2", 7305, start=START)

    def F(d: int, stim: str, who: str, what: str, ok: str, w1: str, w2: str, w3: str, expl: str, weaken: bool = False) -> None:
        stem = (WEAKEN if weaken else SUPPORT).format(who=who, what=what)
        e.add(d, stem, ok, [_w(w) for w in (w1, w2, w3)], expl, stimulus=stim)

    F(2, "Gardener Ilse Brandt claims that tomato plants grown next to basil produce more fruit than tomato plants grown with no other plants nearby.",
      "Brandt", "claim",
      "In her garden, tomato plants beside basil gave about 20 percent more tomatoes than lone plants.",
      "Basil plants grown next to tomato plants grew taller than basil plants grown on their own.|irr",
      "Tomato plants grown on their own needed less water each week than tomato plants beside basil.|irr",
      "Tomato plants beside basil produced the same number of tomatoes as tomato plants grown alone.|opp",
      "The claim is about tomato yield. Only the 20 percent gain shows more fruit beside basil.")
    F(3, "Psychologist Ravi Moss hypothesizes that people remember a list of tasks better when they write the list by hand than when they type it.",
      "Moss", "hypothesis",
      "People who wrote lists by hand recalled more of the tasks a day later than people who typed them.",
      "People who typed their lists finished making them faster than people who wrote them by hand.|irr",
      "People recalled typed lists and handwritten lists equally well when they were tested a day later.|opp",
      "Most people said that they would rather type a list of tasks than write it out by hand.|irr",
      "Better recall after writing by hand is what the hypothesis predicts. Speed and preference say nothing about memory.")
    F(2, "Shop owner Lena Ortiz claims that playing slow music in her shop makes customers stay longer.",
      "Ortiz", "claim",
      "On days with slow music, customers stayed about as long as on days with no music.",
      "On days with slow music, customers stayed longer than on days with fast music.|opp",
      "Customers said that they liked the slow music more than they liked the fast music.|irr",
      "The shop sold more goods on weekend days than it sold on ordinary weekdays.|irr",
      "If slow music makes no difference to how long people stay, the claim is weakened. Longer stays with slow music would support it.",
      weaken=True)
    F(3, "Ecologist Tariq Bell hypothesizes that the gray finches on Arlo Island eat mainly seeds from the island's cactus plants.",
      "Bell", "hypothesis",
      "Most of the food remains found in gray finch nests on Arlo Island were cactus seeds.",
      "Gray finches on Arlo Island build their nests high in the branches of cactus plants.|irr",
      "The cactus plants on Arlo Island produce their flowers only during the spring.|irr",
      "Gray finches were seen eating insects far more often than they ate cactus seeds.|opp",
      "Food remains that are mostly cactus seeds show what the finches eat. Nesting in cactus is about where they live, not what they eat.")
    F(2, "Running coach Mina Park claims that runners on her team who stretch before running are injured less often than runners who do not.",
      "Park", "claim",
      "Over one season, team runners who stretched first had fewer injuries than those who did not.",
      "Team runners who stretched first ran slightly faster in races than those who did not.|irr",
      "Team runners who did not stretch first were injured less often than those who did.|opp",
      "Most of the runners on the team said they did not enjoy stretching before a run.|irr",
      "Fewer injuries among those who stretched supports the claim. Race speed and enjoyment are beside the point.")
    F(3, "Historian Aldo Reyes claims that the town of Cadrell was founded by people who made their living by fishing.",
      "Reyes", "claim",
      "The oldest objects found at Cadrell are farming tools; fishing gear appears a century later.",
      "Fishing nets and hooks have been found in the very oldest layers of the town of Cadrell.|opp",
      "Cadrell sits beside a river that has long been known for its large numbers of fish.|opp",
      "Many of the people who live in Cadrell today work in shops and in offices in the town.|irr",
      "If the founders left farming tools and no fishing gear, they probably were not fishers. Old nets would support the claim instead.",
      weaken=True)
    F(2, "Student researcher Lou Chen hypothesizes that bean plants grow taller when they receive more hours of light each day.",
      "Chen", "hypothesis",
      "Bean plants given 14 hours of light a day grew taller than bean plants given 8 hours.",
      "Bean plants given 8 hours of light a day grew taller than bean plants given 14 hours.|opp",
      "Bean plants given 14 hours of light a day needed more water than the other plants.|irr",
      "All of the bean plants in Chen's study were grown in the same kind of potting soil.|irr",
      "More light and taller plants go together in the key. The reversed result would weaken the hypothesis.")
    F(3, "Librarian Jo Weller claims that the library's new Saturday story hour has brought more families to the library.",
      "Weller", "claim",
      "Family visits on Saturdays rose after story hour began, while visits on other days stayed the same.",
      "Most of the families who come to story hour live within walking distance of the library.|irr",
      "The children who attend story hour mostly borrow picture books when they visit the library.|irr",
      "Family visits on Saturdays were about the same before and after story hour began at the library.|opp",
      "A rise on Saturdays only, the day of story hour, points to story hour as the cause.")
    F(2, "Biologist Ana Silva hypothesizes that the pond snails in Fenwick Park are active mainly at night.",
      "Silva", "hypothesis",
      "Cameras recorded the snails moving and feeding mostly during daylight hours.",
      "Cameras recorded the snails moving and feeding mostly in the hours after sunset.|opp",
      "The pond snails in Fenwick Park are smaller than the snails found in other parks.|irr",
      "Several kinds of birds that live in the park are known to feed on the pond snails.|irr",
      "Snails active mostly in daylight go against the idea that they are active mainly at night.",
      weaken=True)
    F(3, "Economist Bea Holt claims that the new train line between Marsh City and Pell has made it easier for Pell residents to work in Marsh City.",
      "Holt", "claim",
      "Since the line opened, the number of Pell residents with jobs in Marsh City has nearly doubled.",
      "Since the line opened, train tickets between the two cities have become much more expensive to buy.|irr",
      "Since the line opened, fewer Pell residents have held jobs in Marsh City than before.|opp",
      "Since the line opened, many Marsh City residents have visited Pell to shop on weekends.|irr",
      "Far more Pell residents working in Marsh City fits the claim that the line made it easier.")
    return e.items


def quantitative() -> list[dict]:
    e = Entries("RW-IAI-03", "RW-IAI3", 7306, start=START)

    def Q(d: int, intro: str, rows: list[list[str]], stem: str, ok: str, w1: str, w2: str, w3: str, expl: str) -> None:
        e.add(d, stem, ok, [_w(w) for w in (w1, w2, w3)], expl, stimulus=intro + "\n\n" + table(rows))

    # 1. more trees, cooler parks
    parks = {"Alder Park": (60, 27), "Birch Park": (40, 29), "Cedar Park": (20, 31)}
    assert max(parks, key=lambda k: parks[k][0]) == min(parks, key=lambda k: parks[k][1]) == "Alder Park"
    assert min(parks, key=lambda k: parks[k][0]) == max(parks, key=lambda k: parks[k][1]) == "Cedar Park"
    Q(2, "City planner Rhea Mund claims that, in her city, parks with more tree cover are cooler on summer afternoons. The table shows data for "
         "three city parks.",
      [["Park", "Tree cover (%)", "Afternoon temperature (°C)"]] + [[k, str(v[0]), str(v[1])] for k, v in parks.items()],
      T_SUPPORT.format(who="Mund", what="claim"),
      "The park with the most tree cover was coolest, and the one with the least was warmest.",
      "Birch Park had 40 percent tree cover and an afternoon temperature of 29 degrees Celsius.|data",
      "Cedar Park had the highest afternoon temperature of the three parks in the table.|data",
      "Alder Park had the highest afternoon temperature of the three parks in the table.|misread",
      "The claim links tree cover and temperature, so the answer must compare both: most cover, coolest; least cover, warmest.")

    # 2. complete: best-selling fruit
    fruit = {"Apples": 340, "Pears": 210, "Plums": 415, "Peaches": 180}
    assert max(fruit, key=fruit.get) == "Plums"
    Q(2, "The Dunleigh farmers' market recorded how many pounds of four fruits it sold in one week. The fruit that sold the most that week "
         "was _______",
      [["Fruit", "Pounds sold"]] + [[k, str(v)] for k, v in fruit.items()],
      T_COMPLETE, "plums, with 415 pounds sold.",
      "apples, with 340 pounds sold.|misread",
      "peaches, with 180 pounds sold.|misread",
      "pears, with 210 pounds sold.|misread",
      "Plums (415) sold more than apples (340), pears (210) or peaches (180).")

    # 3. weaken: books read and vocabulary
    vocab = {"Group A": (5, 62), "Group B": (10, 70), "Group C": (15, 66), "Group D": (20, 78)}
    assert vocab["Group C"][0] > vocab["Group B"][0] and vocab["Group C"][1] < vocab["Group B"][1]
    assert vocab["Group D"] == max(vocab.values()) and vocab["Group A"] == min(vocab.values())
    Q(3, "Teacher Olu Grant claims that, among his students, a group that reads more books per year always has a higher average vocabulary score "
         "than a group that reads fewer. The table shows data for four reading groups.",
      [["Group", "Books read per year", "Average vocabulary score"]] + [[k, str(v[0]), str(v[1])] for k, v in vocab.items()],
      T_WEAKEN.format(who="Grant", what="claim"),
      "Group C read more books per year than Group B but had a lower vocabulary score.",
      "Group D read the most books per year and had the highest vocabulary score.|opp",
      "Group A read the fewest books per year and had the lowest vocabulary score.|opp",
      "Group B read 10 books per year and had an average vocabulary score of 70.|data",
      "Group C (15 books, 66) against Group B (10 books, 70) breaks the 'always' pattern. Groups A and D fit the claim.")

    # 4. complete: only species that fell
    birds = {"Robins": (120, 150), "Wrens": (80, 95), "Larks": (60, 42), "Finches": (200, 230)}
    fell = [k for k, v in birds.items() if v[1] < v[0]]
    assert fell == ["Larks"]
    assert birds["Finches"][0] == max(v[0] for v in birds.values()) and birds["Finches"][1] == max(v[1] for v in birds.values())
    Q(3, "Volunteers counted four kinds of birds in Hollins Wood in 2015 and again in 2023. Most counts rose between the two years. The only kind of "
         "bird whose count fell was _______",
      [["Bird", "Count, 2015", "Count, 2023"]] + [[k, str(v[0]), str(v[1])] for k, v in birds.items()],
      T_COMPLETE, "larks, which fell from 60 to 42.",
      "finches, which rose from 200 to 230.|misread",
      "wrens, which rose from 80 to 95.|misread",
      "robins, which rose from 120 to 150.|misread",
      "Only larks went down (60 to 42); robins, wrens and finches all rose.")

    # 5. support: riders rose each year after evening service
    riders = {"2020": 2100, "2021": 2600, "2022": 3000, "2023": 3400}
    assert riders["2021"] < riders["2022"] < riders["2023"] and riders["2020"] == min(riders.values())
    Q(2, "Transit officer Gil Ruano claims that weekly ridership on the Line 4 bus rose every year after the line added evening service in 2021.",
      [["Year", "Weekly riders on Line 4"]] + [[k, f"{v:,}"] for k, v in riders.items()],
      T_SUPPORT.format(who="Ruano", what="claim"),
      "Weekly riders rose from 2,600 in 2021 to 3,000 in 2022 and then to 3,400 in 2023.",
      "Weekly riders numbered 2,100 in 2020, the lowest of the four years in the table.|data",
      "Weekly riders fell from 2,600 in 2021 to 2,100 in 2022, after evening service began.|misread",
      "Weekly riders numbered about the same in 2022 as they did in 2023 on Line 4.|misread",
      "The claim is about each year after 2021: 2,600, 3,000, 3,400 shows a rise every year.")

    # 6. complete: driest month
    rain = {"April": 82, "May": 64, "June": 41, "July": 55}
    assert min(rain, key=rain.get) == "June"
    Q(2, "A weather station in the town of Dorran recorded rainfall from April to July. Of these four months, the month with the least rainfall "
         "was _______",
      [["Month", "Rainfall (millimeters)"]] + [[k, str(v)] for k, v in rain.items()],
      T_COMPLETE, "June, with 41 millimeters.",
      "July, with 55 millimeters.|misread",
      "April, with 82 millimeters.|misread",
      "May, with 64 millimeters.|misread",
      "June had 41 millimeters, less than April (82), May (64) or July (55).")

    # 7. support: rainwater plants taller each week
    growth = {"Week 2": (6, 5), "Week 4": (12, 10), "Week 6": (19, 15)}
    assert all(v[0] > v[1] for v in growth.values())
    Q(3, "Student Ezra Paul grew two groups of pea plants, one watered with rainwater and one with tap water. He claims that the rainwater plants "
         "grew taller than the tap water plants throughout the study.",
      [["Week", "Average height, rainwater (cm)", "Average height, tap water (cm)"]] + [[k, str(v[0]), str(v[1])] for k, v in growth.items()],
      T_SUPPORT.format(who="Paul", what="claim"),
      "At each of the three weeks measured, the rainwater plants were taller on average.",
      "The tap water plants grew from 5 centimeters to 15 centimeters over six weeks.|data",
      "At week 4, the tap water plants were taller than the rainwater plants on average.|misread",
      "Both groups of pea plants were measured at week 2, week 4 and week 6 of the study.|data",
      "The claim is 'throughout': rainwater plants led at week 2 (6 to 5), week 4 (12 to 10) and week 6 (19 to 15).")

    # 8. weaken: evening classes always more popular
    classes = {"Painting": (14, 22), "Cooking": (18, 25), "Pottery": (20, 12)}
    exceptions = [k for k, v in classes.items() if v[0] > v[1]]
    assert exceptions == ["Pottery"] and classes["Cooking"][1] == max(v[1] for v in classes.values())
    Q(2, "The manager of the Rook Street community center claims that evening classes there always attract more sign-ups than morning classes.",
      [["Class", "Morning sign-ups", "Evening sign-ups"]] + [[k, str(v[0]), str(v[1])] for k, v in classes.items()],
      T_WEAKEN.format(who="the manager", what="claim"),
      "Pottery had 20 morning sign-ups but only 12 evening sign-ups.",
      "Cooking had 25 evening sign-ups, the most of any of the classes.|opp",
      "Painting had more evening sign-ups than morning sign-ups.|opp",
      "Cooking had 18 sign-ups for its morning class this term.|data",
      "Pottery drew more people in the morning (20) than the evening (12), so evening classes do not always attract more.")

    # 9. complete: most plastic
    recyc = {"4A": (30, 18), "4B": (42, 12), "4C": (25, 21)}
    assert max(recyc, key=lambda k: recyc[k][0]) == "4B" and max(recyc, key=lambda k: recyc[k][1]) == "4C"
    Q(3, "Three classes at Hobb School collected paper and plastic for recycling. Class 4B collected the most paper, but the class that collected "
         "the most plastic was _______",
      [["Class", "Paper (kg)", "Plastic (kg)"]] + [[k, str(v[0]), str(v[1])] for k, v in recyc.items()],
      T_COMPLETE, "Class 4C, with 21 kilograms of plastic.",
      "Class 4B, with 42 kilograms of paper.|data",
      "Class 4A, with 18 kilograms of plastic.|misread",
      "Class 4B, with 12 kilograms of plastic.|misread",
      "Plastic: 4A 18, 4B 12, 4C 21. The statement asks about plastic, so 4C, not 4B's paper total.")

    # 10. support: umbrellas and rainy days
    umb = {"Week 1": (1, 8), "Week 2": (5, 31), "Week 3": (0, 4), "Week 4": (3, 19)}
    assert max(umb, key=lambda k: umb[k][0]) == max(umb, key=lambda k: umb[k][1]) == "Week 2"
    assert min(umb, key=lambda k: umb[k][0]) == min(umb, key=lambda k: umb[k][1]) == "Week 3"
    assert umb["Week 3"][0] < umb["Week 1"][0]
    Q(3, "Shop owner Pia Lund claims that her shop sells more umbrellas in weeks with more rainy days. The table shows her records for four weeks.",
      [["Week", "Rainy days", "Umbrellas sold"]] + [[k, str(v[0]), str(v[1])] for k, v in umb.items()],
      T_SUPPORT.format(who="Lund", what="claim"),
      "Week 2 had the most rainy days and the most sales; Week 3 had the fewest of both.",
      "Week 1 had one rainy day, and the shop sold 8 umbrellas during that week.|data",
      "Week 4 had more umbrella sales than any of the other three weeks in the table.|misread",
      "Week 3 had more rainy days than Week 1 had, and it also had more umbrella sales.|misread",
      "The rainiest week (5 days) sold the most (31), and the dry week sold the fewest (4), matching the claim.")
    return e.items


def inferences() -> list[dict]:
    e = Entries("RW-IAI-04", "RW-IAI4", 7307, start=START)

    def N(d: int, stim: str, ok: str, w1: str, w2: str, w3: str, expl: str) -> None:
        assert stim.endswith("_______"), stim[-30:]
        e.add(d, INFER, ok, [_w(w) for w in (w1, w2, w3)], expl, stimulus=stim)

    N(2, "The Dalby Theater sells out every Saturday show, but its Tuesday shows are usually half empty. To fill more seats, the manager plans to "
         "lower ticket prices for Tuesday shows only. If the plan works, the theater should see _______",
      "more people at its Tuesday shows.",
      "fewer people at its Saturday shows.|unsup",
      "higher prices for Saturday tickets.|unsup",
      "fewer Tuesday shows each month.|unsup",
      "The plan aims to fill Tuesday seats, so success means bigger Tuesday audiences.")
    N(3, "Sunflowers in Ida Rolf's test field grew well in the north half, which gets full sun all day. In the south half, a row of tall trees "
         "shades the ground every afternoon, and the sunflowers there were noticeably shorter. These results suggest that sunflowers _______",
      "grow best when they get sunlight for most of the day.",
      "grow much taller when they are planted near tall trees.|opp",
      "need less water in the shady parts of a field.|unsup",
      "grow equally well in full sun and in shade.|opp",
      "Full sun gave taller plants and afternoon shade gave shorter ones, so sunflowers do best with sun most of the day.")
    N(2, "The Rennick Library lets each person borrow up to five books at a time. Jonah already has five library books at home. So before he can "
         "borrow another book, Jonah must _______",
      "return at least one of the books he has.",
      "borrow four more books on the same day.|opp",
      "buy his own copy of the book at a store.|unsup",
      "ask the library to open earlier each day.|irr",
      "Jonah is at the five-book limit, so he must return one before borrowing another.")
    N(3, "Researchers put up two kinds of nest boxes in the Ashwell orchard, some with small entrance holes and some with large ones. Blue tits, "
         "which are small birds, nested in both kinds, but they raised far more chicks in the boxes with small holes, which larger birds and "
         "squirrels could not get into. The results suggest that blue tits are safest nesting _______",
      "where the entrance is too small for larger animals.",
      "where the entrance is wide enough for squirrels.|opp",
      "only in boxes placed high in very tall trees.|unsup",
      "in the same boxes as larger kinds of birds.|opp",
      "More chicks survived where larger birds and squirrels could not get in, so a small entrance keeps the nests safest.")
    N(2, "Kettle Lake freezes solid only in years when the temperature stays below zero for at least three weeks in a row. Last winter, the longest "
         "cold spell lasted just ten days. So last winter, Kettle Lake most likely _______",
      "did not freeze all the way through.",
      "froze solid for about three weeks.|opp",
      "froze much earlier than usual.|unsup",
      "held more fish than in most years.|irr",
      "Freezing solid needs three cold weeks; ten days falls short, so the lake did not freeze solid.")
    N(3, "Many early clocks in the town of Varrel were made by the Osk family. Every Osk clock has a small star stamped inside its case. A collector "
         "recently found a clock from Varrel with no star inside its case. This suggests that the collector's clock _______",
      "was probably not made by the Osk family.",
      "was made by the best Osk clockmaker.|opp",
      "is the oldest clock ever made in Varrel.|unsup",
      "was once owned by a member of the Osk family.|unsup",
      "Every Osk clock has the star, so a clock without one is probably not an Osk clock.")
    N(2, "Ms. Ferro's class voted on where to go for a field trip. The science museum got 12 votes, the zoo got 9 and the art gallery got 6. The "
         "class had agreed that the place with the most votes would be chosen, so the class will visit _______",
      "the science museum, which got 12 votes.",
      "the zoo, which got the second-most votes.|det",
      "the art gallery, which got the fewest votes.|det",
      "all three places on three different days.|unsup",
      "The most votes (12) went to the science museum, and the class agreed to go with the most votes.")
    N(3, "Archaeologists found seashells in a cave in the Ormand Hills, about 200 kilometers from the nearest coast. The shells come from a kind of "
         "snail that lives only in the sea, and they have small holes drilled through them, as if they had been strung together. The archaeologists "
         "suggest that the people who used the cave _______",
      "carried the shells inland from the coast or traded for them.",
      "found the shells in a small lake inside the cave itself.|opp",
      "ate these sea snails as their main source of food.|unsup",
      "drilled holes in the shells to help them float on water.|unsup",
      "Sea snails cannot live 200 kilometers inland, so the shells were brought there, by the cave's users or through trade.")
    N(2, "Plants in the Grell Desert get almost no rain for most of the year. Many of them have thick leaves that store water, and some have roots "
         "that spread wide just below the ground to catch what little rain falls. These features suggest that desert plants _______",
      "have ways of collecting and saving scarce water.",
      "need more rain than plants in most other regions.|unsup",
      "grow best in places that get heavy rainfall.|opp",
      "store most of their water in their flowers.|unsup",
      "Thick leaves store water and wide roots catch rain: both help the plants gather and keep scarce water.")
    N(3, "Chef Dario Lund noticed that his restaurant's soup sold out by 7 p.m. on cold evenings but was often left over on warm ones. When the "
         "weather report predicts a cold evening, Lund would therefore be wise to _______",
      "make more soup than he does for warm evenings.",
      "make less soup than he does for warm evenings.|opp",
      "stop serving any soup on cold evenings.|opp",
      "close the restaurant every night at 7 p.m.|unsup",
      "Soup runs out on cold evenings, so he should make more of it when cold weather is forecast.")
    return e.items


def transitions() -> list[dict]:
    e = Entries("RW-EOI-01", "RW-EOI1", 7308, start=START)

    def T(d: int, text: str, ok: str, w1: str, w2: str, w3: str, expl: str) -> None:
        assert "_______" in text
        e.add(d, TRN, ok, [(w, trn_trap(w, ok)) for w in (w1, w2, w3)], expl, stimulus=text)

    T(2, "The Arden Museum is closed every Monday so that staff can clean the galleries. _______ visitors who arrive on a Monday will find the doors "
         "locked.",
      "Therefore,", "However,", "For example,", "Similarly,", "Locked doors on Monday are a result of the Monday closing.")
    T(2, "Most owls hunt at night, using their sharp hearing to find mice in the dark. Hawks, _______ hunt during the day and rely mainly on their "
         "eyesight.",
      "by contrast,", "for example,", "as a result,", "similarly,", "Hawks hunt by day and by sight, the opposite of owls.")
    T(3, "The Pell River often floods in the spring, when snow melts in the hills. _______ in 2019 the river rose so high that it covered the main "
         "road into town for a week.",
      "For example,", "However,", "Instead,", "In contrast,", "The 2019 flood is an instance of the river's spring flooding.")
    T(2, "Mia had always wanted to learn to swim, and the town pool had just started offering free lessons. _______ she signed up for a class that "
         "same week.",
      "For this reason,", "Nevertheless,", "For instance,", "In comparison,", "Signing up follows from her wish and the free lessons.")
    T(3, "The new Vela phone is about 20 grams lighter than the old model. _______ its battery lasts four hours longer on a single charge.",
      "In addition,", "Instead,", "However,", "For example,", "A longer battery is a second improvement added to the lighter weight.")
    T(2, "Most of the students in Ms. Grey's class enjoyed the novel and finished it in a week. Ben, _______ found the story slow and gave up "
         "halfway through.",
      "however,", "for example,", "therefore,", "in addition,", "Ben's reaction contrasts with the rest of the class.")
    T(3, "Copper carries electricity very easily and does not rust the way iron does. _______ it is used for most of the wires inside homes.",
      "Consequently,", "Nonetheless,", "For instance,", "Likewise,", "Copper's use in wiring is a result of these properties.")
    T(2, "To make the bread, first mix the flour, salt and yeast in a large bowl. _______ add the warm water a little at a time, stirring as you go.",
      "Next,", "However,", "For example,", "In contrast,", "Adding water is the following step in the recipe.")
    T(3, "Some people believe that most sharks are dangerous to swimmers. _______ attacks on people are rare, and most kinds of sharks avoid humans "
         "altogether.",
      "In reality,", "As a result,", "Likewise,", "For example,", "The second sentence corrects the belief in the first.")
    T(2, "The Corner Bakery makes its bread fresh early every morning. Its cakes, _______ are baked the night before and iced in the morning.",
      "on the other hand,", "for example,", "therefore,", "in addition,", "Cakes made the night before contrast with bread made fresh each morning.")
    T(3, "The weather service predicted heavy snow for the whole weekend. _______ the town moved its winter craft fair from the square into the "
         "school gym.",
      "Thus,", "Still,", "Meanwhile,", "For instance,", "Moving the fair indoors is a result of the snow forecast.")
    T(2, "Ravi studied for two hours every evening in the weeks before the history test. _______ he earned the highest score in his class.",
      "As a result,", "Instead,", "By contrast,", "For example,", "The high score follows from the studying.")
    T(3, "The Lorne Trail is only three kilometers long. _______ it is one of the hardest hikes in the park, because it climbs steeply the whole "
         "way to the top.",
      "Even so,", "Therefore,", "For example,", "Likewise,", "Being hard despite being short is a contrast, so a concession is needed.")
    T(3, "Grandmother Rae spent most of her life in the small town where she was born and had never been on a plane. _______ at the age of 75, she "
         "flew to Peru to see the mountains she had read about for years.",
      "Then,", "Similarly,", "For example,", "Therefore,", "The trip comes after, and breaks from, a life spent at home: a move in time.")
    return e.items


def synthesis() -> list[dict]:
    e = Entries("RW-EOI-02", "RW-EOI2", 7309, start=START)

    def S(d: int, goal: str, notes: list[str], ok: str, w1: str, w2: str, w3: str, expl: str) -> None:
        stim = NOTES_INTRO + "\n".join(f"- {n}" for n in notes)
        e.add(d, SYNTH.format(goal=goal), ok, [_w(w) for w in (w1, w2, w3)], expl, stimulus=stim)

    S(2, "The student wants to state when the Harwood Bridge was completed.",
      ["The Harwood Bridge crosses the Tamm River.", "Construction began in 1931.", "The bridge was completed in 1934.",
       "It is 410 meters long.", "It carries both cars and trains."],
      "The Harwood Bridge, which crosses the Tamm River, was completed in 1934.",
      "Construction of the Harwood Bridge over the Tamm River began in 1931.|goal",
      "The Harwood Bridge, which is 410 meters long, crosses the Tamm River.|goal",
      "The Harwood Bridge over the Tamm River carries both cars and trains.|goal",
      "Only the key gives the completion year, 1934. The year 1931 is when building began.")
    S(3, "The student wants to emphasize a similarity between the two animals.",
      ["The dune fox lives in the Orra Desert.", "The crag fox lives in the Kelt Mountains.", "Both foxes have very large ears.",
       "The dune fox has pale yellow fur.", "The crag fox has thick white fur."],
      "Though one lives in a desert and one in mountains, both foxes have very large ears.",
      "The dune fox lives in the Orra Desert, while the crag fox lives in the Kelt Mountains.|goal",
      "The dune fox has pale yellow fur, but the crag fox has thick white fur.|goal",
      "The crag fox, which has thick white fur, lives high in the Kelt Mountains.|goal",
      "Large ears are the one shared feature. The other choices state differences or describe one fox.")
    S(2, "The student wants to introduce the novel Harbor Lights to an audience unfamiliar with it.",
      ["Harbor Lights is a novel by Ines Carro.", "It was published in 2016.", "It tells the story of a fishing family in a small port.",
       "It won the Brell Prize.", "Carro grew up in a fishing village."],
      "Harbor Lights, a 2016 novel by Ines Carro, tells the story of a fishing family.",
      "Ines Carro, who grew up in a fishing village, later went on to win the Brell Prize.|goal",
      "Harbor Lights won the Brell Prize, and its author grew up by the sea.|goal",
      "Carro's prize-winning novel was first published in the year 2016.|goal",
      "An introduction for new readers names the novel, its author and what it is about. The other choices leave out the title or the story.")
    S(3, "The student wants to emphasize how much the town's population grew.",
      ["The town of Ravel was founded in 1880.", "In 1900, its population was 1,200.", "A railroad station opened there in 1905.",
       "By 1930, its population was 15,000.", "Ravel is now known for its furniture factories."],
      "Ravel's population grew from 1,200 in 1900 to 15,000 by 1930.",
      "Ravel, which was founded in 1880, opened a railroad station in 1905.|goal",
      "Ravel, now known for its furniture factories, was founded in 1880.|goal",
      "In 1900, the town of Ravel had a population of about 1,200.|goal",
      "Showing growth takes two population figures: 1,200 and 15,000.")
    S(2, "The student wants to explain the purpose of the Green Roofs program.",
      ["The Green Roofs program began in the city of Tolby in 2015.", "It pays building owners to grow plants on their roofs.",
       "Its purpose is to reduce flooding by soaking up rainwater.", "So far, 140 roofs have joined the program."],
      "Tolby's Green Roofs program aims to reduce flooding by soaking up rainwater.",
      "Tolby's Green Roofs program, which began in 2015, now includes 140 roofs.|goal",
      "The program pays Tolby's building owners to grow plants on their roofs.|goal",
      "Since 2015, 140 roofs in the city of Tolby have joined the program.|goal",
      "Only the key gives the purpose, reducing flooding. The others give dates, numbers or how the program works.")
    S(3, "The student wants to contrast the sizes of the two paintings.",
      ["Morning Field was painted by Lu Hart in 1902.", "Evening Field was painted by Lu Hart in 1904.", "Morning Field is 30 centimeters wide.",
       "Evening Field is 2 meters wide.", "Both paintings show the same wheat field."],
      "Morning Field is only 30 centimeters wide, but Evening Field is 2 meters wide.",
      "Lu Hart painted Morning Field in 1902 and then painted Evening Field two years later.|goal",
      "Morning Field and Evening Field both show the very same wheat field.|goal",
      "Evening Field, which Lu Hart painted in 1904, is a full 2 meters wide.|goal",
      "A size contrast needs both widths, 30 centimeters and 2 meters.")
    S(2, "The student wants to present the study's main finding.",
      ["Researcher Hanna Ober studied 50 schools.", "She measured how often students ate vegetables at lunch.",
       "Students at schools with gardens ate vegetables more often than students at schools without gardens.",
       "The study lasted two years."],
      "Ober found that students at schools with gardens ate vegetables more often.",
      "Ober studied 50 schools over a period of two years to learn about lunch.|goal",
      "Ober measured how often students ate vegetables at lunch in all 50 of the schools.|goal",
      "Hanna Ober is a researcher whose study of schools lasted two years.|goal",
      "The finding is what Ober found: more vegetables eaten at schools with gardens. The others describe the study's design.")
    S(3, "The student wants to explain why the museum moved.",
      ["The Kell Toy Museum opened in a small house in 1975.", "By 2010, its collection had grown to more than 8,000 toys.",
       "The house had room to display only 500 toys.", "In 2012, the museum moved to a former bank building."],
      "With room for only 500 of its 8,000 toys, the museum moved in 2012.",
      "The Kell Toy Museum opened in a small house in 1975 and moved in 2012.|goal",
      "In 2012, the Kell Toy Museum moved into a former bank building.|goal",
      "By 2010, the Kell Toy Museum's collection had over 8,000 toys.|goal",
      "The reason is the space problem: 8,000 toys and room for 500. The other choices give dates or one figure without the cause.")
    S(2, "The student wants to identify the sport that Oda Brenn is known for.",
      ["Oda Brenn was born in Norvik in 1990.", "She is a champion rower.", "She won three national titles.", "She now coaches young athletes."],
      "Oda Brenn, who was born in Norvik in 1990, is a champion rower.",
      "Oda Brenn was born in the town of Norvik in the year 1990.|goal",
      "Oda Brenn won three national titles over the course of her career.|goal",
      "Oda Brenn, who was born in 1990, now coaches young athletes.|goal",
      "Only the key names her sport, rowing.")
    S(3, "The student wants to emphasize the age of the tree.",
      ["The Elder Oak stands in Wendle Park.", "Scientists estimate that it is about 900 years old.", "It is 28 meters tall.",
       "Visitors leave notes in a box near its trunk."],
      "Scientists estimate that the Elder Oak in Wendle Park is about 900 years old.",
      "The Elder Oak, which stands in Wendle Park, is about 28 meters tall.|goal",
      "Visitors to Wendle Park leave notes in a box near the Elder Oak's trunk.|goal",
      "The Elder Oak is a 28-meter tree that stands in the middle of Wendle Park.|goal",
      "Only the key gives the tree's age. Height and the note box do not.")
    S(2, "The student wants to describe what the device does.",
      ["The Aqua Pen was invented by Rina Coll.", "It was released in 2021.", "It tests water for harmful bacteria in two minutes.",
       "It costs about $40."],
      "The Aqua Pen tests water for harmful bacteria in just two minutes.",
      "The Aqua Pen, which was invented by Rina Coll, was released in 2021.|goal",
      "The Aqua Pen, which was released in 2021, costs about $40.|goal",
      "Rina Coll invented the Aqua Pen, which sells for about $40.|goal",
      "What the device does is test water for bacteria. Inventor, date and price do not say what it does.")
    senn, abel = 320, 140
    assert senn > 2 * abel
    S(3, "The student wants to compare the lengths of the two rivers.",
      ["The Senn River flows through the provinces of Halm and Dorr.", f"It is {senn} kilometers long.", "The Abel River flows through Halm only.",
       f"It is {abel} kilometers long.", "Both rivers empty into Lake Vore."],
      f"At {senn} kilometers, the Senn River is more than twice as long as the Abel.",
      "Both the Senn River and the Abel River empty into the waters of Lake Vore.|goal",
      "The Senn River flows through Halm and Dorr, while the Abel flows through Halm.|goal",
      f"The Abel River, which is {abel} kilometers long, flows only through Halm.|goal",
      f"A comparison of length needs both rivers' lengths: {senn} is more than twice {abel}.")
    return e.items


def boundaries() -> list[dict]:
    e = Entries("RW-SEC-01", "RW-SEC1", 7310, start=START)

    def B(d: int, text: str, ok: str, w1: str, w2: str, w3: str, expl: str) -> None:
        assert "_______" in text
        e.add(d, CONV, ok, [(w, "punct") for w in (w1, w2, w3)], expl, stimulus=text)

    B(2, "The farmers' market in Tilby opens at 8 a.m. every _______ it closes at noon.",
      "Saturday;", "Saturday,", "Saturday", "Saturday, which",
      "Two independent clauses need a semicolon. A comma alone splices them, and no mark runs them together.")
    B(2, "The museum's newest _______ a whale skeleton found on Garra Beach, draws large crowds every weekend.",
      "exhibit,", "exhibit", "exhibit;", "exhibit:",
      "The phrase 'a whale skeleton found on Garra Beach' is set off by a pair of commas; one follows 'Beach', so one must come before it.")
    B(3, "Before the storm _______ the sailors tied down everything on the deck.",
      "arrived,", "arrived;", "arrived.", "arrived:",
      "An introductory 'Before' clause is followed by a comma. A semicolon, period or colon would leave it as a fragment.")
    B(2, "Jana packed three things for the long _______ water, a map and a warm jacket.",
      "hike:", "hike;", "hike", "hike that",
      "A colon after a complete clause introduces the list it announces.")
    B(3, "The old Tamsey mill closed in _______ today, it houses a café and a small museum.",
      "1985;", "1985,", "1985", "1985 that",
      "Two independent clauses need a semicolon; a comma alone makes a comma splice.")
    B(2, "Tomas, the team's _______ scored the winning goal in the final minute of the game.",
      "captain,", "captain", "captain;", "captain:",
      "'The team's captain' is set off by commas; the opening comma after 'Tomas' needs a closing one.")
    B(3, "The park ranger gave every hiker the same important _______ never feed the bears.",
      "rule:", "rule,", "rule", "rule, that",
      "A colon after a complete clause introduces the rule itself.")
    B(2, "The kittens were born on a rainy _______ by the next morning, all five were drinking milk.",
      "night;", "night,", "night", "night that",
      "Each side is a complete sentence, so a semicolon is needed between them.")
    B(3, "When the school bell _______ the students packed up their books and left the room.",
      "rang,", "rang;", "rang.", "rang:",
      "A comma follows the introductory 'When' clause; other marks cut it off as a fragment.")
    B(2, "The bakery on Elm Street, which opened last _______ already has a line out the door each morning.",
      "spring,", "spring", "spring;", "spring:",
      "The 'which' clause opens with a comma, so it must close with one before the verb 'has'.")
    B(3, "Many desert animals sleep during the hot _______ they come out to hunt when the air cools at night.",
      "day;", "day,", "day", "day, then",
      "Two independent clauses need a semicolon; a comma, with or without 'then', makes a comma splice.")
    B(2, "Ava's favorite _______ the one about a lost dog finding its way home, was written by her grandfather.",
      "story,", "story", "story;", "story:",
      "The phrase 'the one about a lost dog finding its way home' is closed by a comma, so it must open with one.")
    B(3, "While studying frogs in the far north, the scientists noticed something _______ the frogs could survive being frozen for weeks.",
      "surprising:", "surprising,", "surprising", "surprising and",
      "A colon after the complete clause introduces what the surprising thing was.")
    B(2, "Our neighbor, Mr. _______ grows tomatoes, beans and squash in his backyard every summer.",
      "Okafor,", "Okafor", "Okafor;", "Okafor:",
      "'Mr. Okafor' is set off by commas because it follows 'Our neighbor'; the closing comma is needed.")
    B(3, "Lake Arno is the deepest lake in the _______ in some places, it is more than 300 meters deep.",
      "region;", "region,", "region", "region that",
      "Two independent clauses need a semicolon; a comma alone creates a comma splice.")
    return e.items


def form() -> list[dict]:
    e = Entries("RW-SEC-02", "RW-SEC2", 7311, start=START)

    def F(d: int, text: str, ok: str, w1: str, w2: str, w3: str, expl: str) -> None:
        e.add(d, CONV, ok, [_w(w) for w in (w1, w2, w3)], expl, stimulus=text)

    F(2, "The box of old family photographs _______ on the top shelf of the hall closet.",
      "sits", "sit|agr", "are sitting|agr", "have sat|agr", "The subject is the singular 'box', not the nearer plural 'photographs'.")
    F(2, "Yesterday afternoon, Mia _______ her bike to the library and back.",
      "rode", "rides|tense", "will ride|tense", "is riding|tense", "'Yesterday' calls for the past tense.")
    F(3, "The players on the visiting team _______ tired after their long bus ride from the coast.",
      "were", "was|agr", "is|agr", "has been|agr", "The subject is the plural 'players', not 'team'.")
    F(2, "The cat stretched out in the sun and slowly licked _______ paws.",
      "its", "it's|word", "their|agr", "its'|word", "The singular 'cat' takes the possessive 'its'; 'it's' means 'it is'.")
    F(3, "On Saturday, the class planted trees, cleaned the beach and _______ signs about recycling.",
      "painted", "painting|par", "to paint|par", "had painted|tense", "The list keeps the simple past: planted, cleaned, painted.")
    F(2, "The two _______ bicycles were parked side by side outside the school gate.",
      "sisters'", "sister's|agr", "sisters|word", "sisters's|word", "Two sisters own the bicycles, so the plural possessive 'sisters'' is needed.")
    F(3, "Running to catch the early bus, _______",
      "Leo dropped his scarf on the wet sidewalk.",
      "Leo's scarf fell off and onto the wet sidewalk.|mod",
      "the scarf slipped from Leo's neck.|mod",
      "a scarf was dropped there by Leo.|mod",
      "Leo is the one running, so 'Leo' must come right after the comma.")
    F(3, "Neither Sam nor his brothers _______ ever seen the ocean before this trip.",
      "have", "has|agr", "is|agr", "was|agr", "With 'neither... nor', the verb agrees with the nearer subject, the plural 'brothers'.")
    F(3, "By next June, the town _______ the new swimming pool near the park.",
      "will have finished", "had finished|tense", "has finished|tense", "was finishing|tense",
      "An action completed before a future time ('by next June') takes the future perfect.")
    F(3, "The flowers in the garden behind the old stone house _______ early every spring.",
      "bloom", "blooms|agr", "is blooming|agr", "has bloomed|agr", "The subject is the plural 'flowers', not 'garden' or 'house'.")
    F(2, "When the dog heard the front door open last night, it _______ to greet its owner.",
      "ran", "runs|tense", "will run|tense", "is running|tense", "'Last night' sets the story in the past, so 'ran'.")
    F(3, "At the science fair, Ms. Ruiz gave the first prize to Ana and _______ for our project on bees.",
      "me", "I|word", "myself|word", "mine|word", "'Me' is the object of 'to'; test it alone: 'gave the prize to me'.")
    F(2, "The museum's collection of ancient coins _______ visitors from around the world.",
      "attracts", "attract|agr", "are attracting|agr", "have attracted|agr", "The subject is the singular 'collection', not 'coins'.")
    F(3, "Many birds fly south in the fall because _______ cannot find enough food in the cold north.",
      "they", "it|agr", "he|agr", "its|word", "The pronoun refers to the plural 'birds', so 'they'.")
    F(2, "Our team practiced every day this season, and as a result we played much _______ than we did last year.",
      "better", "good|word", "best|word", "more better|word", "'Than' calls for the comparative 'better'.")
    return e.items


ALL = (words, structure, cross, central, evidence, quantitative, inferences, transitions, synthesis, boundaries, form)
