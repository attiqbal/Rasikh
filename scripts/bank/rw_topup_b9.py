"""Coverage top-up batch 9 (2026-11-04): the next-largest Reading and Writing gaps.

Words in context (RW-CAS-01, +20), text structure and purpose (RW-CAS-02, +15), rhetorical synthesis
(RW-EOI-02, +15), boundaries (RW-SEC-01, +15) and inferences (RW-IAI-04, +15). Invented people, places and studies
throughout, so no fact can be wrong or borrowed. Mostly bands 5 to 7. All drafts that need an independent blind
solve and human review.
"""
from __future__ import annotations

from rw_build import CONV, WIC, Entries

SYNTH = "{goal} Which choice most effectively uses relevant information from the notes to accomplish this goal?"
INTRO = "While researching a topic, a student has taken the following notes:\n"
PURPOSE = "Which choice best states the main purpose of the text?"
STRUCTURE = "Which choice best describes the overall structure of the text?"
FUNCTION = "Which choice best describes the function of the sentence that begins '{start}' in the text as a whole?"
INFER = "Which choice most logically completes the text?"


def _w(s: str) -> tuple[str, str]:
    text, code = s.rsplit("|", 1)
    return text, code


def words() -> list[dict]:
    e = Entries("RW-CAS-01", "RW-CAS1", 6596, start=400)

    def W(d: int, text: str, ok: str, w1: str, w2: str, w3: str, expl: str) -> None:
        assert "_______" in text
        e.add(d, WIC, ok, [_w(w) for w in (w1, w2, w3)], expl, stimulus=text)

    W(5, "The guide's answers were famously _______: asked about the castle's long history, she replied with a single sentence and walked on.",
      "laconic", "rambling|opp", "inaccurate|unsup", "hostile|tone",
      "Answering a big question in one sentence is being laconic, using very few words.")
    W(6, "Engineers warned that the small crack was not _______; left alone, it could spread through the whole beam within a few winters.",
      "innocuous", "visible|word", "dangerous|opp", "recent|irr",
      "'Not ... ; it could spread' means the crack is not harmless, which is what innocuous means.")
    W(5, "The festival's lanterns are _______ by design: they are made of rice paper and burn away completely by the end of the night.",
      "ephemeral", "durable|opp", "expensive|irr", "traditional|word",
      "Lanterns that burn away in one night last only briefly: ephemeral.")
    W(6, "Instead of easing the shortage, the new rule _______ it, because farmers held back their crops while they waited to see how prices would change.",
      "exacerbated", "resolved|opp", "predicted|word", "measured|word",
      "'Instead of easing' calls for the opposite: making the shortage worse.")
    W(7, "Although the manager had expected her team to resist the new schedule, their response was surprisingly _______: no one objected, and several people said they preferred it.",
      "amenable", "defiant|opp", "delayed|irr", "confused|word",
      "No objections and open approval show a team willing to go along: amenable.")
    W(5, "The village has long been _______, with one road in and little contact with neighboring towns, so its dialect has changed slowly over the centuries.",
      "insular", "crowded|word", "prosperous|irr", "cosmopolitan|opp",
      "One road in and little outside contact describe an insular place.")
    W(6, "The coach's approach was _______ rather than idealistic: she chose plays that suited the players she had, not the ones she wished she had.",
      "pragmatic", "visionary|opp", "reckless|word", "secretive|irr",
      "Working with what is actually available, set against 'idealistic', is pragmatic.")
    W(6, "Because the virus can remain _______ for years before causing symptoms, many people who carry it do not know they are infected.",
      "dormant", "contagious|word", "active|opp", "harmless|ovr",
      "Not causing symptoms for years means the virus stays inactive, or dormant.")
    W(7, "The critic praised the actor's _______ performance, noting that the smallest change in his voice or posture revealed a shift in the character's feelings.",
      "nuanced", "exaggerated|opp", "forgettable|opp", "energetic|word",
      "Small, precise changes that reveal feeling describe a nuanced performance.")
    W(5, "The town's spending was so _______ that it saved enough in ten years to build a new school without raising taxes.",
      "frugal", "lavish|opp", "public|irr", "irregular|word",
      "Saving enough money over years requires careful, frugal spending.")
    W(6, "The two theories were once thought to be in conflict, but recent work suggests they are _______, each explaining a different part of the same process.",
      "complementary", "contradictory|opp", "outdated|unsup", "identical|ovr",
      "Theories that each explain a different part of one process complete each other: complementary.")
    W(6, "The witness was _______ at first, answering only yes or no, but as the questions turned to her childhood she began to speak at length.",
      "reticent", "talkative|opp", "dishonest|unsup", "indignant|tone",
      "Answering only yes or no shows someone reserved and unwilling to say much: reticent.")
    W(7, "For years, the astronomer's claim that the star was shrinking was dismissed, but new measurements have _______ her, showing exactly the change she had predicted.",
      "vindicated", "contradicted|opp", "ignored|word", "replaced|word",
      "New evidence showing she was right after being dismissed vindicates her.")
    W(5, "Plastic fibers are now so _______ in the ocean that researchers have found them in water samples from every sea they have tested.",
      "pervasive", "scarce|opp", "dangerous|irr", "visible|word",
      "Found everywhere they test means the fibers are pervasive, spread throughout.")
    W(6, "The museum's guard was _______ in his duties: he checked every bag, counted every visitor, and wrote down the time of each round.",
      "scrupulous", "careless|opp", "reluctant|unsup", "ambitious|word",
      "Checking everything and recording every round shows scrupulous care.")
    W(7, "The reading in the chart was _______, far higher than any other measurement that week, so the team checked whether the sensor had failed before drawing conclusions.",
      "anomalous", "typical|opp", "precise|word", "alarming|tone",
      "A value far outside all the others is anomalous, which is why the team checked the sensor.")
    W(5, "Rather than making one large change, the school introduced the new schedule in _______ steps, adjusting one grade level each year.",
      "incremental", "sudden|opp", "costly|irr", "optional|word",
      "Changing one grade at a time is moving in small, incremental steps.")
    W(6, "Some readers find the author's humor _______ toward the poor families she describes, but others believe her jokes are aimed at the officials who failed those families.",
      "cruel", "gentle|opp", "subtle|word", "dated|irr",
      "The 'but' contrast says the jokes may target the officials instead, so the first group finds them cruel toward the families.")
    W(6, "The new evidence is _______: it appears in three separate sets of records kept by people who had no contact with each other.",
      "robust", "fragile|opp", "recent|irr", "confidential|word",
      "Evidence confirmed by three independent sources is strong, or robust.")
    W(7, "After years of success, the company grew _______, assuming its customers would stay loyal and ignoring the cheaper products that rivals had begun to sell.",
      "complacent", "vigilant|opp", "frugal|word", "anxious|opp",
      "Assuming success will continue and ignoring threats is being complacent.")
    return e.items


