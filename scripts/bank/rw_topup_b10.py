"""Coverage top-up batch 10 (2026-11-04): close four Reading and Writing gaps against the Mastery counts.

Text structure and purpose (RW-CAS-02, +21), rhetorical synthesis (RW-EOI-02, +20), textual evidence findings
(RW-IAI-02, +20) and form, structure and sense (RW-SEC-02, +19). Invented people, places and studies throughout.
Mostly bands 5 to 7. All drafts that need an independent blind solve and human review.
"""
from __future__ import annotations

from rw_build import CONV, Entries

SYNTH = "{goal} Which choice most effectively uses relevant information from the notes to accomplish this goal?"
INTRO = "While researching a topic, a student has taken the following notes:\n"
SUPPORT = "Which finding, if true, would most directly support {who}'s {what}?"
WEAKEN = "Which finding, if true, would most directly weaken {who}'s {what}?"
PURPOSE = "Which choice best states the main purpose of the text?"
STRUCTURE = "Which choice best describes the overall structure of the text?"
FUNCTION = "Which choice best describes the function of the sentence that begins '{start}' in the text as a whole?"


def _w(s: str) -> tuple[str, str]:
    text, code = s.rsplit("|", 1)
    return text, code


def structure() -> list[dict]:
    e = Entries("RW-CAS-02", "RW-CAS2", 6616, start=420)

    def I(d: int, stim: str, stem: str, ok: str, w1: str, w2: str, w3: str, expl: str) -> None:
        e.add(d, stem, ok, [_w(w) for w in (w1, w2, w3)], expl, stimulus=stim)

    I(5, "Every spring, volunteers in the town of Dell carry toads across a busy road to the pond where the toads breed. Before the program began, "
         "hundreds of toads were killed by cars each year. Last spring, volunteers counted only eleven deaths.",
      PURPOSE, "To describe a volunteer effort and the result it has had.",
      "To argue that the road through Dell should be closed to cars every spring.|ovr",
      "To explain why toads return to the same pond each year to breed.|unsup",
      "To compare the number of toads in Dell with those in other towns.|unsup",
      "The text describes the toad crossings and reports far fewer deaths.")
    I(6, "Many people think of deserts as lifeless. The Okan Desert, however, holds more than 400 species of plants. Most of them sprout only after "
         "the rare heavy rains, flower within weeks, and leave seeds that can wait in the soil for years until the next storm.",
      STRUCTURE, "It gives a common view of deserts, then describes a desert that challenges it.",
      "It describes a desert's climate and then explains why rain there has become rarer.|unsup",
      "It lists the plants of a desert and then ranks them by how long they live.|unsup",
      "It presents a view of deserts and then gives evidence that confirms it.|rev",
      "Common view (lifeless), then the Okan Desert's many plants as a counterexample.")
    I(7, "Economist Hana Ruiz studied why some small shops survive when a large store opens nearby. Shops that tried to match the large store's prices "
         "usually closed within three years. Shops that survived instead offered things the large store did not, such as repairs, advice or rare goods. "
         "Competing on price, Ruiz concludes, is usually a losing strategy for small shops.",
      FUNCTION.format(start="Shops that survived"), "It describes what set the surviving shops apart from those that closed.",
      "It explains how the large store set the prices of its goods.|unsup",
      "It gives the main reason that large stores open near small shops.|unsup",
      "It suggests that small shops should lower their prices to compete.|opp",
      "It contrasts the survivors' strategy with the failed price-matching strategy.")
    I(5, "The Mira Bridge was closed for repairs for two years. During that time, a ferry carried people across the river. Many riders liked the ferry so much "
         "that the city kept it running after the bridge reopened.",
      PURPOSE, "To explain how a temporary service became a lasting one.",
      "To argue that bridges should be replaced with ferries in every city.|ovr",
      "To describe the repairs that were made to the Mira Bridge.|unsup",
      "To compare the cost of running the ferry with the cost of the bridge.|unsup",
      "The ferry began as a stopgap and was kept because riders liked it.")
    I(6, "Scientists long assumed that the deep-sea octopus Graneledon guarded its eggs for only a few months. Then a robot camera filmed one female "
         "on the same rock for four and a half years, without leaving to feed. The finding has led researchers to wonder how other deep-sea animals "
         "manage such long waits.",
      STRUCTURE, "It states an assumption, reports an observation that overturns it, and notes a question it raises.",
      "It describes an animal's diet, explains how it hunts, and then describes where it lives.|unsup",
      "It states an assumption, gives evidence that supports it, and then describes the robot camera.|rev",
      "It compares two octopuses, explains which lives deeper, and then describes their eggs.|unsup",
      "Assumption (months), observation (four and a half years), new question.")
    I(7, "Some critics call the architect Ola Brandt's buildings plain. Her concrete walls are bare, and her windows are simple rectangles. But visitors often "
         "remark on how the light changes inside them through the day. Brandt placed each window, she explained, to frame a particular view at a particular hour.",
      FUNCTION.format(start="But visitors often"), "It introduces a quality that complicates the critics' view.",
      "It gives further evidence that the buildings are plain.|opp",
      "It explains how the architect chose her building materials.|unsup",
      "It describes the views that the windows were placed to frame.|det",
      "'But' turns from the critics' 'plain' to the changing light visitors notice.")
    I(5, "In the city of Ober, a program pays older residents a small fee to share their spare rooms with university students. Students pay less than they "
         "would for an apartment, and many residents say they enjoy the company. The program now matches about 300 pairs a year.",
      PURPOSE, "To describe a housing program and the benefits it offers to both groups.",
      "To argue that every university should build more housing for students.|ovr",
      "To explain why the price of apartments has risen in the city of Ober.|unsup",
      "To compare the ages of the students and residents in the program.|unsup",
      "The text explains the program and what students and residents gain.")
    I(6, "When the Hessel Dam was removed in 2014, engineers expected salmon to return to the upper river within a decade. Salmon were seen there within a year. "
         "Biologists now think some fish had been waiting below the dam for a chance to move upstream.",
      FUNCTION.format(start="Biologists now think"), "It offers an explanation for the result just described.",
      "It explains why the engineers decided to remove the dam.|unsup",
      "It repeats the engineers' original expectation about the salmon.|det",
      "It argues that other dams should be removed as quickly as possible.|ovr",
      "It explains why salmon returned so much sooner than expected.")
    I(7, "The composer Ivo Marr wrote his early pieces for full orchestras. In his forties, after losing much of his hearing, he turned to music for a single piano, "
         "which he could feel through the floor as he played. Many listeners consider these late, quiet pieces his finest work.",
      STRUCTURE, "It describes a composer's early work, explains a change in his music, and gives a view of his later work.",
      "It describes a composer's childhood, explains how he learned to play, and then lists his teachers by name.|unsup",
      "It argues that a composer's orchestral pieces are better than his piano pieces and explains why most critics agree.|opp",
      "It describes a composer's hearing loss and then explains how doctors tried to treat it during his forties.|unsup",
      "Early orchestral work, the shift to piano after hearing loss, then listeners' view of the late pieces.")
    I(5, "The town library of Ruse began lending tools in 2020. Members can borrow drills, ladders and sewing machines for a week at a time. "
         "Librarians say the tools are now borrowed more often than many of the library's books.",
      PURPOSE, "To describe a library's tool-lending service and how popular it has become.",
      "To argue that libraries should stop lending books and lend only tools.|ovr",
      "To explain how to use the tools that the library lends to members.|unsup",
      "To compare the price of buying tools with the price of renting them.|unsup",
      "The text describes the service and says the tools are borrowed often.")
    I(6, "For centuries, mapmakers drew the island of Tessa as a single piece of land. In 1880, a sailor found a narrow channel that cuts it in two at high tide. "
         "Maps since then show two islands, though people who live there still speak of Tessa as one place.",
      STRUCTURE, "It describes how an island was mapped, then a discovery that changed the maps, then a detail about local usage.",
      "It describes an island's history, then explains how it was settled, and then lists its main towns and villages.|unsup",
      "It describes a sailor's voyages, then explains why he was sailing near the island, and then describes his ship.|unsup",
      "It describes how an island was mapped, then argues that the newer maps are wrong and should be corrected.|ovr",
      "Old maps, the channel discovery, new maps, and how residents still speak.")
    I(7, "A study of 5,000 hospital patients found that those whose rooms looked out on trees went home, on average, a day earlier than those whose rooms faced a wall. "
         "The researchers caution that patients were not assigned rooms at random. Sicker patients, for instance, may have been placed in rooms nearer the nurses' station, "
         "which faced the wall.",
      FUNCTION.format(start="The researchers caution"), "It raises a limitation that could explain the study's result in another way.",
      "It reports the main finding of the study of hospital patients.|det",
      "It explains how the hospital decided which rooms faced the trees.|unsup",
      "It argues that the study proves that views of trees help patients heal.|opp",
      "It warns that room assignment, not the view, might explain the difference.")
    I(5, "The Fell River once flooded the town of Cray almost every spring. In the 1950s, the town planted a wide strip of wetland along the river's banks. "
         "The wetland soaks up extra water, and Cray has had only two floods since.",
      PURPOSE, "To explain how a town reduced flooding by planting wetland.",
      "To argue that every river should be lined with a wide strip of wetland.|ovr",
      "To describe the plants and birds that now live in the wetland near Cray.|unsup",
      "To compare the floods in Cray with floods in other towns along the river.|unsup",
      "The text gives the problem, the wetland solution and its effect.")
    I(6, "Most people believe that cats dislike water. Yet the Turkish Van breed often swims in lakes and ponds, and some owners report their cats climbing into the bath. "
         "Breeders think the trait may have helped the cats survive near the large lake where the breed first appeared.",
      STRUCTURE, "It states a common belief, gives a counterexample, and suggests why the counterexample exists.",
      "It describes a breed of cat, explains how it was named, and then lists the colors it comes in.|unsup",
      "It states a common belief, gives evidence for it, and then explains how cats can be trained to swim.|rev",
      "It compares two breeds of cat, then explains which one is more popular with owners in cities.|unsup",
      "Belief (cats dislike water), the Turkish Van as exception, then a possible reason.")
    I(7, "The novelist Pia Esker sets every book in the same small town, and characters from one novel often appear briefly in another. Readers who follow the series "
         "come to know the town's streets and families as well as their own. Esker has said she wanted readers to feel they had lived there.",
      FUNCTION.format(start="Esker has said"), "It gives the author's stated aim for the approach described earlier.",
      "It describes the streets and families of the town in the novels.|det",
      "It explains why some readers dislike Esker's series of novels.|unsup",
      "It suggests that Esker plans to set her next book in a new town.|unsup",
      "It gives Esker's reason for linking her novels in one town.")
    I(5, "Researchers at the Lund Zoo trained their elephants to lift a foot on command. The trick has a practical use: keepers can now check the elephants' feet "
         "for cracks and infections without sedating the animals.",
      PURPOSE, "To explain the practical reason for a trick that zoo elephants learned.",
      "To argue that elephants should no longer be kept in zoos for any reason.|ovr",
      "To describe how elephants in the wild care for their own feet each day.|unsup",
      "To compare the intelligence of elephants with that of other zoo animals.|unsup",
      "The text describes the trick and why it is useful.")
    I(6, "A city that installed speed cameras on Grant Avenue saw crashes there fall by half. But crashes on nearby Fulton Street, which had no cameras, rose. "
         "Some drivers, it seems, simply switched routes to avoid the cameras.",
      STRUCTURE, "It reports a result, adds a related change elsewhere, and then offers an explanation for both.",
      "It describes a city street, explains how it was built, and then gives the number of cars that use it.|unsup",
      "It reports a result, gives a second example of the same result, and then argues for more cameras.|opp",
      "It compares two streets, explains which one is wider, and then describes the speed limits on each.|unsup",
      "Result on Grant, the rise on Fulton, then route switching as the explanation.")
    I(7, "Ancient Romans wrote that the city of Velia was famous for its wine. Archaeologists, however, have found few signs of vineyards near Velia but many large jars "
         "of a type used to store wine from other regions. Velia may have been famous not for making wine but for trading it.",
      STRUCTURE, "It gives an ancient claim, presents evidence that does not fit it, and offers a revised reading of the claim.",
      "It describes an ancient city, explains how it was destroyed, and then describes how it was rebuilt by later settlers.|unsup",
      "It gives an ancient claim, presents evidence that confirms it, and then describes the jars found at the site.|rev",
      "It compares two ancient cities, explains which one made better wine, and then describes the city's vineyards.|unsup",
      "Ancient claim (famous for wine), contrary evidence, then 'trading it' as a revision.")
    I(5, "Many hikers on Mount Orr carry plastic water bottles. Since 2022, the park has placed refill stations at five trailheads. The park says that the number of "
         "bottles found as litter on its trails has dropped by more than half.",
      PURPOSE, "To report a change a park made and an improvement that followed.",
      "To argue that plastic bottles should be banned from all parks in the country.|ovr",
      "To explain how the refill stations clean the water that hikers drink.|unsup",
      "To compare the number of hikers on Mount Orr with other mountains.|unsup",
      "The text reports the refill stations and the drop in litter.")
    I(6, "Pianist Lio Tran practices new pieces at half speed for weeks before playing them at full tempo. This can seem painfully slow. But Tran says that slow practice "
         "lets her notice small mistakes that would be lost at speed, and that fixing them early saves time in the end.",
      FUNCTION.format(start="This can seem"), "It grants an objection to the method that the text then answers.",
      "It describes how many hours the pianist practices on a typical day.|unsup",
      "It gives the main reason the pianist practices slowly.|det",
      "It argues that the method wastes too much of the pianist's time.|ovr",
      "It grants that the method seems slow, and 'But' then gives Tran's defense.")
    I(7, "The ornithologist Sol Banerjee counted birds in the same forest every May for forty years. His notebooks show that several species now arrive about ten days "
         "earlier than when he began. Because few records of this length exist, other scientists now use his counts to study how warming springs affect migration.",
      PURPOSE, "To show how one researcher's long-term records have become valuable to other scientists.",
      "To argue that every forest should be monitored by a scientist for at least forty years.|ovr",
      "To explain why some species of birds stopped coming to the forest after forty years.|unsup",
      "To describe the methods that ornithologists use to tell bird species apart in a forest.|unsup",
      "The text describes the records, what they show, and how other scientists now use them.")
    return e.items


