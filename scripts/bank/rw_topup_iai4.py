"""Top-up batch 3 for Inferences (RW-IAI-04), written 2026-11-03 after the bank coverage audit.

The earlier inference items are short and mostly easy. These use research-summary passages of about 60 to 110 words
whose last sentence breaks off at a blank, as on the real test, and lean toward bands 5 to 7. Invented people,
places and studies. All are drafts that need an independent blind solve and human review.
"""
from rw_build import Entries

STEM = "Which choice most logically completes the text?"


def _w(s: str) -> tuple[str, str]:
    text, code = s.rsplit("|", 1)
    return text, code


def build() -> list[dict]:
    e = Entries("RW-IAI-04", "RW-IAI4", 5701, start=200)

    def N(d, stim, ok, w1, w2, w3, expl):
        assert stim.endswith("_______"), stim[-30:]
        e.add(d, STEM, ok, [_w(w) for w in (w1, w2, w3)], expl, stimulus=stim)

    N(5, "Biologists studying the desert shrub creosote bush noticed that young plants rarely grow close to adult ones. One explanation is that adult roots release chemicals "
         "that stop seedlings from growing. But when researchers planted seedlings near adult shrubs and gave them extra water, the seedlings grew normally. "
         "This finding suggests that _______",
      "competition for water, rather than chemicals from adult roots, may keep seedlings from growing near adult shrubs.",
      "chemicals released by adult roots are the main reason that seedlings fail to grow near adult creosote shrubs.|opp",
      "creosote seedlings grow better in shade than in full sun, which is why few seedlings survive in open desert.|irr",
      "adult creosote shrubs need much less water than young plants do in order to survive in the desert.|unsup",
      "Adding water removed the problem, which points to water, not root chemicals.")
    N(4, "In the 1920s, the town of Merrow's population doubled. Most newcomers worked at a new textile mill. When the mill closed in 1958, the population fell sharply, "
         "and many houses stood empty for years. The town's history thus suggests that its population was _______",
      "closely tied to the jobs that the mill provided.",
      "unaffected by the opening or closing of the mill.|opp",
      "already shrinking before the mill was built.|unsup",
      "made up mostly of farmers rather than workers.|unsup",
      "The population rose with the mill and fell when it closed.")
    N(6, "Linguists have noticed that the word for 'tea' in many languages sounds like either 'te' or 'cha.' Languages of places that first received tea by sea, through ports "
         "where Dutch traders were active, tend to use forms like 'te,' while places that received tea overland along trade routes tend to use forms like 'cha.' "
         "This pattern suggests that the word a language uses for tea may _______",
      "reflect the route by which tea first reached the people who speak it.",
      "show how much tea the speakers of that language drink each year.|irr",
      "depend on whether the language is spoken near a sea or far inland today.|und",
      "reveal which kind of tea grows best in the region where it is spoken.|unsup",
      "The split tracks sea versus land routes of arrival, so the word reflects the route.")
    N(5, "A study of 300 commuters in the city of Halvard found that people who cycled to work reported lower stress than people who drove. However, the cyclists also lived, "
         "on average, much closer to their workplaces, so their trips were shorter. Because shorter trips may themselves reduce stress, the study's findings _______",
      "do not show that cycling, rather than trip length, is what lowered the cyclists' stress.",
      "prove that switching from driving to cycling would lower the stress of any commuter in Halvard.|ovr",
      "show that people who live far from work are more likely to choose cycling.|rev",
      "suggest that drivers in Halvard have longer working days than cyclists do.|unsup",
      "Trip length is a rival explanation, so cycling's role is not shown.")
    N(7, "Archaeologists excavating the ancient city of Tamra found that its houses were built from mud brick until about 900 BCE, after which most new houses used cut stone. "
         "Stone requires far more labor to quarry and shape, and no new quarrying tools from that period have been found. Some scholars therefore propose that around 900 BCE, "
         "Tamra _______",
      "gained access to more workers, perhaps through population growth or new forms of organized labor.",
      "suffered a long period of drought that made it impossible to produce enough mud to make bricks.|unsup",
      "invented new quarrying tools that made it much easier to cut and shape large blocks of stone.|opp",
      "was abandoned by most of its residents, who moved to nearby cities built from mud brick.|opp",
      "Stone needs more labor and there were no new tools, so more labor is the likely change.")
    N(4, "Honeybees returning to a hive perform a 'waggle dance' that tells other bees where flowers are. In one experiment, researchers moved a hive at night to a new field. "
         "The next morning, bees that had danced the day before gave directions that pointed to empty ground, as if the hive had not moved. This suggests that the bees' dances _______",
      "are based on their memory of earlier trips rather than on where the hive is now.",
      "change immediately to match the new location whenever the hive is moved at night.|opp",
      "are mainly used to warn other bees about dangers near the hive.|unsup",
      "are performed only after a bee has visited many different flowers.|unsup",
      "Directions still fit the old location, so they came from memory.")
    N(6, "Many art historians have assumed that the painter Ilse Varn worked slowly, since she finished only about forty paintings. Her recently discovered account books, however, "
         "show that she spent most of each year teaching and running a framing shop, and painted only during summers. Taken together, these records suggest that her small output "
         "_______",
      "reflects how little time she had for painting rather than a slow way of working.",
      "proves that she painted more slowly than any other artist of her generation.|ovr",
      "was caused by the difficulty of selling her paintings to the collectors of her own time.|unsup",
      "resulted from the time she spent framing paintings that she had made herself.|unsup",
      "She painted only in summers, so few paintings need not mean slow work.")
    N(5, "The marsh frog calls loudly at night but falls silent when a bat flies nearby. Researchers found that the bats that live in the frog's range hunt by listening for prey. "
         "Frogs kept in tanks where recorded bat calls were played called much less often than frogs that heard no bats. These results suggest that the frogs' silence _______",
      "helps them avoid being found by predators that hunt by sound.",
      "is caused by the cooler air temperatures that come with nightfall.|irr",
      "helps them hear the calls of other frogs more clearly at night.|unsup",
      "makes it easier for them to find insects to eat in the dark.|unsup",
      "Bats hunt by sound; frogs go quiet when bats are near.")
    N(7, "Economists studying the city of Ostrel noticed that rents rose fastest in neighborhoods near new subway stations. Yet in two neighborhoods where stations opened, "
         "rents barely changed. Both of those neighborhoods had strict limits on new construction, so few new residents could move in even as demand grew. "
         "This suggests that the effect of a new station on rents may _______",
      "depend partly on whether new housing can be built to let more people move in nearby.",
      "be the same in every neighborhood, whatever local rules say about building new housing.|opp",
      "be larger in neighborhoods with strict limits, where demand for housing grows fastest.|rev",
      "disappear entirely once a subway station has been open for more than a few years.|unsup",
      "The two exceptions share building limits, so the effect seems to depend on housing rules.")
    N(3, "Every autumn, the maple trees on Hollow Hill turn red about two weeks before the maples in the valley below. The hill is higher and colder than the valley. "
         "Since cold nights are known to speed up the change in leaf color, the early color on the hill is likely _______",
      "caused by the hill's chillier nights.",
      "caused by the trees being older there.|unsup",
      "a sign that the trees on the hill are unhealthy.|unsup",
      "due to the valley receiving less rain.|irr",
      "Colder hill plus cold speeding color change gives the inference.")
    N(6, "In a study of 60 restaurants, those that listed prices without dollar signs ('18' rather than '$18.00') had customers who spent slightly more per meal. "
         "The researchers proposed that dollar signs remind diners that they are spending money. If this explanation is correct, then a menu that _______",
      "spells out prices in words, such as 'eighteen dollars,' should also lead diners to spend somewhat less.",
      "removes the dollar signs from its prices should lead diners to spend much less on each meal than before.|rev",
      "lists dishes without any prices at all should lead diners to order fewer dishes than other menus.|unsup",
      "includes a dollar sign before each price should lead diners to spend more than menus without them.|rev",
      "Words like 'dollars' are also reminders of money, so they should lower spending as well.")
    N(5, "The Selva River once flooded its valley every spring, spreading fresh silt across the fields. After a dam was built upstream in 1971, the floods stopped. "
         "Farmers in the valley soon found that their harvests were declining and that they needed to buy fertilizer for the first time. This suggests that the floods had been _______",
      "renewing the soil's fertility each year.",
      "destroying most of the valley's crops.|opp",
      "caused by rain that fell in the valley.|unsup",
      "too small to have any effect on the valley's fields.|opp",
      "Without the floods, fields needed fertilizer, so the silt had been fertilizing them.")
    N(7, "Philosophers have long debated whether people who keep promises do so because they fear punishment or because they value being trustworthy. In an experiment, "
         "volunteers promised to complete a dull task for a stranger whom they would never meet, with no way for anyone to learn whether they did it. "
         "Most completed the task anyway. If the volunteers believed that their choices could not be observed, this result suggests that _______",
      "fear of punishment cannot fully explain why people keep promises.",
      "most people keep promises only when they expect to be rewarded for doing so.|unsup",
      "people keep promises to strangers more often than to friends.|unsup",
      "fear of punishment is the main reason people keep promises.|opp",
      "No one could observe or punish them, yet they kept the promise.")
    N(4, "Geologists studying the cliffs at Bray Point found a layer of seashells 40 meters above today's sea level. The shells belong to species that live only in shallow ocean water. "
         "This suggests that the rocks at Bray Point _______",
      "once lay beneath shallow ocean water.",
      "were formed by a volcano that erupted near the coast long ago and has since gone quiet.|unsup",
      "contain shells that were carried up the cliffs by seabirds.|unsup",
      "have always stood 40 meters above the level of the sea.|opp",
      "Shallow-water shells high up mean the land was once under shallow sea.")
    N(6, "When the city of Dunmore made its museums free in 2016, attendance rose by 40 percent. Surveys found, however, that most of the increase came from people who had already "
         "visited museums regularly and now came more often. The share of residents who had never visited a museum changed very little. These findings suggest that removing "
         "admission fees _______",
      "did little on its own to attract people who had not been museum visitors before.",
      "was the main reason that many residents visited a museum for the first time.|opp",
      "caused regular museum visitors to come less often than they had before.|rev",
      "had no effect at all on the total number of visits to the city's museums.|opp",
      "The rise came from regulars; first-time visitors barely changed.")
    N(5, "A team of chemists found that a common garden plant, the blue sage, contains a compound that kills certain bacteria in the laboratory. "
         "The amount of the compound in a single leaf, however, is less than one hundredth of what was needed to kill the bacteria in tests. "
         "So although the finding is promising, chewing the leaves _______",
      "is unlikely to provide enough of the compound to fight the bacteria.",
      "is the best way to prevent infections caused by these bacteria.|ovr",
      "would provide much more of the compound than the amounts used in laboratory tests.|opp",
      "is how people in the past treated infections caused by bacteria.|unsup",
      "A leaf has under a hundredth of the needed amount.")
    N(7, "Historian Ruth Akande noticed that letters written by sailors on the merchant ship Halcyon between 1840 and 1850 rarely mention storms, though the ship's log records dozens. "
         "The letters were sent home to families, and many mention that the writers did not want to cause worry. Akande concludes that the letters are a poor guide to _______",
      "the dangers the sailors actually faced, since the writers seem to have left them out on purpose.",
      "the feelings of the sailors' families, since the families did not write back to the sailors.|unsup",
      "the number of storms the Halcyon met, since the ship's log was probably invented by the captain.|unsup",
      "the sailors' daily routines, since the letters were written only when the ship was in port.|unsup",
      "Writers avoided worrying families, so letters understate danger.")
    N(4, "The Cerro library offers two kinds of study rooms: quiet rooms, where talking is not allowed, and group rooms. Records show that the quiet rooms are almost always full "
         "during exam weeks, while the group rooms are busiest at other times. This suggests that during exam weeks, students _______",
      "prefer working alone in silence.",
      "avoid visiting the library at all.|opp",
      "prefer studying in large groups.|opp",
      "find the quiet rooms too noisy.|unsup",
      "Quiet rooms fill up during exams.")
    N(6, "Some astronomers proposed that the reddish color of the moon Callo comes from iron-rich dust blown from a nearby volcanic moon. If so, the side of Callo that faces "
         "the volcanic moon should be redder than the side that faces away. Images from the probe Lark-2, however, show that both sides are equally red, which suggests that _______",
      "the dust explanation may be wrong or incomplete, since it predicts a difference that is not seen.",
      "the volcanic moon has stopped erupting, since no fresh dust has reached Callo for a very long time.|unsup",
      "the side of Callo facing the volcanic moon receives more dust than the side that faces away.|opp",
      "Callo's red color comes from iron-rich dust blown across space from the nearby volcanic moon.|opp",
      "The prediction fails, which counts against the explanation.")
    N(5, "Before the 1800s, most clocks in a country were set by local noon, so towns a few hundred kilometers apart kept slightly different times. That changed when railways spread, "
         "since timetables needed every station to agree on the time. In many countries, standard time zones were adopted soon after railways became common, suggesting that _______",
      "the needs of railways helped drive the change to standard time.",
      "towns had always kept exactly the same time as one another.|opp",
      "railways ran more slowly after standard time zones were adopted.|rev",
      "local noon was easier to measure after railways were built.|unsup",
      "Timetables needed one time, and zones followed the railways.")
    N(7, "Neuroscientists found that people who learned to juggle showed growth in brain areas that track moving objects. After three months without juggling, the growth had largely "
         "disappeared. However, those who had learned once relearned the skill much faster than first-time learners. This suggests that some effect of learning _______",
      "remains even after the visible brain growth fades, because relearning was faster.",
      "disappears completely once a person stops practicing a skill for three months or more.|opp",
      "depends on how old the person was when they first learned to juggle.|unsup",
      "is stronger in people who never stop practicing than in people who rest.|unsup",
      "The growth faded but relearning was faster, so something persisted.")
    N(3, "Night-blooming flowers are often white or pale. Many of them are pollinated by moths that fly after dark, when there is little light to see colors by. "
         "The pale color of these flowers may therefore _______",
      "make them easier for moths to find at night.",
      "help them attract birds during the day.|irr",
      "protect them from the cold temperatures of the night.|unsup",
      "keep moths from landing on their petals.|opp",
      "Pale flowers stand out in low light for night pollinators.")
    N(6, "Researchers compared two groups of students learning a language app. One group got a reminder notification each day; the other did not. In the first week, "
         "students who got reminders used the app twice as often. By the sixth week, however, both groups used it about equally, and students who got reminders reported "
         "ignoring most of them. This suggests that the reminders _______",
      "had a strong early effect that faded as students grew used to them.",
      "had no effect on how often students used the app at any point in the study.|opp",
      "became more effective over time as students formed the habit of using the app.|rev",
      "caused students to stop using the app entirely by the sixth week of the study.|ovr",
      "Twice as much use at first, equal use later, and reminders ignored.")
    N(5, "On the island of Brenn, the local crows crack walnuts by dropping them onto rocks. Crows on the nearby island of Feld, where there are no walnut trees, "
         "do not drop objects at all. When walnut trees were planted on Feld, the crows there began dropping walnuts within a few years, but only after Brenn crows "
         "had been seen visiting Feld. This suggests that the Feld crows _______",
      "may have learned the behavior by watching crows from Brenn.",
      "had been dropping walnuts long before the trees were planted.|opp",
      "were unable to crack walnuts by any method at all.|unsup",
      "taught the walnut-dropping behavior to the crows of Brenn.|rev",
      "The behavior appeared only after Brenn crows visited.")
    N(7, "Economic historian Lucia Ferrante studied a 1730 law in the duchy of Orsa that banned the export of raw wool, meant to help local weavers. Over the next decade, "
         "local cloth production did rise. But sheep farmers, now unable to sell abroad at higher prices, reduced their flocks, and by 1745 wool was scarce and expensive "
         "for the weavers. Ferrante concludes that the law's benefits for weavers were _______",
      "eventually undercut by its effects on the supply of wool.",
      "the reason that sheep farmers expanded their flocks.|rev",
      "greater in 1745 than in the decade after 1730.|opp",
      "unrelated to the amount of wool that the duchy's farmers produced.|opp",
      "Production rose at first, but the law shrank the flocks and made wool scarce.")
    N(4, "In a survey of 1,000 households, families with a dog spent about 30 more minutes outdoors each day than families without one. Dogs need to be walked, "
         "often several times a day. The survey's results therefore suggest that owning a dog _______",
      "may lead families to spend more time outside.",
      "causes families to move to larger houses with yards.|unsup",
      "makes families less likely to own a cat.|irr",
      "reduces the time families spend walking.|opp",
      "Walking dogs takes people outside.")
    N(6, "The novelist Pavel Rusk published his first three novels under a pen name and his last two under his own name. Critics at the time praised the last two as a sudden "
         "leap in skill. But a recent study of Rusk's drafts shows that he wrote all five novels in the same four-year period and simply chose when to publish each. "
         "This suggests that the critics' sense of a 'leap' _______",
      "may have been shaped by the change of name rather than by any real change in his writing.",
      "was correct, since the last two novels were written many years after the first three.|opp",
      "was caused by the long gap between the writing of his first and his last novel.|opp",
      "came from Rusk's decision to stop publishing novels after the first three appeared.|unsup",
      "The novels were written together, so the 'leap' likely came from the name change.")
    N(5, "A city tested two designs for crosswalks. At intersections with painted stripes only, about 40 percent of drivers stopped for waiting pedestrians. "
         "At intersections that also had flashing lights activated by a button, about 80 percent stopped. Based on these results, adding flashing lights to more crosswalks would likely _______",
      "increase the share of drivers who stop for pedestrians.",
      "make drivers less likely to notice the painted stripes on the road.|unsup",
      "cause fewer pedestrians to use the city's crosswalks.|unsup",
      "have no effect on how drivers behave at intersections.|opp",
      "Stopping doubled with lights.")
    N(7, "Some researchers argue that the decline of the Hallan bumblebee is caused mainly by a pesticide that farms began using in 2005. But the bee's numbers have fallen just as "
         "fast in national parks, where the pesticide has never been used, as on nearby farmland. If these counts are accurate, the pesticide _______",
      "is probably not the main cause of the decline, though it may still play some role.",
      "is the main cause of the decline, since the bee's numbers have fallen on farmland.|opp",
      "has spread from farmland into the national parks and harmed the bees living there.|unsup",
      "has no harmful effect on any species of bee that lives in or around farmland.|ovr",
      "Equal decline where the pesticide is absent argues against it as the main cause.")
    N(4, "The ruins at Kel Bara include a large hall with rows of stone benches facing a raised platform. Sound tests show that a person speaking normally on the platform "
         "can be heard clearly from every bench. This suggests that the hall was probably designed for _______",
      "speeches or performances given to an audience.",
      "storing grain and other food for the winter.|unsup",
      "housing families who lived in the settlement.|unsup",
      "keeping sound from reaching people on the benches.|opp",
      "Seating facing a platform with good acoustics points to an audience.")
    N(6, "A psychologist gave students a short reading test either in a quiet room or with recorded café noise. Students who said they usually studied in cafés did slightly better "
         "with the noise, while students who usually studied in silence did worse. The results suggest that whether background noise helps or hurts may _______",
      "depend on the conditions a person is used to working in.",
      "be the same for every student, whatever their study habits.|opp",
      "depend mainly on how difficult the reading test is.|unsup",
      "always hurt performance on reading tests of any kind.|ovr",
      "The effect differed by usual study setting.")
    N(5, "Records from the Tarrow orchard show that its apple trees produced large harvests in alternate years: heavy one year, light the next. "
         "Botanists know that a tree that sets very many fruit uses up stored energy, leaving less for forming flower buds for the following year. "
         "The orchard's pattern is therefore likely a result of _______",
      "heavy crops draining the trees' energy for the next year's flowers.",
      "the orchard's workers harvesting the apples only every other year.|unsup",
      "warmer weather in alternate years, which made the trees grow more fruit.|unsup",
      "the trees storing extra energy after each year with a heavy harvest.|rev",
      "A heavy year uses up energy, so fewer flowers the next year.")
    N(7, "Researchers counted the number of public benches in 30 towns and the number of older residents who reported walking daily. Towns with more benches had more daily walkers. "
         "However, towns with more benches were also flatter and had more parks. Without more information, the researchers can conclude only that benches _______",
      "are associated with more walking, not that they cause it.",
      "are the main reason that older residents walk every day.|ovr",
      "discourage walking in towns with many parks and hills.|opp",
      "are more common in towns with fewer older residents.|unsup",
      "Flatness and parks are confounds, so only an association is shown.")
    N(4, "Glass frogs have nearly transparent skin on their bellies. When resting on a leaf, they are hard for predators to spot, because the green of the leaf shows through their bodies. "
         "Their transparency is therefore most likely _______",
      "a form of camouflage.",
      "a sign of poor health.|unsup",
      "a way to attract mates.|unsup",
      "a result of their diet.|unsup",
      "Being hard to spot on leaves is camouflage.")
    N(6, "In the 1600s, the port of Velde imported large amounts of sugar, but town records list almost no sugar sold in local markets. Ship records show that much of the sugar was "
         "loaded onto other vessels within days of arriving. Historians therefore suspect that Velde served mainly as _______",
      "a transfer point for sugar bound for other places.",
      "the largest market for buying and selling sugar in the region.|opp",
      "a place where sugar was grown and refined.|unsup",
      "a port that banned the sale of sugar.|unsup",
      "Sugar was reloaded quickly and not sold locally.")
    N(5, "Many plants close their leaves at night. In an experiment, researchers kept a group of plants in constant light for a week. The plants continued to open and close their "
         "leaves on a roughly 24-hour cycle, even without any change in light. This suggests that the plants' leaf movements are controlled at least partly by _______",
      "an internal timekeeping system within the plants.",
      "the amount of water given to them each morning.|unsup",
      "changes in the light that reaches them during the day.|opp",
      "the temperature of the room in which they grew.|unsup",
      "The cycle persisted in constant light, so it is internal.")
    N(7, "A survey asked readers of the magazine Field Notes whether they supported a new national park, and 85 percent said yes. A columnist cited this as evidence of strong public "
         "support. But Field Notes is written for hikers and birdwatchers, and readers chose whether to answer. The survey therefore probably _______",
      "overstates how much the general public supports the park.",
      "shows that most hikers oppose new national parks.|opp",
      "understates how much hikers and birdwatchers support the park.|unsup",
      "measures the views of all voters in the country.|ovr",
      "A self-selected, outdoors-loving sample is likely more supportive than the public.")
    N(5, "Workers in the factory of the Linden Company were once paid by the number of items they made. When the company switched to a fixed hourly wage, the number of items "
         "made each hour fell slightly, but the share of items rejected for defects dropped by half. This suggests that paying by the item may have encouraged workers to _______",
      "work quickly at the expense of care.",
      "make fewer items than they could.|opp",
      "take more and longer breaks during each shift.|unsup",
      "check every item more carefully.|rev",
      "Under piece pay, output was higher but defects were twice as common.")
    N(6, "The town of Ashby banned cars from its main street on weekends. Shop owners feared they would lose customers. A year later, sales on weekends had risen, while weekday sales "
         "were unchanged. Shops on side streets, which still allowed cars, saw no change. These results suggest that the weekend ban _______",
      "likely helped, rather than hurt, the main street's shops.",
      "caused shoppers to move to the side streets on weekends instead.|unsup",
      "lowered sales on the main street on weekdays.|opp",
      "made no difference to sales on the main street.|opp",
      "Weekend sales rose only where the ban applied.")
    N(4, "Most octopuses live only one to two years. They grow quickly, reproduce once and then die. Because they have little time to learn from parents, which they never meet, "
         "the octopus's well-known problem-solving skills are probably _______",
      "learned on its own or built in from birth.",
      "taught to it by older octopuses living nearby.|opp",
      "the result of living for many decades.|opp",
      "found only in octopuses kept in tanks.|unsup",
      "With no parents and a short life, skills must come from instinct or self-learning.")
    return e.items