def structure() -> list[dict]:
    e = Entries("RW-CAS-02", "RW-CAS2", 6435, start=400)

    def I(d: int, stim: str, stem: str, ok: str, w1: str, w2: str, w3: str, expl: str) -> None:
        e.add(d, stem, ok, [_w(w) for w in (w1, w2, w3)], expl, stimulus=stim)

    I(5, "Most maps of the town of Pell show the river as a straight line. Surveyor Jana Holt walked its full length in 2021 and found that it bends sharply "
         "in four places, two of them near houses. Her new map now guides the town's flood planning.",
      PURPOSE, "To explain how one surveyor's work corrected a common map and why that matters.",
      "To argue that rivers should be straightened so that they match the maps drawn of them.|ovr",
      "To describe the houses near the river and explain how they were built over the years.|unsup",
      "To compare the length of the river in Pell with the lengths of other rivers in the region.|unsup",
      "The text shows Holt's survey correcting the maps and notes that her map now guides flood planning.")
    I(6, "Many gardeners pull up dandelions as soon as they appear. Ecologist Rafe Moro suggests leaving a few. In early spring, he notes, dandelions are often the only "
         "flowers open, and bees that wake early depend on them for food. A lawn with some dandelions, he argues, can help bees survive until other plants bloom.",
      STRUCTURE, "It describes a common practice, then gives an expert's reasons for changing it.",
      "It describes a plant, explains how it spreads, and then gives a way to remove it.|unsup",
      "It states an expert's claim and then lists studies that have disproved it.|opp",
      "It compares two kinds of bees and then explains which one is more common.|unsup",
      "A common practice (pulling dandelions), then Moro's suggestion and reasons for leaving some.")
    I(7, "The novel follows a family over sixty years. Each chapter is told by a different family member, and no narrator appears twice. As a result, readers learn about "
         "the biggest events only through the reactions of people who were not there. This choice can frustrate readers at first. Yet by the end, the gaps themselves "
         "become the story: what the family never says to one another matters as much as what it does.",
      FUNCTION.format(start="This choice can"), "It admits a drawback of the novel's structure before the text explains its value.",
      "It gives the main reason that the novel has been praised by most critics.|unsup",
      "It argues that the novel would be better with a single narrator.|ovr",
      "It describes the biggest events that happen to the family in the novel.|det",
      "'Can frustrate readers' admits a cost, and 'Yet by the end' turns to the value of the gaps.")
    I(5, "The Corran Seed Library lends seeds instead of books. Members take seeds in spring, grow the plants, and return seeds from their best plants in the fall. "
         "Over ten years, the library's tomatoes have become better suited to the region's short summers.",
      PURPOSE, "To describe how a seed library works and an outcome it has produced.",
      "To argue that seed libraries should replace the stores that sell seeds to farmers.|ovr",
      "To explain why tomatoes grow poorly in places with short and cool summers.|unsup",
      "To compare the number of members in seed libraries with those in book libraries.|unsup",
      "The text explains the lending cycle and reports that the tomatoes have adapted over time.")
    I(6, "Geologists had long believed that the Sarn Valley was carved by a river. In 2019, however, a team found grooves in the valley's bedrock that run in the same "
         "direction for kilometers, the kind of marks left by moving ice. The team now argues that a glacier shaped the valley before the river ever flowed through it.",
      STRUCTURE, "It presents a long-held belief, describes new evidence, and gives a revised explanation.",
      "It describes a valley, explains how rivers form, and then predicts how the valley will change.|unsup",
      "It presents a belief, gives evidence that supports it, and then names the team that found it.|rev",
      "It compares two valleys, explains why one is larger, and then describes the grooves in both.|unsup",
      "Old belief (river), new evidence (ice grooves), revised view (glacier first).")
    I(7, "When the Bellmont Theater reopened, its owners kept the original wooden seats, even though they are narrow and creak. Some patrons have complained. "
         "The owners point out that the seats were made by a local carpenter in 1912 and are part of what makes the building one of a kind. "
         "They have added cushions but refuse to replace the seats.",
      FUNCTION.format(start="The owners point"), "It gives the owners' reason for a choice that some patrons dislike.",
      "It describes the complaints that patrons have made about the theater.|det",
      "It explains how the theater was rebuilt after it had closed.|unsup",
      "It suggests that the owners plan to replace the seats soon.|opp",
      "The sentence explains why the owners kept the creaking seats that patrons complained about.")
    I(6, "Sea otters eat sea urchins, which eat kelp. Where otters disappeared from the coast of Tarrow Island, urchins multiplied and stripped the kelp forests bare. "
         "When otters returned in the 1990s, urchin numbers fell and the kelp grew back within a decade.",
      PURPOSE, "To show how changes in one animal's numbers affected a whole coastal habitat.",
      "To argue that urchins should be removed from all coasts where kelp forests grow.|ovr",
      "To explain why sea otters left the coast of Tarrow Island in the first place.|unsup",
      "To describe the many kinds of animals that live in the kelp forests near the island.|unsup",
      "The text traces how otters' loss and return changed urchin numbers and the kelp.")
    I(5, "Most early bicycles had a huge front wheel and a tiny rear one. They were fast but dangerous, since riders sat high and could easily fall forward. "
         "In the 1880s, designers introduced the 'safety bicycle,' with two wheels of equal size and a chain drive. Within a few years, it had replaced the older design.",
      STRUCTURE, "It describes an early design and its problem, then a new design that replaced it.",
      "It describes a modern bicycle, then explains how its parts are made and sold.|unsup",
      "It argues that the early bicycle was safer than the bicycles that came after it.|opp",
      "It lists famous riders, then describes the races in which they competed.|unsup",
      "Early design and danger, then the safety bicycle that replaced it.")
    I(7, "The poet Ama Ridel rarely uses the word 'I.' Her poems describe rivers, kitchens and bus stations in close detail but almost never mention the speaker. "
         "Some readers find this cold. Others argue that by keeping herself out of the frame, Ridel invites readers to stand in the speaker's place.",
      STRUCTURE, "It describes a feature of a poet's work, then gives two different responses to it.",
      "It summarizes a poet's life, then explains how her childhood shaped her poems.|unsup",
      "It argues that the poet's work is cold and then lists the places she describes.|ovr",
      "It compares two poets' styles, then explains which style readers prefer.|unsup",
      "The feature (no 'I'), then one group's view (cold) and another's (invites readers in).")
    I(6, "Many people assume that a heavier backpack always causes more back pain. A study of 900 students in the city of Orlo found something more specific. "
         "Pain was linked less to the weight of the bag than to how it was carried: students who wore their packs on one shoulder reported pain twice as often.",
      FUNCTION.format(start="Pain was linked"), "It gives the finding that refines the assumption described in the first sentence.",
      "It describes how the researchers chose the students in their study.|unsup",
      "It confirms that heavier bags are the main cause of back pain.|opp",
      "It recommends that students stop carrying backpacks to school.|ovr",
      "It sharpens the assumption: how a bag is carried matters more than its weight.")
    I(5, "In the town of Weld, a group of retired teachers runs a free homework club in the public library every weekday afternoon. About forty students attend. "
         "Teachers at the local school say that homework completion rates have risen since the club began.",
      PURPOSE, "To describe a volunteer program and an improvement linked to it.",
      "To argue that every library should hire teachers to help students.|ovr",
      "To explain why the retired teachers left their jobs at the school.|unsup",
      "To compare the number of students in the club with the school's size.|unsup",
      "The text describes the club and the rise in homework completion.")
    I(6, "Physicist Lena Dorr built a clock that loses less than one second every billion years. Such precision may seem pointless for daily life. "
         "But clocks this accurate can detect tiny changes in gravity, which could help scientists find hidden underground water or watch volcanoes for signs of eruption.",
      FUNCTION.format(start="Such precision may"), "It raises a doubt about the clock's value that the next sentence answers.",
      "It describes the steps the physicist followed to build the clock in her lab.|unsup",
      "It argues that the clock has no practical use for anyone outside a laboratory.|ovr",
      "It explains how the clock is able to detect small changes in gravity.|det",
      "The sentence raises a doubt, and 'But' answers it with practical uses.")
    I(7, "Historians once described the merchants of the port of Vell as cautious, because their surviving letters complain constantly about risk. "
         "Yet the same merchants' account books show them sending ships on long, dangerous voyages year after year. Perhaps, one historian suggests, the complaints "
         "were a habit of writing rather than a sign of how the merchants actually behaved.",
      STRUCTURE, "It gives an old view, presents records that conflict with it, and offers a way to explain the conflict.",
      "It describes how a port was founded, explains what it traded, and then describes why the port later declined.|unsup",
      "It presents an old view, gives new evidence that supports it, and then calls for more study of the letters.|rev",
      "It compares two ports, explains which was richer, and then describes their ships.|unsup",
      "Old view (cautious), conflicting account books, then a suggested explanation of the letters.")
    I(5, "The Hollis Market used to close at dusk. Last year, the city added lights and let it stay open until ten in the evening. Sales rose by a third, "
         "and many sellers say that evening shoppers are mostly people who work during the day and could not visit before.",
      PURPOSE, "To report a change to a market's hours and what followed from it.",
      "To argue that all markets in the city should stay open all night.|ovr",
      "To explain how the city chose which lights to buy for the market.|unsup",
      "To compare the prices at the market with those at nearby shops.|unsup",
      "The text reports the longer hours, higher sales and who the new shoppers are.")
    I(6, "Ants of the species Cata vigil sometimes carry injured nestmates back to the nest. Researcher Ivo Penn found that carried ants were far more likely to survive "
         "than injured ants left behind. Not every injured ant is carried, though: ants with very severe injuries are usually left where they fell.",
      FUNCTION.format(start="Not every injured"), "It adds a limit to the rescue behavior described earlier.",
      "It gives the main result of Penn's research on the ants.|det",
      "It explains why the ants carry nestmates back to the nest.|unsup",
      "It argues that the rescue behavior does not help the ants.|opp",
      "It qualifies the rescue behavior: severely injured ants are not carried.")
    return e.items


