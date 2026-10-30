"""Long-passage items (official length profile): function/structure, textual evidence, detail, inference.

The stress test showed earlier passages at about half the official length with the key usually the longest
option. These items use 90 to 150 word texts and options of similar length.
"""
from rw_build import Entries
from rw_pass1 import LOGIC, _split

FUNC = "Which choice best describes the function of the sentence that begins '{start}' in the text as a whole?"
DETAIL = "According to the text, {q}"


def func() -> list[dict]:
    e = Entries("RW-CAS-02", "RW-CAS2", 1717, start=25)

    def F(d, start, text, ok, w1, w2, w3, expl):
        e.add(d, FUNC.format(start=start), ok, [_split(w) for w in (w1, w2, w3)], expl, stimulus=text)

    F(4, "Yet the archive",
      "For decades, historians of the harbor town described its shipbuilding industry as a story of steady growth, pointing to the dozens of vessels launched between 1820 and 1860. Yet the archive of the town's largest shipyard tells a different story. Its ledgers show that more than a third of those vessels were built at a loss, kept afloat by loans from a single merchant family. The industry was prosperous in appearance, the ledgers suggest, but fragile in practice, and its collapse in the 1860s was less a sudden blow than the end of a long decline.",
      "It introduces evidence that complicates the account given in the previous sentence.", "It restates the earlier account of the industry in different words.|rev", "It explains why historians had overlooked the dozens of vessels.|det", "It describes how the town's merchant families made their money.|det",
      "'Yet' signals a turn: the archive contradicts the steady-growth story.")
    F(4, "The first reviewers",
      "When the novel appeared in 1923, it sold modestly and was quickly forgotten. The first reviewers praised its prose but found the plot too slight to hold a reader's attention, and the author, discouraged, turned to writing for the theater. Only in the 1950s, when a young critic stumbled on a worn copy in a secondhand shop, did the book begin to find its audience. Today it is widely read in schools, and scholars point to the very slightness of its plot as the source of its quiet power.",
      "It reports an early judgment that the passage goes on to reverse.", "It argues that the novel's plot is its greatest strength.|rev", "It describes how the critic found the book in a secondhand shop.|det", "It explains why the author turned to writing for the theater.|det",
      "The reviewers' view of the plot is later reversed by scholars.")
    F(5, "Consider, for example",
      "Economists have long known that people systematically overvalue what they already own, a tendency called the endowment effect. Consider, for example, an experiment in which half of a group of students received coffee mugs and the other half received nothing. When the groups were later allowed to trade, the students holding mugs demanded, on average, about twice as much to give up the mug as the other students were willing to pay for it. If both groups had valued the mugs equally, trading would have been brisk. Instead, very few mugs changed hands.",
      "It offers a specific experiment that illustrates the tendency introduced earlier.", "It challenges the claim that people overvalue their possessions.|rev", "It defines the endowment effect for readers who are unfamiliar with the term.|det", "It proposes a new explanation for why students prefer coffee.|unsup",
      "'Consider, for example' marks an illustration of the endowment effect.")
    F(5, "This is not to say",
      "Proponents of year-round schooling point to research suggesting that long summer breaks cause students to forget some of what they learned, particularly in mathematics. This is not to say that the traditional calendar has no defenders. Many parents value summer as a time for family travel and camps, and teachers often use the break to prepare materials and pursue further training. Any change to the calendar, then, would have to weigh the documented loss of learning against the benefits that families and teachers find in the current arrangement.",
      "It acknowledges that the traditional calendar has supporters, preparing for the balanced conclusion.", "It claims that summer break causes no loss of learning.|rev", "It provides evidence that students forget mathematics over the summer.|det", "It dismisses the concerns of parents and teachers.|rev",
      "The sentence turns from the proponents' case to counterweights.")
    F(6, "Perhaps the most striking",
      "The mid-century architect did not simply design buildings; she wrote about them, in essays that shaped how a generation of students thought about space. In one, she argued that a room should be judged by how it feels to cross it, not by how it looks from the doorway. Perhaps the most striking feature of her work, however, is how rarely her own buildings lived up to this principle. Her celebrated library, with its cavernous entry hall, is admired from the doorway but, visitors often report, awkward to walk through.",
      "It identifies a tension between the architect's stated principle and her built work.", "It praises the architect for following her own principle consistently.|rev", "It summarizes the argument made in her essays.|part", "It explains why students admired her writing.|det",
      "The sentence turns on how her buildings fall short of her principle.")
    F(6, "Taken together",
      "Researchers studying the decline of a mountain frog examined three possible causes in turn. First, they found that the stream temperatures in the frog's habitat had risen by less than one degree, too little to explain the losses. Second, they found a fungal infection in about a fifth of the sampled frogs, but infected frogs survived as well as uninfected ones. Third, they documented a sharp increase in a nonnative trout that eats tadpoles. Taken together, these results point toward predation by the trout, not warming or disease, as the most likely cause of the decline.",
      "It draws a conclusion from the three findings presented earlier.", "It introduces a fourth possible cause of the frog's decline.|rev", "It restates the first finding about stream temperatures.|part", "It questions whether the researchers measured temperature accurately.|unsup",
      "'Taken together' marks a synthesis of the three findings.")
    return e.items