def synthesis() -> list[dict]:
    e = Entries("RW-EOI-02", "RW-EOI2", 6794, start=420)

    def S(d: int, goal: str, notes: list[str], ok: str, w1: str, w2: str, w3: str, expl: str) -> None:
        stim = INTRO + "\n".join(f"- {n}" for n in notes)
        e.add(d, SYNTH.format(goal=goal), ok, [_w(w) for w in (w1, w2, w3)], expl, stimulus=stim)

    S(5, "The student wants to emphasize the difference in the two rivers' lengths.",
      ["The Ashe River is 320 kilometers long.", "The Bran River is 1,100 kilometers long.", "Both rivers flow into Lake Mott."],
      "The Bran River, at 1,100 kilometers, is more than three times as long as the 320-kilometer Ashe River.",
      "Both the Ashe River and the Bran River flow into Lake Mott, which is fed by several other rivers as well.|goal",
      "The Ashe River, which flows into Lake Mott, is 320 kilometers long from its source to its mouth on the lake.|goal",
      "Lake Mott is fed by the Bran River, which is 1,100 kilometers long and flows through several different regions.|goal",
      "Only the key compares the two lengths.")
    S(6, "The student wants to present the study's main finding.",
      ["Sociologist Ana Pereira studied 300 families in the city of Lerna.", "She asked parents how often they ate dinner together.",
       "Children in families who ate together at least five nights a week reported less stress.", "The study took place in 2022."],
      "Pereira found that Lerna children whose families ate dinner together at least five nights a week reported less stress.",
      "In 2022, sociologist Ana Pereira studied 300 families in the city of Lerna by asking parents about their dinners.|goal",
      "Sociologist Ana Pereira asked parents in 300 families in the city of Lerna how often they ate dinner together.|goal",
      "A 2022 study by sociologist Ana Pereira looked at family dinners in the city of Lerna, where 300 families took part.|goal",
      "Only the key states what Pereira found.")
    S(6, "The student wants to explain why the festival is held at night.",
      ["The Lumen Festival is held each August in the town of Brisk.", "Artists project moving images onto old factory walls.",
       "The images can be seen only after dark.", "About 40,000 people attend."],
      "Because its moving images, projected onto old factory walls, can be seen only after dark, Brisk's Lumen Festival is held at night.",
      "Each August, about 40,000 people attend the Lumen Festival in the town of Brisk, where artists display their work.|goal",
      "The Lumen Festival, held in the town of Brisk every August, draws about 40,000 people to see the work of artists.|goal",
      "Artists at the Lumen Festival in Brisk project moving images onto old factory walls for about 40,000 visitors.|goal",
      "Only the key gives the reason for the night timing: the images need darkness.")
    S(7, "The student wants to emphasize a similarity between the two inventors' approaches.",
      ["Engineer Rosa Lind designed a low-cost water filter in 2009.", "Engineer Kofi Asante designed a low-cost solar lamp in 2012.",
       "Both inventors tested early versions in villages and changed their designs based on users' comments.",
       "Lind's filter is used in Peru; Asante's lamp is used in Ghana."],
      "Both Lind and Asante tested early versions of their inventions in villages and changed the designs based on users' comments.",
      "Lind designed a low-cost water filter in 2009, and three years later, Asante designed a low-cost solar lamp.|goal",
      "Lind's low-cost water filter is used in Peru, while Asante's low-cost solar lamp is used in the country of Ghana.|goal",
      "Engineer Rosa Lind designed a water filter, and engineer Kofi Asante designed a solar lamp that is used in Ghana.|goal",
      "Only the key names what the two approaches share.")
    S(5, "The student wants to introduce the museum to an audience unfamiliar with it.",
      ["The Corbel Museum is in the city of Dunmore.", "It opened in 1998.", "It collects old maps and globes.", "Its oldest map dates from 1490."],
      "The Corbel Museum in Dunmore, which opened in 1998, collects old maps and globes, including a map from 1490.",
      "Dunmore is home to a map that dates from 1490, the oldest one that is held in the collection of the Corbel Museum.|goal",
      "Opened in 1998, the Corbel Museum is in the city of Dunmore, where it has welcomed visitors for over two decades.|goal",
      "The oldest map in the Corbel Museum, which opened in 1998, was made in 1490, more than five centuries ago.|goal",
      "An unfamiliar audience needs to know what the museum is; only the key says it collects maps and globes.")
    S(6, "The student wants to emphasize the cost savings of the new system.",
      ["The town of Erl switched its streetlights to LED bulbs in 2021.", "The old bulbs cost $180,000 a year to run.",
       "The LED bulbs cost $70,000 a year to run.", "The LED bulbs also last about four times longer."],
      "Switching its streetlights to LED bulbs cut Erl's yearly lighting cost from $180,000 to $70,000.",
      "In 2021, the town of Erl switched its streetlights to LED bulbs, which last about four times longer than the old bulbs.|goal",
      "The town of Erl, which switched to LED streetlight bulbs in 2021, chose bulbs that last about four times longer.|goal",
      "LED bulbs last about four times longer than the old bulbs, so the town of Erl switched its streetlights in 2021.|goal",
      "Only the key states the difference in yearly cost.")
    S(7, "The student wants to contrast the two scientists' views of the fossil.",
      ["A 2020 dig in the Sarna Hills found a fossil of a small, feathered animal.",
       "Paleontologist Ines Moro thinks the animal could fly.",
       "Paleontologist Tom Okoro thinks its feathers were for warmth, not flight.",
       "The fossil is about 150 million years old."],
      "Moro thinks the feathered animal found in the Sarna Hills could fly, but Okoro thinks its feathers were for warmth.",
      "A 2020 dig in the Sarna Hills found a fossil, about 150 million years old, of a small animal covered with feathers.|goal",
      "Paleontologist Ines Moro thinks that the small, feathered animal found in the Sarna Hills in 2020 was able to fly.|goal",
      "Tom Okoro, a paleontologist, thinks the feathers of the 150-million-year-old animal were mainly a way of staying warm.|goal",
      "Only the key sets Moro's view against Okoro's.")
    S(5, "The student wants to describe what the program does.",
      ["The Open Bench program started in 2017 in the city of Hale.", "It places benches with free books at bus stops.",
       "Riders may take a book and leave another.", "The program now has 60 benches."],
      "Hale's Open Bench program places benches with free books at bus stops, where riders may take a book and leave another.",
      "The Open Bench program, which started in the city of Hale in 2017, now has a total of 60 benches across the city.|goal",
      "Started in 2017, the Open Bench program in the city of Hale has grown steadily and now has 60 benches in all.|goal",
      "Since 2017, the city of Hale has been home to the Open Bench program, which has grown to include 60 benches.|goal",
      "Only the key says what the program actually does.")
    S(6, "The student wants to explain the cause of the change.",
      ["The number of fireflies in Tolan County fell by 60 percent between 2000 and 2020.",
       "Fireflies use flashes of light to find mates.",
       "During those years, the county added thousands of bright outdoor lights.",
       "Researchers found that the lights made it harder for fireflies to see one another's flashes."],
      "Thousands of new outdoor lights made it harder for Tolan County's fireflies to see one another's mating flashes, so their numbers fell.",
      "The number of fireflies in Tolan County fell by 60 percent between 2000 and 2020, according to a group of researchers.|goal",
      "Fireflies, including those in Tolan County, use flashes of light in order to find mates during the summer months.|goal",
      "Between 2000 and 2020, Tolan County added thousands of bright outdoor lights along its roads and in its towns.|goal",
      "Only the key links the lights to the fireflies' decline.")
    S(7, "The student wants to make a generalization about the kind of project described in the notes.",
      ["Projects in which members of the public collect scientific data are called citizen science.",
       "In the Garden Bee Count, 8,000 volunteers counted bees in their yards for one hour.",
       "The count took place across the state of Merrin in 2023.",
       "Scientists used the data to map where bee numbers were lowest."],
      "In citizen science projects such as the Garden Bee Count, members of the public collect data that scientists can use.",
      "In 2023, 8,000 volunteers across the state of Merrin counted the bees in their yards for one hour each as part of a project.|goal",
      "Scientists used data from the Garden Bee Count to make a map of where in Merrin the numbers of bees were lowest.|goal",
      "The Garden Bee Count took place in 2023 across the state of Merrin, where 8,000 volunteers took part in the count.|goal",
      "A generalization about the kind of project describes citizen science in general; only the key does that.")
    S(5, "The student wants to emphasize how long the tradition has lasted.",
      ["Every New Year's Day, residents of Fenwick swim in the cold harbor.", "The first swim was held in 1904.",
       "About 500 people take part each year.", "Swimmers raise money for the town's lifeboat crew."],
      "Fenwick's New Year's Day swim in the cold harbor has been held every year since 1904.",
      "About 500 people swim in Fenwick's cold harbor each New Year's Day to raise money for the lifeboat crew.|goal",
      "Every New Year's Day, about 500 residents of Fenwick swim in the cold water of the town's harbor.|goal",
      "Swimmers in Fenwick's harbor on New Year's Day raise money each year for the town's lifeboat crew.|goal",
      "Only the key gives the start date that shows the tradition's length.")
    S(6, "The student wants to identify the material used in the artwork.",
      ["Artist Dara Kell made a large wall hanging called *Tide*.", "It is made of 30,000 bottle caps collected from beaches.",
       "It hangs in the lobby of the Harlan Library.", "It took two years to complete."],
      "Dara Kell's wall hanging *Tide* is made of 30,000 bottle caps that were collected from beaches.",
      "Artist Dara Kell's large wall hanging *Tide*, which took two years to finish, hangs in the Harlan Library.|goal",
      "Hanging in the lobby of the Harlan Library, *Tide* is a large wall hanging by the artist Dara Kell.|goal",
      "*Tide*, a large wall hanging by the artist Dara Kell, took a total of two years to complete.|goal",
      "Only the key names the material: bottle caps.")
    S(7, "The student wants to emphasize the advantage of the new method over the old one.",
      ["Farmers in the Ollo Valley used to water crops by flooding their fields.",
       "Flooding a field uses about 10,000 liters of water per hectare each week.",
       "Drip lines deliver water directly to plant roots.",
       "Drip lines use about 4,000 liters per hectare each week."],
      "Drip lines, which deliver water to plant roots, use 6,000 fewer liters per hectare each week than flooding fields does.",
      "Farmers in the Ollo Valley used to water their crops by flooding their fields with water from nearby rivers.|goal",
      "Flooding a field uses about 10,000 liters of water per hectare each week, according to farmers in the Ollo Valley.|goal",
      "Drip lines, which use about 4,000 liters of water per hectare each week, deliver water directly to plant roots.|goal",
      "The advantage is a comparison; only the key states how much less water drip lines use.")
    S(5, "The student wants to present the main idea of the poem to readers who have not read it.",
      ["Poet Leon Abara published 'Salt' in 2015.", "The poem describes his grandmother cooking.",
       "Its main idea is that small daily acts can carry family memory.", "It is 24 lines long."],
      "In 'Salt,' Leon Abara suggests through his grandmother's cooking that small daily acts can carry family memory.",
      "Leon Abara's poem 'Salt,' which was published in 2015, is 24 lines long and describes the poet's grandmother.|goal",
      "Published in 2015, the poem 'Salt' by Leon Abara describes his grandmother as she cooks in her kitchen.|goal",
      "'Salt,' a 24-line poem by Leon Abara, was published in 2015 and is about the poet's grandmother cooking.|goal",
      "Only the key states the poem's main idea.")
    S(6, "The student wants to emphasize that the result surprised the researchers.",
      ["Researchers in the city of Tarr expected that adding bike lanes would slow car traffic.",
       "They measured average car speeds before and after the lanes were built.",
       "Average car travel times did not change.", "The lanes were added in 2021."],
      "The Tarr researchers expected new bike lanes to slow car traffic, but average car travel times did not change.",
      "Researchers in the city of Tarr measured average car speeds both before and after new bike lanes were built in 2021.|goal",
      "In 2021, the city of Tarr added bike lanes, and researchers measured the average speed of cars on those streets.|goal",
      "Average car travel times on Tarr's streets did not change after bike lanes were added there in the year 2021.|goal",
      "A surprise needs both the expectation and the result; only the key gives both.")
    S(7, "The student wants to emphasize a difference between the two species' nests.",
      ["The cliff swallow and the bank swallow both live along the Rell River.",
       "Cliff swallows build nests of mud on cliff faces.",
       "Bank swallows dig tunnels into sandy riverbanks.", "Both species eat flying insects."],
      "Cliff swallows build mud nests on cliff faces, while bank swallows dig tunnels into sandy riverbanks.",
      "Both the cliff swallow and the bank swallow live along the Rell River, where they eat flying insects.|goal",
      "Flying insects are the main food of both the cliff swallow and the bank swallow along the Rell River.|goal",
      "The bank swallow, which lives along the Rell River, digs tunnels into sandy riverbanks for its nests.|goal",
      "Only the key contrasts the two kinds of nest.")
    S(6, "The student wants to explain the purpose of the device.",
      ["The Moss Meter was invented by student Yara Benn in 2023.", "It is a small box that hangs on a tree.",
       "It measures air pollution by tracking how quickly moss on its surface changes color.", "It costs about $15 to make."],
      "Yara Benn's Moss Meter measures air pollution by tracking how quickly the moss on its surface changes color.",
      "The Moss Meter, which was invented in 2023 by a student named Yara Benn, costs only about $15 to make.|goal",
      "Invented in 2023 by student Yara Benn, the Moss Meter is a small box that is designed to hang on a tree.|goal",
      "The Moss Meter is a small box that hangs on a tree, and it costs about $15 to make, according to Yara Benn.|goal",
      "Only the key says what the device is for.")
    S(5, "The student wants to compare the ages of the two buildings.",
      ["The Ward Mill was built in 1790.", "It is in the town of Stoke.", "The Penn Mill was built in 1885.", "It is in the town of Rowe."],
      "Built in 1790, the Ward Mill in Stoke is almost a century older than Rowe's Penn Mill, built in 1885.",
      "The Ward Mill is in the town of Stoke, while the Penn Mill is in the nearby town of Rowe.|goal",
      "The Penn Mill, which is in the town of Rowe, was built in the year 1885 by local workers.|goal",
      "The town of Stoke is home to the Ward Mill, which was built there in the year 1790.|goal",
      "Only the key compares the two building dates.")
    S(6, "The student wants to identify a limitation of the study.",
      ["Psychologist Ken Ito studied whether naps improve memory.", "He tested 40 university students.",
       "Students who napped remembered more words than students who did not.",
       "All the students were between 19 and 22 years old."],
      "Because Ito studied only 40 university students aged 19 to 22, his nap results may not apply to other ages.",
      "Psychologist Ken Ito found that students who napped remembered more words than students who did not nap.|goal",
      "Ken Ito, a psychologist, studied whether taking naps improves memory by testing a group of 40 university students.|goal",
      "Students in Ito's study who took naps remembered more words, which suggests that naps can improve memory.|goal",
      "Only the key names a limitation: the small, narrow age group.")
    S(7, "The student wants to emphasize the scale of the migration.",
      ["Each autumn, red crabs on Lorn Island walk from the forest to the sea to breed.",
       "About 40 million crabs make the trip.", "The trip takes about a week.", "Roads are closed to protect them."],
      "Each autumn, about 40 million red crabs on Lorn Island walk from the forest to the sea to breed.",
      "Each autumn, roads on Lorn Island are closed so that red crabs can safely walk from the forest to the sea.|goal",
      "Red crabs on Lorn Island travel from the forest to the sea to breed, a trip that takes them about a week.|goal",
      "On Lorn Island, red crabs make a trip from the forest to the sea each autumn in order to breed there.|goal",
      "Only the key gives the number of crabs, which shows the scale.")
    return e.items