def synthesis() -> list[dict]:
    e = Entries("RW-EOI-02", "RW-EOI2", 6516, start=400)

    def S(d: int, goal: str, notes: list[str], ok: str, w1: str, w2: str, w3: str, expl: str) -> None:
        stim = INTRO + "\n".join(f"- {n}" for n in notes)
        e.add(d, SYNTH.format(goal=goal), ok, [_w(w) for w in (w1, w2, w3)], expl, stimulus=stim)

    S(5, "The student wants to emphasize a similarity between the two lighthouses.",
      ["The Kell Point lighthouse was built in 1874.", "The Marro Head lighthouse was built in 1902.",
       "Both lighthouses are 31 meters tall.", "Kell Point is painted white; Marro Head is painted red."],
      "Though built nearly thirty years apart, the Kell Point and Marro Head lighthouses are both 31 meters tall.",
      "The Kell Point lighthouse, painted white, was built in 1874, while the red Marro Head lighthouse was built in 1902.|goal",
      "Kell Point's lighthouse is painted white, but the lighthouse at Marro Head, which was built later, is painted red.|goal",
      "The Marro Head lighthouse was built in 1902, almost three decades after the lighthouse at Kell Point was built.|goal",
      "Only the key names something the two share, their height.")
    S(6, "The student wants to present the study's conclusion.",
      ["Biologist Tova Ren studied crows in the city of Ashby.", "She placed food on 40 rooftops for six months.",
       "Crows visited rooftops where food had been placed more often, even after the food was removed.",
       "Ren concluded that crows remember good feeding sites for at least several weeks."],
      "Ren concluded from her Ashby study that crows remember good feeding sites for at least several weeks.",
      "Biologist Tova Ren studied the crows of Ashby by placing food on 40 different rooftops across the city for six months.|goal",
      "In Ren's study, crows kept visiting rooftops where food had been placed more often, even after the food was taken away.|goal",
      "Tova Ren, a biologist, wanted to learn about the crows that live in the city of Ashby, so she studied them for six months.|goal",
      "Only the key states what Ren concluded; the others give her method or a result.")
    S(5, "The student wants to explain the purpose of the canal.",
      ["The Varrow Canal was completed in 1823.", "It is 64 kilometers long.",
       "It was built so that coal from inland mines could reach the port of Hessby by boat.", "Today it is used mainly by pleasure boats."],
      "The 64-kilometer Varrow Canal was built so that coal from inland mines could reach the port of Hessby by boat.",
      "Completed in 1823, the Varrow Canal is 64 kilometers long and today is used mainly by people in pleasure boats.|goal",
      "The Varrow Canal, which is now used mostly by pleasure boats, was completed in 1823 after years of construction.|goal",
      "Today, many pleasure boats travel the Varrow Canal, which stretches for a total of 64 kilometers to Hessby.|goal",
      "Only the key gives the reason the canal was built.")
    S(7, "The student wants to contrast the two explanations for the decline.",
      ["The number of frogs in Lake Orsa fell by half between 2005 and 2020.",
       "Some scientists blame a fungal disease found in nearby lakes.",
       "Others blame warmer water, which shortens the time eggs have to hatch.",
       "Neither group has yet tested frogs from Lake Orsa itself."],
      "Some scientists blame Lake Orsa's frog decline on a fungal disease; others blame warmer water that shortens hatching time.",
      "The number of frogs in Lake Orsa fell by half between 2005 and 2020, and no one has yet tested frogs from the lake itself.|goal",
      "A fungal disease found in lakes near Lake Orsa may explain why the number of frogs in that lake fell by half after 2005.|goal",
      "Warmer water shortens the time frog eggs have to hatch, which some scientists think explains the decline in Lake Orsa.|goal",
      "Only the key sets the two explanations against each other.")
    S(6, "The student wants to introduce the artist to an audience unfamiliar with her.",
      ["Maren Solt was born in 1951.", "She is a sculptor.", "She makes large figures out of recycled bicycle parts.",
       "Her work has been shown in Oslo, Lagos and Lima."],
      "Maren Solt is a sculptor, born in 1951, who makes large figures out of recycled bicycle parts.",
      "Large figures made out of recycled bicycle parts have been shown in cities including Oslo, Lagos and Lima since 1951.|goal",
      "Born in 1951, Maren Solt has had her work shown in three cities on three continents: Oslo, Lagos and Lima.|goal",
      "Solt's large figures, which are made out of recycled bicycle parts, have been shown in Oslo, Lagos and Lima.|goal",
      "An unfamiliar audience needs who she is and what she makes; only the key says she is a sculptor and describes her work.")
    S(6, "The student wants to emphasize how quickly the bridge was built.",
      ["The Tarn Footbridge crosses the Ledd River.", "Construction began on March 3, 2022.",
       "The bridge opened on April 14, 2022.", "Most bridges of its size take about a year to build."],
      "The Tarn Footbridge over the Ledd River took just six weeks to build, though most bridges its size take about a year.",
      "The Tarn Footbridge, which crosses the Ledd River, opened to walkers and cyclists on April 14, 2022, after construction.|goal",
      "Most bridges the size of the Tarn Footbridge take about a year to build, according to engineers who study such projects.|goal",
      "Construction of the Tarn Footbridge across the Ledd River began on March 3, 2022, in the early spring of that year.|goal",
      "Only the key gives the short building time and compares it with the usual year.")
    S(5, "The student wants to describe the method used in the experiment.",
      ["Psychologist Ines Halloran studied how people remember faces.",
       "She showed 200 volunteers 50 photographs of faces for two seconds each.",
       "A day later, she asked them to pick those faces out of a set of 100.",
       "Volunteers correctly identified about 70 percent of the faces."],
      "Halloran showed volunteers 50 faces for two seconds each, then a day later asked them to pick those faces out of 100.",
      "Volunteers in Halloran's study correctly identified about 70 percent of the faces they had been shown the day before.|goal",
      "Psychologist Ines Halloran conducted a study in order to learn more about how people are able to remember faces.|goal",
      "About 70 percent of the faces were correctly identified in a study by psychologist Ines Halloran, who studies memory.|goal",
      "Only the key describes what the volunteers were shown and asked to do.")
    S(7, "The student wants to emphasize that the result was unexpected.",
      ["Engineers in the city of Brenn painted 30 rooftops white to keep buildings cool.",
       "They expected indoor temperatures to drop by about 1 degree Celsius.",
       "Indoor temperatures dropped by an average of 4 degrees Celsius.",
       "The roofs were painted in the summer of 2023."],
      "Brenn's engineers expected their white roofs to cool buildings by about 1 degree, but temperatures dropped by an average of 4 degrees.",
      "In the summer of 2023, engineers in the city of Brenn painted 30 rooftops white in order to help keep the buildings cool.|goal",
      "Indoor temperatures in the 30 buildings with white roofs in Brenn dropped by an average of 4 degrees Celsius in 2023.|goal",
      "Engineers in Brenn expected that painting the 30 rooftops white would lower indoor temperatures by about 1 degree Celsius.|goal",
      "Unexpected means the result differs from the expectation; only the key states both.")
    S(6, "The student wants to explain why the festival moved to a new date.",
      ["The Kessa Kite Festival was held every April from 1990 to 2015.",
       "April winds in Kessa became weaker after a row of tall buildings was built along the shore.",
       "Since 2016, the festival has been held in October, when winds are stronger."],
      "Tall buildings along the shore weakened Kessa's April winds, so the kite festival moved to windier October.",
      "The Kessa Kite Festival, which has been held in October since 2016, took place every April from 1990 to 2015.|goal",
      "From 1990 to 2015, the Kessa Kite Festival was held every April, before a row of tall buildings went up along the shore.|goal",
      "Since 2016, people flying kites at the Kessa Kite Festival have gathered in October rather than during the month of April.|goal",
      "Only the key links the weaker April winds to the move to October.")
    S(5, "The student wants to emphasize the age of the tree.",
      ["The Orrin oak stands in the village of Pell.", "Scientists estimate that it is about 1,100 years old.",
       "Its trunk is 9 meters around.", "Villagers hold a yearly picnic beneath it."],
      "Scientists estimate that the Orrin oak in the village of Pell is about 1,100 years old.",
      "The Orrin oak in the village of Pell has a trunk that measures 9 meters around at its base.|goal",
      "Every year, villagers in Pell hold a picnic beneath the branches of a tree known as the Orrin oak.|goal",
      "With a trunk 9 meters around, the Orrin oak is the site of a picnic held by Pell's villagers every year.|goal",
      "Only the key gives the tree's age.")
    S(7, "The student wants to make a generalization about the kind of study conducted by Bern and Sato.",
      ["Economists Lia Bern and Kenji Sato studied 120 towns that lost a factory.",
       "They compared each town with a similar town that kept its factory.",
       "Studies that compare places affected by an event with similar unaffected places are called matched comparisons.",
       "Bern and Sato found that the towns that lost a factory lost residents for about fifteen years."],
      "Matched comparisons, like Bern and Sato's study of towns, compare places affected by an event with similar places that were not.",
      "Bern and Sato found that the 120 towns that lost a factory then lost residents for about the next fifteen years.|goal",
      "Economists Lia Bern and Kenji Sato studied 120 towns that lost a factory, comparing each with a similar town that kept one.|goal",
      "Towns that lose a factory lose residents for about fifteen years, according to a study by Lia Bern and Kenji Sato.|goal",
      "A generalization about the kind of study describes matched comparisons in general; only the key does that.")
    S(6, "The student wants to present the book's main argument to readers who have not read it.",
      ["In 2020, historian Odile Marsh published *The Salt Road*.",
       "The book traces salt trading routes across West Africa from 1200 to 1600.",
       "Marsh argues that salt, not gold, was the main source of wealth for the region's trading cities.",
       "The book won the Hartley Prize in 2021."],
      "In *The Salt Road*, Odile Marsh argues that salt, not gold, was the main source of wealth for West Africa's trading cities.",
      "Odile Marsh's 2020 book *The Salt Road*, which won the Hartley Prize in 2021, is a study of the history of West Africa.|goal",
      "*The Salt Road* traces the routes along which salt was traded across West Africa between the years 1200 and 1600.|goal",
      "Historian Odile Marsh published *The Salt Road* in 2020, and the following year her book won the Hartley Prize.|goal",
      "Only the key states what Marsh argues.")
    S(5, "The student wants to compare the two parks' sizes.",
      ["Fenn Park opened in 1910.", "It covers 45 hectares.", "Rowe Park opened in 1985.", "It covers 12 hectares."],
      "At 45 hectares, Fenn Park is nearly four times the size of 12-hectare Rowe Park.",
      "Fenn Park opened in 1910, which was seventy-five years before Rowe Park opened in 1985.|goal",
      "Rowe Park, which opened in the year 1985, is the newer of the two parks in the city.|goal",
      "Fenn Park opened in 1910 and covers 45 hectares, making it one of the city's oldest parks.|goal",
      "Only the key compares the two sizes.")
    S(6, "The student wants to identify a challenge the program faced.",
      ["The Larra Clinic began offering video appointments in 2021.", "Patients no longer had to travel up to 80 kilometers.",
       "About a third of patients in the area lacked fast internet at home.", "The clinic now lends tablets with data plans."],
      "The Larra Clinic's video appointments were hard to use for the third of patients in the area who lacked fast internet at home.",
      "Since 2021, the Larra Clinic's video appointments have saved patients from traveling as far as 80 kilometers to see a doctor.|goal",
      "The Larra Clinic, which began offering video appointments to patients in 2021, now lends tablets that come with data plans.|goal",
      "Video appointments, first offered by the Larra Clinic in 2021, mean that patients no longer need to travel long distances.|goal",
      "Only the key names a difficulty: many patients lacked fast internet.")
    S(7, "The student wants to emphasize a difference in how the two species find food.",
      ["The tarn bat and the hollow bat both live in the caves of the Ossen Hills.", "Both species eat insects.",
       "The tarn bat finds insects by their echoes as they fly.", "The hollow bat finds insects by listening for the sounds they make while walking on leaves."],
      "The tarn bat finds flying insects by their echoes, while the hollow bat listens for insects walking on leaves.",
      "Both the tarn bat and the hollow bat eat insects, and both of them live in the caves of the Ossen Hills.|goal",
      "Insects are the main food of the hollow bat, which lives in the caves of the Ossen Hills with the tarn bat.|goal",
      "The tarn bat, which lives in the caves of the Ossen Hills, finds insects by listening to their echoes as they fly.|goal",
      "Only the key contrasts the two hunting methods.")
    return e.items