def evidence() -> list[dict]:
    e = Entries("RW-IAI-02", "RW-IAI2", 2121, start=19)
    Q = "Which quotation from the text most effectively illustrates the claim?"

    def V(d, text, stem, ok, w1, w2, w3, expl):
        e.add(d, stem, ok, [_split(w) for w in (w1, w2, w3)], expl, stimulus=text)

    V(3, "The following text is adapted from a short story. Marguerite has spent the morning sorting her late father's papers in his study. A student claims that Marguerite is torn between the wish to keep everything and the need to let some of it go.\n\n\"She lifted the lid of the third box and found only receipts, hundreds of them, each folded into a neat square. She set the box on the pile to be discarded, then drew it back onto her lap, then set it down again, her hand resting on the lid as though it were warm.\"",
      "Which quotation from the text most effectively illustrates the student's claim?",
      "\"She set the box on the pile to be discarded, then drew it back onto her lap, then set it down again, her hand resting on the lid.\"", "\"She lifted the lid of the third box and found only receipts, hundreds of them, each folded into a neat square.\"|det", "\"Marguerite has spent the morning sorting her late father's papers in his study, one box at a time.\"|det", "\"Her father had kept receipts for every purchase he made, whether large or small, for more than fifty years.\"|unsup", "Her back-and-forth with the box shows the conflict.")
    V(4, "The following text is from a nineteenth-century novel. Mr. Pell, a wealthy landowner, is meeting his tenants. A critic claims that Mr. Pell's politeness conceals contempt.\n\n\"Mr. Pell bowed to each of them in turn, inquired after their children by name, and praised the neatness of their fences. Not once, however, did he remove his gloves, and when old Hargreave extended a rough hand in greeting, Mr. Pell regarded it for a moment with a bright, courteous smile and then, with equal courtesy, inclined his head.\"",
      "Which quotation from the text most effectively illustrates the critic's claim?",
      "\"Not once, however, did he remove his gloves, and when old Hargreave extended a rough hand in greeting, Mr. Pell regarded it for a moment with a bright, courteous smile.\"", "\"Mr. Pell bowed to each of them in turn, inquired after their children by name, and praised the neatness of their fences.\"|det", "\"Mr. Pell, a wealthy landowner, is meeting his tenants on a bright morning in late spring.\"|det", "\"Old Hargreave, who had farmed the land for forty years, was the oldest of the tenants who had gathered.\"|unsup", "Refusing the handshake while smiling shows contempt behind courtesy.")
    V(5, "A group of researchers claims that urban gardens increase the diversity of insect species in a city, and not only the number of insects. They counted insects at 30 sites across a city: 10 community gardens, 10 lawns, and 10 paved plazas.",
      "Which finding, if true, would most directly support the researchers' claim?",
      "The gardens hosted an average of 41 insect species per site, compared with 17 at lawns and 6 at plazas.", "The gardens hosted an average of 410 insects per site, compared with 170 at lawns and 60 at plazas.|data", "The gardens were visited by more people each week than the lawns and plazas were.|irr", "The gardens hosted fewer species per site than lawns but more than plazas.|rev", "Species counts, not insect counts, bear on diversity.")
    V(5, "A historian claims that the town's 1892 fire, rather than the later arrival of the railroad, was the turning point that moved the town's commerce from the riverfront to the hilltop.",
      "Which finding, if true, would most directly support the historian's claim?",
      "Business records show that most riverfront merchants had reopened on the hilltop by 1895, years before the railroad reached the town in 1903.", "Business records show that most hilltop merchants had opened shops there only after the railroad reached the town in 1903.|rev", "Business records show that the riverfront was the town's busiest district in the years before the fire.|irr", "Business records show that the fire destroyed about a third of the buildings in the town's riverfront district.|det", "Relocation before the railroad supports the fire as the cause.")
    V(6, "A literary scholar argues that the poet's later work abandons the confident public voice of her early poems for a more tentative, questioning one.",
      "Which pairing of lines most effectively illustrates the scholar's claim?",
      "Early: \"I tell you plainly what the morning is.\" Later: \"Is this the morning? I am no longer sure what to call it.\"", "Early: \"I tell you plainly what the morning is.\" Later: \"I tell you plainly what the evening is.\"|rev", "Early: \"Is this the morning? I am no longer sure what to call it.\" Later: \"I tell you plainly what the morning is.\"|rev", "Early: \"The morning comes in gold across the hills.\" Later: \"The evening comes in gray across the hills.\"|det", "The shift from assertion to question matches the claim; reversed order or a swap of nouns does not.")
    V(6, "A psychologist argues that people tend to remember the emotional tone of an event longer than its details. In an experiment, participants watched a film clip of a frightening scene and were tested immediately and after one month.",
      "Which finding, if true, would most directly support the psychologist's argument?",
      "After one month, participants could recall few details of the clip but still rated it as frightening at about the same level as they had at first.", "After one month, participants recalled most details of the clip but rated it as much less frightening than they had at first.|rev", "After one month, participants recalled fewer details of the clip than they had at first and also rated it as less frightening.|rev", "After one month, participants recalled the same details as before and described the clip as mildly interesting.|irr", "Details fading while tone persists directly supports the claim.")
    return e.items