def findings() -> list[dict]:
    e = Entries("RW-IAI-02", "RW-IAI2", 6830, start=400)

    def F(d: int, stim: str, who: str, what: str, ok: str, w1: str, w2: str, w3: str, expl: str, weaken: bool = False) -> None:
        stem = (WEAKEN if weaken else SUPPORT).format(who=who, what=what)
        e.add(d, stem, ok, [_w(w) for w in (w1, w2, w3)], expl, stimulus=stim)

    F(5, "Biologist Nora Adeyemi hypothesizes that the striped pattern on the Fenn moth's wings helps it hide from birds on tree bark.",
      "Adeyemi", "hypothesis",
      "Birds found striped moth models on bark far less often than plain models.",
      "Fenn moths with stripes live slightly longer in labs than moths without stripes.|irr",
      "Birds found striped and plain moth models on bark at about the same rate.|opp",
      "Fenn moths are most active at night, when most birds are asleep.|irr",
      "Striped models being found less often shows the stripes help the moths hide.")
    F(6, "Historian Raul Medina argues that the town of Ashcombe grew in the 1850s mainly because of a new railway station.",
      "Medina", "argument",
      "Ashcombe's population was rising fast a decade before the station opened.",
      "Many of the new houses in Ashcombe were built close to the railway station.|opp",
      "The railway station in Ashcombe was designed by a well-known architect.|irr",
      "Several other towns along the same line also gained railway stations.|irr",
      "Growth that began a decade earlier cannot mainly be due to the station.", weaken=True)
    F(6, "Economist Lia Novak claims that offering free bus rides increases the number of people who ride buses.",
      "Novak", "claim",
      "After the city of Varn made buses free, weekday ridership rose by 35 percent within a year.",
      "Bus drivers in the city of Varn reported that riders were friendlier after the change to free rides.|irr",
      "Most riders in Varn said they would prefer more frequent buses to free rides if they had to choose.|irr",
      "After Varn made buses free, the number of riders stayed almost exactly the same as before the change.|opp",
      "A rise in ridership after free fares supports the claim.")
    F(7, "Ecologist Ben Tal hypothesizes that the Lark Valley's frogs call less often at night because of traffic noise, not because of cooler temperatures.",
      "Tal", "hypothesis",
      "On nights when the valley road was closed, frogs called as often as before the road opened, whatever the temperature.",
      "Frogs in the Lark Valley call more often on warm nights than they do on cold nights, according to recordings.|irr",
      "The Lark Valley road was built about twenty years ago and carries more trucks each year than it did before.|det",
      "Frogs in the valley called less often on cold nights even when the valley road was closed to all traffic.|opp",
      "Calling returned when the noise stopped, regardless of temperature, which isolates noise as the cause.")
    F(5, "Psychologist Amara Lowe claims that people remember lists better when they say the words aloud.",
      "Lowe", "claim",
      "Volunteers who read a list aloud recalled more words than volunteers who read it silently.",
      "Volunteers who read a list aloud said that the task felt slightly harder than reading silently.|irr",
      "Volunteers recalled the same number of words whether they read the list aloud or silently.|opp",
      "Volunteers who read the list aloud took a little longer to finish reading it.|irr",
      "Better recall after reading aloud supports the claim.")
    F(6, "Archaeologist Sun Park argues that the people of ancient Kerra traded with distant coastal towns.",
      "Park", "argument",
      "Kerra's oldest houses held seashells from a coast 400 kilometers away.",
      "Kerra's people grew wheat and barley in fields near the city walls.|irr",
      "Kerra's houses were built mostly of stone from a nearby quarry.|irr",
      "No objects from outside the region have been found at Kerra.|opp",
      "Shells from a distant coast in Kerra's houses point to trade with coastal towns.")
    F(7, "Botanist Ruth Ochoa hypothesizes that the Marn lily blooms earlier in the city than in the countryside because city soil is warmer.",
      "Ochoa", "hypothesis",
      "Country lilies in soil heated to city levels bloomed as early as city lilies.",
      "Marn lilies in the city grow, on average, slightly taller than those in the countryside.|irr",
      "City lilies bloom earlier than countryside lilies by about two weeks in most years.|det",
      "Countryside lilies in heated soil bloomed no earlier than those in unheated soil.|opp",
      "Heating the soil alone reproduced the early bloom, supporting warm soil as the cause.")
    F(6, "Sociologist Erin Moss claims that people who live near parks exercise more than people who do not.",
      "Moss", "claim",
      "Residents within 500 meters of a park reported more hours of exercise each week than residents farther away.",
      "Residents who live near parks reported knowing more of their neighbors by name than residents farther away.|irr",
      "Residents within 500 meters of a park and those farther away reported the same hours of exercise each week.|opp",
      "Most of the parks in the study had been built within the last twenty years by the city government.|irr",
      "More exercise among those near parks supports the claim.")
    F(5, "Marine biologist Tomas Reyes hypothesizes that the Velo reef fish change color to signal danger to other fish.",
      "Reyes", "hypothesis",
      "When one fish changed color, nearby fish quickly hid in the reef.",
      "Velo reef fish change color more often in warm water than in cold water.|irr",
      "Velo reef fish are found only on reefs in shallow water near the shore.|irr",
      "Nearby fish ignored color changes and kept feeding as before.|opp",
      "Others hiding when one fish changes color fits a danger signal.")
    F(7, "Historian Ada Finch argues that the 1820 decline in Port Hollis's trade was caused mainly by a new tax, not by the silting of its harbor.",
      "Finch", "argument",
      "Port Hollis's trade fell sharply in 1820, but harbor depth records show no change until 1835.",
      "The new tax in Port Hollis was introduced in 1820 and was among the highest of any port in the region.|det",
      "Merchants at Port Hollis complained in letters about both the new tax and the shallow harbor.|irr",
      "Records show that Port Hollis's harbor became too shallow for large ships in about 1819.|opp",
      "If the harbor did not change until 1835, silting cannot explain the 1820 decline, leaving the tax.")
    F(6, "Engineer Mei Lan claims that painting roofs white reduces the energy buildings use for cooling.",
      "Lan", "claim",
      "Buildings with new white roofs used 20 percent less power for cooling than similar buildings.",
      "Owners of buildings with white roofs said that their roofs had to be cleaned more often than dark roofs.|irr",
      "Buildings with white roofs and similar buildings with dark roofs used the same amount of electricity for cooling.|opp",
      "White roof paint costs slightly more than dark roof paint at most of the stores the engineers surveyed.|irr",
      "Lower cooling energy for white-roofed buildings supports the claim.")
    F(5, "Zoologist Peter Odum hypothesizes that the Rask squirrel buries nuts in more places when other squirrels are watching.",
      "Odum", "hypothesis",
      "Rask squirrels used more burial sites when watched than when alone.",
      "Rask squirrels bury more nuts in autumn than they do in spring.|irr",
      "Rask squirrels used the same number of burial sites whether or not others were nearby.|opp",
      "Rask squirrels prefer acorns to most other kinds of nuts.|irr",
      "More sites when watched directly supports the hypothesis.")
    F(6, "Linguist Kai Boateng argues that children learn new words more quickly from stories read aloud than from word lists.",
      "Boateng", "argument",
      "Children learned more new words from stories than from lists of the same words.",
      "Children who were read stories aloud said they enjoyed the reading sessions more than they enjoyed word lists.|irr",
      "Children who studied word lists learned the same number of new words as children who were read stories.|opp",
      "Children in the study were between five and seven years old and attended three different schools.|irr",
      "Better learning from stories than from lists of the same words supports the argument.")
    F(7, "Climatologist Rena Shah claims that the shrinking of the Tolle Glacier since 1990 is due mainly to warmer summers, not to reduced winter snowfall.",
      "Shah", "claim",
      "Winter snowfall on the Tolle Glacier has stayed steady since 1990, while summer temperatures have risen.",
      "The Tolle Glacier has lost about a third of its ice since 1990, according to measurements from satellites.|det",
      "Winter snowfall on the Tolle Glacier has fallen by half since 1990, while summer temperatures have stayed steady.|opp",
      "Several other glaciers in the same mountain range have also shrunk since 1990, though at different rates.|irr",
      "Steady snowfall rules out the rival cause, and warmer summers fit Shah's claim.")
    F(5, "Nutritionist Gina Holt claims that students who eat breakfast pay attention better in morning classes.",
      "Holt", "claim",
      "Teachers rated breakfast eaters as more attentive in morning classes than students who skipped it.",
      "Students who ate breakfast said they enjoyed their morning classes more than their afternoon classes.|irr",
      "Teachers rated students who ate breakfast and students who skipped it as equally attentive in class.|opp",
      "Students who ate breakfast usually ate cereal, toast or fruit before leaving home in the morning.|irr",
      "Higher attention ratings for breakfast eaters support the claim.")
    F(6, "Art historian Leo Brandt argues that the painter Mira Sol changed her style in 1932 because she moved to the coast.",
      "Brandt", "argument",
      "Sol's paintings from the months just after her move already show the new style, while those just before do not.",
      "Sol's paintings from 1932 sold for higher prices than the paintings she had made in earlier years of her career.|irr",
      "Sol began using the new style in 1929, three years before she moved from the city to the coast.|opp",
      "Several other painters of Sol's time also moved from cities to the coast during the 1930s.|irr",
      "A style change that begins right after the move supports the move as the cause.")
    F(7, "Ecologist Dev Rao hypothesizes that wolves returning to the Harrow Forest have helped young aspen trees grow by keeping deer away from riverbanks.",
      "Rao", "hypothesis",
      "Since the wolves returned, deer spend less time near Harrow's rivers, and young aspens there have grown taller.",
      "Since the wolves returned, the number of deer in the Harrow Forest has stayed about the same as before.|det",
      "Young aspens grew just as slowly near Harrow's rivers after the wolves returned as they had before.|opp",
      "Wolves in the Harrow Forest hunt mostly at night and travel up to 30 kilometers in a single day.|irr",
      "Deer avoiding rivers plus aspen growth there matches the mechanism Rao proposes.")
    F(6, "Economist Tara Quill claims that a store's sales rise when it plays slow music.",
      "Quill", "claim",
      "On days the store played slow music, shoppers stayed longer and spent more than on days with fast music.",
      "Shoppers at the store said that they preferred fast music to slow music when they were asked.|irr",
      "On days the store played slow music, shoppers spent the same amount as on days with fast music.|opp",
      "The store played music only during the busiest hours of each day, from noon to six in the evening.|irr",
      "Higher spending on slow-music days supports the claim.")
    F(5, "Geologist Ama Darko hypothesizes that the Hollow Cave formed when underground water dissolved limestone.",
      "Darko", "hypothesis",
      "The cave's walls are limestone and show marks left by flowing water.",
      "The cave is about 3 kilometers long and has several large rooms.|irr",
      "The cave's walls are granite, which water rarely dissolves.|opp",
      "The cave is home to several species of bats and insects.|irr",
      "Limestone walls marked by water fit formation by dissolving water.")
    F(7, "Psychologist Owen Grey argues that people perform worse on puzzles when they are told the puzzles measure intelligence, because the label makes them anxious.",
      "Grey", "argument",
      "People told the puzzles measured intelligence scored lower and felt more anxious than those told they were games.",
      "People who were told that the puzzles measured intelligence took slightly longer to begin the first puzzle.|irr",
      "People who were told the puzzles measured intelligence scored the same as those who were told they were games.|opp",
      "People who were told the puzzles were games said they would like to try more puzzles in a later session.|irr",
      "Lower scores plus more anxiety under the intelligence label fit both parts of the argument.")
    return e.items