def boundaries() -> list[dict]:
    e = Entries("RW-SEC-01", "RW-SEC1", 6523, start=400)

    def B(d: int, text: str, ok: str, w1: str, w2: str, w3: str, expl: str) -> None:
        e.add(d, CONV, ok, [(w, "punct") for w in (w1, w2, w3)], expl, stimulus=text)

    B(5, "The new library opened in _______ by the end of its first month, more than four thousand people had signed up for cards.",
      "March;", "March,", "March", "March, and,", "Two independent clauses: a semicolon joins them, and a comma alone would be a splice.")
    B(6, "Glass frogs have nearly transparent _______ through it, observers can see the frogs' hearts beating.",
      "skin;", "skin,", "skin", "skin, and,", "Two complete clauses need a semicolon; a comma alone makes a splice.")
    B(5, "The recipe calls for only three _______ flour, water and salt.",
      "ingredients:", "ingredients;", "ingredients", "ingredients, such as:", "A colon after a complete clause introduces the list that names the ingredients.")
    B(6, "The tour stops in Lyon, France; Turin, _______ and Geneva, Switzerland.",
      "Italy;", "Italy,", "Italy:", "Italy", "List items that contain commas are separated by semicolons.")
    B(5, "The scientist who first described the _______ named it after her grandmother.",
      "beetle", "beetle,", "beetle;", "beetle—", "'Who first described the beetle' identifies the scientist, so no punctuation separates subject and verb.")
    B(6, "The Sahel, a band of land between the Sahara and the _______ receives most of its rain in a few summer months.",
      "savanna,", "savanna", "savanna;", "savanna—", "The appositive opened with a comma, so it must close with one before the verb.")
    B(7, "The violinist practiced for six hours each _______ a routine she kept up for nearly forty years.",
      "day,", "day;", "day.", "day:", "'A routine she kept up...' is a phrase, not a clause, so a comma attaches it; a semicolon or period would leave a fragment.")
    B(5, "Many of the town's streets are named after _______ the main road, for example, is called Oak Avenue.",
      "trees;", "trees,", "trees", "trees, and,", "Two independent clauses joined without a conjunction need a semicolon.")
    B(6, "The painter's early works are bright and _______ her later ones are dark and still.",
      "crowded, while", "crowded while,", "crowded; while", "crowded, while,", "A comma before 'while' joins the dependent clause; no comma follows 'while'.")
    B(6, "The volunteers who cleaned the _______ were thanked by name at the town meeting.",
      "beach", "beach,", "beach;", "beach:", "'Who cleaned the beach' identifies the volunteers, so no punctuation separates the subject from the verb 'were thanked'.")
    B(7, "According to the _______ the bridge will close for repairs in June.",
      "report,", "report;", "report:", "report.", "A comma sets off the introductory phrase; the other marks cut it off from the main clause.")
    B(5, "The dog would not stop _______ so its owner finally took it for a second walk.",
      "barking,", "barking;", "barking", "barking:", "A comma comes before 'so' when it joins two independent clauses.")
    B(6, "Two goals guided the city's new transit _______ shorter trips for commuters and cleaner air for everyone.",
      "plan:", "plan;", "plan,", "plan, which were", "A colon after a complete clause introduces the two goals it promises.")
    B(7, "The chef's signature _______ a soup made from roasted squash and ginger, sells out almost every night.",
      "dish,", "dish", "dish;", "dish:", "'A soup made from...' is an appositive; it opens and closes with commas.")
    B(6, "The hikers reached the _______ however, the fog was so thick that they could not see the valley below.",
      "summit;", "summit,", "summit", "summit, and", "'However' starts a new independent clause, so a semicolon is needed before it.")
    return e.items