def detail() -> list[dict]:
    e = Entries("RW-IAI-01", "RW-IAI1", 2525, start=33)

    def D(d, text, q, ok, w1, w2, w3, expl):
        e.add(d, DETAIL.format(q=q), ok, [_split(w) for w in (w1, w2, w3)], expl, stimulus=text)

    D(3, "Before refrigeration, communities in cold climates relied on ice harvested from frozen lakes and ponds. Workers cut large blocks with saws, floated them along channels to icehouses, and packed them in sawdust, which slowed melting. Ice cut in January could last until October in a well-built icehouse. By the late nineteenth century, the ice trade had grown into a major industry, shipping blocks from New England to cities as far away as Calcutta.",
      "why did workers pack ice blocks in sawdust?", "The sawdust slowed the melting of the ice stored in icehouses.", "The sawdust made the blocks easier to float along channels.|det", "The sawdust protected the blocks while ships carried them overseas.|det", "The sawdust kept the ice from freezing together in one mass.|unsup",
      "The text says sawdust slowed melting.")
    D(4, "The Svalbard Global Seed Vault, buried in a mountain on a Norwegian island, stores duplicate samples of seeds from gene banks around the world. Its purpose is to protect crop diversity against disasters such as war, equipment failure, or natural catastrophe. The vault's tunnel was dug into rock that stays frozen year-round, so the seeds would remain cold even if the power failed. Depositors keep ownership of their seeds, and the vault's staff open the boxes only at the depositor's request.",
      "which statement about the seed vault is true?", "The seeds stored there remain the property of the institutions that deposit them.", "The seeds stored there are sold to farmers when crops fail.|unsup", "The seeds stored there are examined regularly by the vault's staff.|rev", "The seeds stored there are kept cold by a system that depends on electric power.|rev",
      "Depositors keep ownership; the rock keeps the seeds cold without power.")
    D(4, "In the early 1900s, the chemist Fritz Haber found a way to combine nitrogen from the air with hydrogen to make ammonia, the key ingredient in synthetic fertilizer. Before his process, farmers depended on natural sources of nitrogen, such as manure and imported bird droppings, and the supply limited how much food could be grown. The Haber process is now estimated to support roughly half of the world's food production, though it also consumes a significant share of the world's energy.",
      "what did farmers depend on before the Haber process?", "Natural sources of nitrogen, which limited how much food could be grown.", "Synthetic fertilizer made from ammonia, which was costly and scarce.|rev", "A process that consumed a large share of the world's energy.|rev", "Hydrogen gas drawn from the air by a method that was less efficient.|unsup",
      "The text says farmers relied on manure and bird droppings.")
    D(5, "The octopus's arms contain nearly two-thirds of its neurons, and each arm can act with a degree of independence. When an octopus reaches into a crevice, the arm may explore and manipulate objects without direct instruction from the brain. Researchers have observed severed arms respond to touch for some time after separation. This distributed arrangement, some biologists suggest, allows the animal to handle many tasks at once, though it also raises questions about how the arms coordinate with each other.",
      "which statement about octopus arms is supported?", "Each arm can carry out some actions without direct instruction from the brain.", "The arms contain nearly all of the animal's neurons.|ovr", "The arms are controlled entirely by commands from the brain.|rev", "The arms coordinate with each other through a system biologists understand well.|rev",
      "The text says the arms hold two-thirds of the neurons and can act with independence.")
    D(5, "In 1912, the astronomer Henrietta Leavitt published a finding about a class of stars whose brightness rises and falls in regular cycles. She noticed that the longer the cycle of a star, the brighter the star was intrinsically. Because this relationship allowed astronomers to calculate a star's true brightness from its cycle, and so its distance from comparing true and apparent brightness, her discovery became a standard way to measure distances across the universe.",
      "what did Leavitt notice about the stars she studied?", "Stars with longer cycles of brightness were intrinsically brighter.", "Stars with longer cycles of brightness were intrinsically dimmer.|rev", "Stars with brighter apparent light had shorter cycles of brightness.|rev", "Stars that changed brightness were all at the same distance from Earth.|unsup",
      "The text states the relationship between cycle length and intrinsic brightness.")
    D(6, "Early in the pandemic, a municipal bus service reduced its schedule by half, citing a drop in riders. Ridership later recovered, but unevenly: routes serving office districts remained well below earlier levels, while routes through residential neighborhoods exceeded them. Rather than restore the original schedule, the agency redirected buses from the weaker routes to the stronger ones, a decision it said would improve service for the riders it still had, though some commuters objected.",
      "what did the agency do after ridership recovered?", "It moved buses from routes with weaker ridership to routes with stronger ridership.", "It restored the original schedule on all routes.|rev", "It reduced the schedule by half again on residential routes.|rev", "It stopped service on routes through office districts.|ovr",
      "The text says it redirected buses instead of restoring the schedule.")
    return e.items