def form() -> list[dict]:
    e = Entries("RW-SEC-02", "RW-SEC2", 6657, start=400)

    def F(d: int, text: str, ok: str, w1: str, w2: str, w3: str, expl: str) -> None:
        assert "_______" in text
        e.add(d, CONV, ok, [_w(w) for w in (w1, w2, w3)], expl, stimulus=text)

    F(5, "The collection of letters, which the museum bought last year, _______ notes from several famous writers.",
      "contains", "contain|agr", "are containing|agr", "have contained|agr", "The subject is the singular 'collection'.")
    F(6, "Either the coach or the players _______ going to speak at the awards dinner.",
      "are", "is|agr", "has been|agr", "was|agr", "With 'either... or', the verb agrees with the nearer subject, the plural 'players'.")
    F(5, "By the time the rescue team arrived, the hikers _______ shelter in a small cave.",
      "had found", "find|tense", "will find|tense", "are finding|tense", "The finding happened before the team arrived, so the past perfect fits.")
    F(6, "The committee announced _______ decision after a long meeting on Thursday.",
      "its", "their|agr", "it's|word", "they're|word", "'Committee' acting as one body is singular and takes 'its'.")
    F(5, "Each of the students in the class _______ a short speech about a local hero.",
      "gives", "give|agr", "are giving|agr", "have given|agr", "'Each' is singular.")
    F(6, "Walking along the beach at sunset, _______",
      "Lena found a perfect spiral shell.", "a perfect spiral shell was found by Lena.|mod", "the shell that Lena found was a perfect spiral.|mod",
      "a perfect spiral shell caught Lena's eye.|mod", "The person walking must follow the modifier: Lena.")
    F(5, "The bakery's famous bread, made with flour from local farms, _______ out by noon most days.",
      "sells", "sell|agr", "are selling|agr", "have sold|agr", "The subject is the singular 'bread'.")
    F(6, "The number of visitors to the national park _______ every summer for the past decade.",
      "has risen", "have risen|agr", "are rising|agr", "rise|agr", "'The number' is singular, and 'for the past decade' calls for the present perfect.")
    F(7, "Among the items found in the old ship _______ a brass compass and a captain's logbook.",
      "were", "was|agr", "is|agr", "has been|agr", "The subject comes after the verb: 'a compass and a logbook' is plural.")
    F(5, "Next spring, the city _______ a new bike path along the river.",
      "will open", "opened|tense", "has opened|tense", "was opening|tense", "'Next spring' points to the future.")
    F(6, "The scientists compared the new samples with _______ collected ten years earlier.",
      "those", "that|agr", "them|agr", "it|agr", "The pronoun stands for plural 'samples', and 'those collected' is the standard form.")
    F(6, "Having finished the final chapter, _______",
      "the author sent the manuscript to her editor.", "the manuscript was sent to the editor by the author.|mod",
      "the editor received the manuscript from the author.|mod", "the author's manuscript was sent to her editor.|mod",
      "The one who finished the chapter, the author, must follow the modifier.")
    F(5, "Neither of the two bridges _______ wide enough for large trucks.",
      "is", "are|agr", "were|agr", "have been|agr", "'Neither' is singular.")
    F(7, "The results of the survey, which was sent to every household in the county, _______ that most residents support the new park.",
      "show", "shows|agr", "is showing|agr", "has shown|agr",
      "The subject is the plural 'results'; 'of the survey' and the 'which' clause are not the subject.")
    F(5, "The tour guide told the visitors to keep _______ phones silent inside the cathedral.",
      "their", "his or her|agr", "its|agr", "they're|word", "The antecedent 'visitors' is plural.")
    F(6, "Last year, the orchestra _______ in twelve cities and recorded two albums.",
      "performed", "performs|tense", "will perform|tense", "has been performing|tense", "'Last year' and 'recorded' set the action in the past.")
    F(6, "The village's oldest house, along with its barn and stables, _______ to the town in 1950.",
      "was donated", "were donated|agr", "are donated|agr", "have been donated|agr", "'Along with' does not make the subject plural; 'house' is singular, and 1950 calls for the past.")
    F(7, "The researcher's notebooks, each filled with sketches and measurements, _______ now kept in the university library.",
      "are", "is|agr", "was|agr", "has been|agr", "The subject is the plural 'notebooks'; 'each filled with...' is a modifier.")
    F(5, "If the weather is clear tomorrow, the students _______ the comet through the school's telescope.",
      "will see", "saw|tense", "have seen|tense", "had seen|tense", "'Tomorrow' with a present-tense 'if' clause calls for the future.")
    return e.items