def inferences() -> list[dict]:
    e = Entries("RW-IAI-04", "RW-IAI4", 6525, start=300)

    def N(d: int, stim: str, ok: str, w1: str, w2: str, w3: str, expl: str) -> None:
        assert stim.endswith("_______"), stim[-30:]
        e.add(d, INFER, ok, [_w(w) for w in (w1, w2, w3)], expl, stimulus=stim)

    N(5, "In the village of Tor, wells dug before 1950 are about 10 meters deep. Wells dug since 2000 are about 40 meters deep, and villagers say the old wells "
         "have mostly run dry. These facts suggest that _______",
      "the groundwater in Tor has dropped over the past several decades.",
      "the villagers of Tor have stopped using wells and now buy their water instead.|unsup",
      "older wells were dug deeper than newer wells because tools were better then.|opp",
      "rain in Tor has become much heavier since the year 2000 than it was before.|unsup",
      "Deeper new wells and dry old ones point to falling groundwater.")
    N(6, "Researchers gave two groups of shoppers the same coffee. One group was told it cost $2 a cup, the other that it cost $8. The second group rated the coffee as "
         "much better tasting. Since the coffee was identical, the result suggests that _______",
      "the stated price shaped how much people enjoyed the coffee.",
      "more expensive coffee is usually made from better beans than cheap coffee.|unsup",
      "shoppers in the study could tell the difference between the two coffees.|opp",
      "most people prefer coffee that costs less than $5 a cup at a café.|irr",
      "The coffee was the same, so only the stated price differed.")
    N(7, "Pottery from the island of Karo is decorated with a spiral pattern found nowhere else. Archaeologists digging at Lenn, a town 300 kilometers away on the mainland, "
         "found many pieces of pottery with the same spiral, but chemical tests show the clay came from near Lenn, not from Karo. This suggests that _______",
      "the pots found at Lenn were made there in the Karo style.",
      "Karo's potters traveled to Lenn and brought clay from their island to make pots there.|opp",
      "the spiral pattern was first invented in Lenn and later spread to the island of Karo.|unsup",
      "the pottery found at Lenn was made more recently than any pottery found on Karo.|unsup",
      "The design is Karo's but the clay is local to Lenn, so the pots were made in Lenn in Karo's style.")
    N(5, "A city replaced its bus timetables with a phone app that shows when the next bus will arrive. After the change, the number of riders under 30 rose, "
         "but the number of riders over 70 fell. One explanation is that _______",
      "many older riders found the app harder to use than the printed timetables.",
      "the city's buses began running much less often once the app was introduced.|unsup",
      "younger riders preferred the printed timetables to the new phone app.|opp",
      "the number of people over 70 living in the city had suddenly doubled.|opp",
      "The change helped younger riders and hurt older ones, which fits difficulty with the app.")
    N(6, "The fish in Lake Senn are mostly small. A study found that for decades, fishers in the lake have been required to release any fish under 20 centimeters "
         "but may keep larger ones. The researchers suggest that the rule has _______",
      "favored fish that stay small, since they survived to reproduce.",
      "caused the lake's fish to grow larger than fish in lakes without such a rule.|opp",
      "had no effect on the size of the fish that live in the lake.|unsup",
      "made fishers stop visiting the lake altogether over the decades.|unsup",
      "If only big fish are removed, small fish survive to breed, so the population stays small.")
    N(4, "The coastal town of Ard gets heavy fog nearly every summer morning. Its old houses all have small windows on the side facing the sea and large windows "
         "on the side facing the hills. The builders most likely _______",
      "wanted to keep sea fog out while still letting in light.",
      "had too little glass to put windows on the hill side of the houses.|opp",
      "lived in the town only during winter, when there was no fog.|unsup",
      "built the houses after all the fog in the area had cleared.|unsup",
      "Small windows face the foggy sea and large ones face away, which fits avoiding fog.")
    N(7, "Historian Pia Lund studied letters sent from the port of Hask between 1700 and 1750. Letters to inland towns took about ten days to arrive until 1730, "
         "when the time dropped to four days. No new roads were built in that period, but Hask's records show that it began paying riders to carry mail in relays in 1729. "
         "This suggests that the faster delivery was most likely due to _______",
      "the new relay system, not to better roads.",
      "a new road that shortened the distance to inland towns.|opp",
      "a sharp drop in the number of letters people sent.|unsup",
      "better weather in the years after 1730 than before.|unsup",
      "No new roads were built, and the relay system began just before delivery sped up.")
    N(5, "In a study, people who wrote down three things they were grateful for each evening slept about 20 minutes longer than people who wrote down three events "
         "from their day. Because both groups spent the same time writing, the study suggests that _______",
      "what people wrote about, not the writing itself, affected sleep.",
      "writing for any reason in the evening makes people fall asleep faster.|opp",
      "people who sleep longer are more likely to feel grateful the next day.|rev",
      "people in both groups slept about the same amount each night.|opp",
      "Writing time was equal, so the difference comes from what was written.")
    N(6, "Botanist Rui Okafor noticed that a species of wildflower in the Merrin Hills blooms in May on south-facing slopes but in June on north-facing slopes. "
         "South-facing slopes in the hills receive more sun and warm earlier in spring. Okafor's observations suggest that the flower's blooming time _______",
      "depends at least partly on how warm its surroundings become in spring.",
      "is the same everywhere in the Merrin Hills, regardless of slope.|opp",
      "is controlled entirely by how much rain falls on each slope.|unsup",
      "has shifted to later dates over the past several decades.|unsup",
      "Warmer slopes bloom earlier, which links bloom time to warmth.")
    N(5, "A bakery started labeling its bread with the day it was baked. Sales of day-old bread, which had been sold beside fresh bread at the same price, dropped sharply, "
         "while sales of fresh bread rose. This suggests that before the labels, _______",
      "many customers could not tell which loaves had been baked that day.",
      "most customers preferred day-old bread to fresh bread.|opp",
      "the bakery charged more for day-old bread than for fresh.|opp",
      "the bakery baked bread only once every two days.|unsup",
      "Once customers could tell, they avoided day-old bread, so they could not tell before.")
    N(7, "Two neighboring valleys have the same soil and climate. In the Ellen Valley, farmers have planted hedges between their fields for centuries; in the Corra Valley, "
         "hedges were removed in the 1960s. Today, the Ellen Valley has three times as many bird species. A researcher cautions, however, that the Ellen Valley also has more "
         "streams, so the difference in birds _______",
      "cannot be credited to the hedges alone without more evidence.",
      "proves that hedges are the main reason birds choose a valley.|ovr",
      "shows that streams are harmful to most of the area's birds.|opp",
      "means the Corra Valley's soil is poorer than the Ellen Valley's.|opp",
      "More streams is a rival explanation, so hedges alone are not shown to be the cause.")
    N(6, "When the town of Fesk lowered its speed limit from 50 to 30 kilometers per hour, crashes fell by 40 percent. In the same year, the nearby town of Garr, "
         "which kept its 50 kilometers per hour limit, saw no change in crashes. This comparison suggests that _______",
      "the lower limit, not a regional cause, likely reduced crashes in Fesk.",
      "crashes in both towns fell because the weather was unusually mild that year in the region.|opp",
      "drivers in Garr were already driving more slowly than drivers in Fesk.|unsup",
      "lowering speed limits always leads to fewer crashes in every town.|ovr",
      "A regional cause would have affected Garr too; only Fesk changed.")
    N(5, "Ice cores drilled in the Holm Glacier contain thin layers of ash. Each layer matches the chemical makeup of ash from Mount Vel, a volcano 200 kilometers away. "
         "Scientists can therefore use the ash layers to _______",
      "identify past eruptions of Mount Vel and estimate when they happened.",
      "predict exactly when Mount Vel will erupt again in the future.|ovr",
      "measure how fast the Holm Glacier is moving today.|irr",
      "show that the glacier formed after Mount Vel stopped erupting.|opp",
      "Ash matching Vel records its eruptions in the layered ice.")
    N(6, "In a survey of 2,000 adults, those who owned dogs reported walking more each week than those who did not. But many of the dog owners said they had already "
         "been regular walkers before getting a dog. The survey therefore _______",
      "does not show that owning a dog causes people to walk more.",
      "proves that getting a dog makes people walk more each week.|ovr",
      "shows that people who walk less are more likely to get dogs.|opp",
      "suggests that most adults in the survey owned at least one dog.|unsup",
      "People who already walked may have chosen dogs, so dog ownership is not shown to cause walking.")
    N(4, "The river otters at the Brenn Wildlife Park are active during the day. In the wild, however, otters of the same species living near busy towns are mostly "
         "active at night. One likely reason is that wild otters near towns _______",
      "avoid people by staying hidden during the busy daytime hours.",
      "find much more food during the day than at night.|opp",
      "are fed by park workers during the day.|irr",
      "live much longer than otters in the wildlife park.|unsup",
      "Night activity near busy towns fits avoiding people during the day.")
    return e.items