def inference() -> list[dict]:
    e = Entries("RW-IAI-04", "RW-IAI4", 2626, start=34)

    def L(d, text, ok, w1, w2, w3, expl):
        e.add(d, LOGIC, ok, [_split(w) for w in (w1, w2, w3)], expl, stimulus=text)

    L(4, "When engineers designed the first suspension bridges, they relied on the strength of iron chains. As the spans grew longer, though, the weight of the chains themselves became a problem: past a certain length, a chain would be heavy enough to strain its own supports. Steel cable, which is much stronger for its weight, removed that limit. Bridge builders adopting steel cable, then, could most likely _______",
      "build far longer spans than iron chains had allowed.", "build spans of the same length with much less steel.|ovr", "give up on suspension designs altogether.|opp", "reduce the weight of the roadways carried by the bridges.|unsup",
      "Removing the weight limit enables longer spans.")
    L(4, "Scientists studying a species of songbird found that males with more elaborate songs attracted mates sooner. They also found that elaborate songs take more energy to produce, and that males in poor condition sang simpler songs. These findings suggest that a male's song may signal to females _______",
      "how healthy and well fed the male is.", "how many offspring the male has already raised.|unsup", "how long the male has lived in the territory.|unsup", "how easily the male can be found by predators.|unsup",
      "Songs cost energy and condition limits them, so they signal condition.")
    L(5, "In a study of a school district, researchers compared test scores of students in the year before and the year after the district introduced free breakfast. Scores in reading and math rose in schools that offered the breakfast to all students at no charge but did not rise in schools that offered it only to families who applied. One explanation consistent with these results is that the program helped most when _______",
      "it reached students without requiring families to apply.", "it was offered only to families who could prove need.|opp", "it was limited to students in the lowest grades.|unsup", "it was served later in the morning.|unsup",
      "Universal availability, not the breakfast itself, differed between the groups.")
    L(5, "The historian argues that the royal court's records overstate the king's authority. Decrees survive in great number, but letters from provincial governors show many of them being quietly ignored, delayed, or reinterpreted. If the historian is right, then the number of surviving decrees is probably _______",
      "a poor guide to how far the king's orders were actually carried out.", "a precise count of the orders the king's governors obeyed.|opp", "a sign that the governors rarely wrote to the court.|unsup", "evidence that the king issued few orders.|opp",
      "Many decrees ignored means decrees overstate real authority.")
    L(6, "Linguists studying a small island community noticed that older speakers pronounce a vowel in two distinct ways depending on the word, while speakers under thirty use a single pronunciation. The community has grown more connected to the mainland in recent decades, where the single pronunciation is standard. This pattern most likely reflects _______",
      "a change in the community's speech driven by contact with the mainland.", "an older distinction that younger speakers are working to revive.|opp", "a difference in vocabulary between the island and the mainland.|irr", "a decline in the number of older speakers.|unsup",
      "The younger speakers match the mainland standard.")
    L(6, "A city introduced congestion pricing, a fee charged to cars entering its center at peak hours. In the first year, traffic in the zone fell by 15 percent, and bus travel times improved. Yet retailers inside the zone reported little change in sales, and some surveys suggested that shoppers had shifted from cars to buses and trains. These findings suggest that the fee _______",
      "reduced traffic without sharply cutting the number of customers reaching the zone.", "greatly increased sales for retailers inside the zone as traffic fell.|ovr", "reduced sales because fewer shoppers were able to reach the zone.|opp", "had no effect on either traffic or bus travel times in the zone.|opp",
      "Traffic fell while sales held steady, with shoppers switching modes.")
    return e.items
