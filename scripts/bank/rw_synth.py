"""Rhetorical synthesis (EOI-02), second version.

Replaces the first three EOI-02 batches. The stress test against the official practice tests found two
faults in those: the notes and options were far shorter than official ones, and the key was usually the
longest option. Here every option is a complete sentence of similar length and uses only facts in the notes.
"""
from rw_build import Entries

STEM = "{goal} Which choice most effectively uses relevant information from the notes to accomplish this goal?"
INTRO = "While researching a topic, a student has taken the following notes:\n"


def build() -> list[dict]:
    e = Entries("RW-EOI-02", "RW-EOI2", 940)

    def S(d, notes, goal, ok, w1, w2, w3, expl):
        stim = INTRO + "\n".join(f"- {n}" for n in notes)
        wr = [(w[: w.rfind("|")], w[w.rfind("|") + 1 :]) for w in (w1, w2, w3)]
        e.add(d, STEM.format(goal=goal), ok, wr, expl, stimulus=stim)

    S(3, ["The Nile River is about 6,650 kilometers long.", "It flows north from East Africa to the Mediterranean Sea.", "Each summer, heavy rains upstream caused the Nile to flood in Egypt.", "The floods left behind a layer of fertile silt.", "Ancient Egyptians planted wheat and barley in the silt after the water receded."],
      "The student wants to explain why the Nile was important to ancient Egyptian agriculture.",
      "Each summer's flood left a layer of fertile silt along the Nile, and ancient Egyptians planted wheat and barley in it once the water receded.",
      "The Nile flows about 6,650 kilometers from East Africa to the Mediterranean Sea, and in summer it overflowed its banks in Egypt after heavy rains fell upstream.|goal",
      "Ancient Egyptians grew wheat and barley near the Nile, which flows north through Egypt toward the Mediterranean Sea.|goal",
      "Heavy rains upstream caused the Nile to flood each summer, and the water covered much of the land in Egypt for weeks.|goal",
      "Only the correct choice ties the flood and silt to planting.")
    S(3, ["Sea otters live along the Pacific coast of North America.", "They have the thickest fur of any animal, with up to one million hairs per square inch.", "Unlike many marine mammals, sea otters have almost no blubber.", "Their dense fur traps a layer of air against the skin."],
      "The student wants to explain how sea otters stay warm in cold water.",
      "Having almost no blubber, sea otters rely on their dense fur, which holds a layer of air against the skin and keeps cold water away.",
      "Sea otters, which live along the Pacific coast of North America, have the thickest fur of any animal, with up to one million hairs per square inch.|goal",
      "Unlike many other marine mammals, sea otters have almost no blubber, and they spend most of their time in the waters of the Pacific.|goal",
      "With up to one million hairs per square inch, the sea otter's fur is thicker than that of any other animal that lives in the wild.|goal",
      "The correct choice links the fur and trapped air to warmth, given the lack of blubber.")
    S(4, ["In 2015, the city of Medford opened a light-rail line.", "Before the line opened, buses carried about 25,000 riders on an average weekday.", "By 2020, the light-rail line alone carried about 40,000 riders on an average weekday.", "Bus ridership in Medford remained near 25,000 during the same period."],
      "The student wants to emphasize the increase in public transit use in Medford.",
      "After the 2015 opening of Medford's light-rail line, weekday transit ridership rose from about 25,000 riders on buses to about 65,000 across buses and rail by 2020.",
      "Medford opened a light-rail line in 2015, and by 2020 the line was carrying about 40,000 riders on an average weekday, more than the buses carried.|goal",
      "Bus ridership in Medford stayed near 25,000 riders on an average weekday, even after the city opened a new light-rail line in 2015 and began running trains.|goal",
      "Before Medford opened its light-rail line in 2015, buses in the city carried about 25,000 riders on an average weekday, a number that later held steady.|goal",
      "Only the correct choice combines the figures to show the total increase (25,000 + 40,000 = 65,000).")
    S(4, ["Ada Lovelace was born in London in 1815.", "She studied mathematics with private tutors.", "In 1843, she published notes on Charles Babbage's proposed Analytical Engine.", "Her notes included a method for the machine to calculate a sequence of Bernoulli numbers.", "Many historians regard this method as the first published computer program."],
      "The student wants to introduce Ada Lovelace to an audience unfamiliar with her.",
      "Ada Lovelace, an English mathematician born in 1815, published a method in 1843 that many historians regard as the first computer program.",
      "Born in London in 1815, Ada Lovelace studied mathematics with private tutors before she turned her attention to Charles Babbage's machine.|goal",
      "In 1843, Lovelace published notes on Charles Babbage's proposed Analytical Engine, a machine that was designed to perform calculations.|goal",
      "Her notes on the Analytical Engine described a way for the machine to calculate a sequence of numbers named for Jacob Bernoulli.|goal",
      "The correct choice tells an unfamiliar reader who she was, when, and why she matters.")
    S(4, ["Researchers studied a coral reef off the coast of Belize.", "Before a fishing ban began in 2010, they counted 31 fish species on the reef.", "Two years after the ban began, they counted 47 species.", "The researchers also noted that the reef's coral cover did not change during this time."],
      "The student wants to present the study's main finding.",
      "Researchers who counted fish on a Belize reef found that the number of species rose from 31 to 47 within two years after a fishing ban began.",
      "A fishing ban began in 2010 on a coral reef off the coast of Belize, where researchers had counted 31 species of fish.|goal",
      "The researchers noted that the reef's coral cover did not change in the two years after the ban on fishing was put in place.|goal",
      "Counting fish on a reef off Belize, researchers recorded 47 species two years after the ban, which began in 2010, was started.|goal",
      "Only the correct choice states the before-and-after change that is the main finding.")
    S(5, ["A 2021 survey asked 3,000 commuters how satisfied they were with their jobs.", "Commuters who walked or biked for part of the trip reported higher satisfaction than other commuters.", "Commuters who drove alone reported the lowest satisfaction of any group.", "Satisfaction was rated on a scale of 1 to 10.", "The survey did not ask why the groups differed."],
      "The student wants to emphasize a contrast between two groups of commuters.",
      "In the 2021 survey, commuters who walked or biked part of the way reported higher job satisfaction than any other group, while those who drove alone reported the lowest.",
      "A 2021 survey of 3,000 commuters rated satisfaction on a scale of 1 to 10, and it did not ask why the different groups of commuters had different results.|goal",
      "Commuters who walked or biked part of the way reported higher job satisfaction than the other commuters did when they were surveyed in 2021.|goal",
      "In the same survey, commuters who drove alone gave the lowest satisfaction ratings of any group, though the survey did not ask them to explain.|goal",
      "Only the correct choice sets the two groups against each other.")
    S(5, ["Sourdough bread is made with a fermented starter instead of commercial yeast.", "The starter is a mixture of flour and water that contains wild yeast and bacteria.", "The wild yeast produces gas that makes the dough rise.", "The bacteria produce acids as they ferment.", "These acids give sourdough its tangy flavor."],
      "The student wants to explain how sourdough gets its characteristic flavor.",
      "Sourdough's tangy flavor comes from acids produced by the bacteria in its starter, a mixture that also contains wild yeast, which makes the dough rise.",
      "Sourdough is made with a fermented starter of flour and water instead of commercial yeast, and the starter contains wild yeast and bacteria.|goal",
      "The wild yeast in a sourdough starter produces gas that makes the dough rise, while the bacteria in the starter ferment and produce acids.|goal",
      "A starter, which is a mixture of flour and water, replaces the commercial yeast that bakers use in most other kinds of bread.|goal",
      "Only the correct choice connects the bacteria's acids to the flavor.")
    S(5, ["Researchers tested whether background noise affects learning.", "Students studied vocabulary lists either in a quiet room or with recorded café noise.", "On a test the next day, students in the noisy condition scored 8 percent lower on average.", "The gap was smaller for students who said they usually like to study with noise.", "The study included 120 students."],
      "The student wants to state the study's main result while acknowledging a qualification.",
      "Students who studied with recorded café noise scored 8 percent lower, on average, than students who studied in quiet, although the gap was smaller for those who like noise.",
      "The 120 students in the study memorized vocabulary lists in a quiet room or with recorded café noise, and they were tested on the lists the next day.|goal",
      "Students who said they usually like to study with noise showed a smaller gap between the two conditions than students who said they did not.|goal",
      "On a test the day after they studied, students in the noisy condition scored 8 percent lower on average than students in the quiet condition.|goal",
      "The correct choice gives both the result and the qualification.")
    S(5, ["The Library of Alexandria was founded in the third century BCE.", "Its founders hoped to collect a copy of every known written work.", "Ships entering the harbor were searched, and any scrolls found were copied for the library.", "Scholars at the library studied mathematics, astronomy, and medicine.", "The library employed copyists and translators."],
      "The student wants to describe how the library built its collection.",
      "To collect a copy of every known written work, the Library of Alexandria searched ships entering its harbor and kept copies of any scrolls it found.",
      "Founded in the third century BCE, the Library of Alexandria employed copyists and translators, and its scholars studied mathematics, astronomy, and medicine.|goal",
      "The founders of the Library of Alexandria hoped to hold a copy of every known written work, an ambitious goal for a library founded so long ago.|goal",
      "Scholars who worked at the Library of Alexandria studied several fields, and the library employed translators who could read texts in other languages.|goal",
      "Only the correct choice describes the method used to build the collection.")
    S(6, ["In 1854, a cholera outbreak struck the Soho district of London.", "Physician John Snow mapped the homes of the people who died.", "Most of the deaths were clustered around a public water pump on Broad Street.", "Snow persuaded local officials to remove the pump's handle.", "New cases declined soon afterward, though the outbreak may already have been fading."],
      "The student wants to summarize the steps Snow took to investigate the outbreak.",
      "Snow mapped where the victims of the 1854 outbreak lived, found that deaths clustered around a Broad Street pump, and persuaded officials to remove its handle.",
      "A cholera outbreak struck London's Soho district in 1854, and most of the deaths were clustered around a public water pump on Broad Street.|goal",
      "After officials removed the handle of a pump on Broad Street, new cases of cholera declined, although the outbreak may already have been fading.|goal",
      "Physician John Snow investigated a cholera outbreak in 1854 and is now credited with having demonstrated how the disease was spread in cities.|unsup",
      "The correct choice summarizes the investigative steps in order.")
    S(6, ["Monarch butterflies that live in eastern North America migrate to central Mexico each fall.", "The trip can be as long as 3,000 miles.", "Monarchs that migrate south live for several months.", "Most monarchs born in spring and summer live only two to six weeks.", "The butterflies that fly north the following spring are the grandchildren or great-grandchildren of those that flew south."],
      "The student wants to explain why monarch migration is unusual among insects.",
      "A round trip of thousands of miles takes several generations, because the butterflies that return north in spring are the descendants of those that flew south.",
      "Monarchs that migrate south in the fall live for several months, but most monarchs born in spring and summer live only two to six weeks.|goal",
      "Each fall, monarch butterflies from eastern North America travel as far as 3,000 miles to spend the winter in central Mexico.|goal",
      "Most monarchs live only a few weeks, so the migration is a remarkable feat for insects that do not live very long.|unsup",
      "Only the correct choice states the unusual multi-generation round trip.")
    S(6, ["Gwendolyn Brooks was born in Topeka, Kansas, in 1917.", "She grew up in Chicago, which became the setting for much of her poetry.", "Her second collection, Annie Allen, was published in 1949.", "In 1950, Annie Allen won the Pulitzer Prize for Poetry.", "Brooks was the first African American to receive a Pulitzer Prize."],
      "The student wants to emphasize the historical significance of Brooks's achievement.",
      "In 1950, Gwendolyn Brooks became the first African American to win a Pulitzer Prize when her collection Annie Allen received the award for poetry.",
      "Gwendolyn Brooks, who was born in 1917 and grew up in Chicago, set much of her poetry in the city where she spent her childhood.|goal",
      "Brooks published her second collection of poems, Annie Allen, in 1949, a year before the collection won a major national prize.|goal",
      "Annie Allen, a collection by the poet Gwendolyn Brooks, won the Pulitzer Prize for Poetry in the year after its publication.|goal",
      "Only the correct choice states the historic first.")
    S(3, ["The annual science fair will be held on March 12.", "It will take place in the school gym from 4 to 7 p.m.", "Students in grades 6 through 8 may enter a project.", "Project sign-ups close on February 20.", "Families and community members are welcome to attend for free."],
      "The student wants to encourage eligible students to enter the science fair.",
      "Students in grades 6 through 8 can enter a project in the science fair on March 12, but they must sign up by February 20.",
      "The annual science fair will take place in the school gym from 4 to 7 p.m. on March 12, and families and community members are welcome.|goal",
      "Families and community members are welcome to attend the science fair for free, and project sign-ups for the event close on February 20.|goal",
      "The science fair will be held in the school gym, where students in grades 6 through 8 will present their projects to visitors.|goal",
      "The correct choice states who may enter and the sign-up deadline.")
    S(4, ["Octopuses have three hearts.", "Two hearts pump blood through the gills.", "The third heart pumps blood to the rest of the body.", "When an octopus swims, the heart that serves the body stops beating.", "For this reason, octopuses prefer crawling to swimming."],
      "The student wants to explain why octopuses tend to crawl instead of swim.",
      "Because the heart that serves an octopus's body stops beating while it swims, octopuses prefer to crawl along the sea floor.",
      "An octopus has three hearts, two of which pump blood through the gills while the third pumps blood to the rest of the animal's body.|goal",
      "When an octopus swims, the heart that sends blood to the rest of its body stops beating, which is an unusual feature of its anatomy.|goal",
      "Octopuses have unusual circulatory systems, and two of their three hearts are dedicated to moving blood through the gills of the animal.|goal",
      "The correct choice connects the heart's stopping to the preference for crawling (the tiredness inference is stated as the cause).")
    S(5, ["The Great Wall of China was built over many centuries by different dynasties.", "Its total length, counting all branches, is more than 20,000 kilometers.", "Much of the best-preserved portion was rebuilt during the Ming dynasty, which lasted from 1368 to 1644.", "The Ming builders used bricks and stone instead of the packed earth used by earlier dynasties."],
      "The student wants to emphasize both the scale and the long history of the Great Wall.",
      "Built by different dynasties over many centuries, the Great Wall stretches more than 20,000 kilometers, with its best-preserved portions dating from the Ming dynasty.",
      "The Ming dynasty, which lasted from 1368 to 1644, rebuilt much of the Great Wall using bricks and stone instead of packed earth.|goal",
      "Counting all of its branches, the Great Wall of China is more than 20,000 kilometers long, making it one of the longest structures ever built.|unsup",
      "Different dynasties built the Great Wall over many centuries, and the earliest portions were made mostly of earth packed down by hand.|unsup",
      "Only the correct choice conveys both length and long history.")
    S(6, ["A team of ecologists studied 40 lakes in Minnesota over ten years.", "They found that lakes with more shoreline development had fewer water plants.", "Water plants provide habitat for young fish.", "Lakes with fewer water plants also had fewer young fish.", "The ecologists did not test whether the development itself caused the loss of plants."],
      "The student wants to present a finding cautiously, without overstating what the study showed.",
      "In a study of 40 Minnesota lakes, those with more shoreline development had fewer water plants and fewer young fish, though the study did not test for a cause.",
      "Ecologists who studied 40 Minnesota lakes over ten years showed that shoreline development destroys the water plants that young fish need, and so it harms the fish that live there.|ovr",
      "Because water plants provide habitat for young fish, lakes with fewer plants had fewer young fish, which shows how important habitat is to the young fish in the water of lakes.|goal",
      "The ecologists studied 40 lakes in Minnesota for ten years and recorded how many water plants and young fish each of the lakes contained, as well as the shoreline.|goal",
      "The correct choice reports the association and the limitation; the first wrong choice overstates it.")
    S(4, ["Mount Pinatubo, a volcano in the Philippines, erupted in June 1991.", "The eruption sent about 20 million tons of sulfur dioxide into the stratosphere.", "The gas formed a haze of tiny droplets that reflected sunlight.", "Average global temperatures fell by about 0.5 degrees Celsius over the next year or two.", "Temperatures returned to normal as the haze gradually settled."],
      "The student wants to explain how a volcanic eruption can briefly cool the planet.",
      "Pinatubo's 1991 eruption put sulfur dioxide into the stratosphere, where it formed a haze that reflected sunlight and lowered global temperatures by about half a degree Celsius.",
      "In June 1991, Mount Pinatubo erupted in the Philippines, and the eruption sent about 20 million tons of sulfur dioxide into the stratosphere.|goal",
      "Global temperatures fell by about 0.5 degrees Celsius over the year or two after the eruption and then returned to normal as the haze settled.|goal",
      "A haze of tiny droplets formed in the stratosphere after Pinatubo erupted, and it slowly settled out over the months that followed.|goal",
      "Only the correct choice explains the mechanism from gas to haze to cooling.")
    S(5, ["The Harlem Renaissance was a flowering of African American art and writing in the 1920s.", "Langston Hughes wrote poems that used the rhythms of jazz and blues.", "Zora Neale Hurston collected folktales from Black communities in the South.", "Duke Ellington performed with his orchestra at the Cotton Club in Harlem."],
      "The student wants to give examples showing that the Harlem Renaissance included several art forms.",
      "The Harlem Renaissance spanned poetry, folklore, and music: Hughes brought jazz and blues rhythms into verse, Hurston gathered Southern folktales, and Ellington's orchestra played in Harlem.",
      "Langston Hughes was a major figure of the Harlem Renaissance, and his poems used the rhythms of jazz and blues in ways that were new to poetry.|goal",
      "During the 1920s, the Harlem Renaissance produced a flowering of African American art and writing in Harlem and in other communities.|goal",
      "Zora Neale Hurston, who collected folktales from Black communities in the South, and Duke Ellington both worked during the Harlem Renaissance.|goal",
      "The correct choice names one example from each of three art forms.")
    S(6, ["Honeybees communicate the location of food with a waggle dance.", "The angle of the dance relative to vertical shows the direction of the food relative to the sun.", "The length of the waggle run shows how far away the food is.", "Researcher Karl von Frisch decoded the dance in the 1940s.", "He shared the 1973 Nobel Prize in Physiology or Medicine for his work on animal behavior."],
      "The student wants to explain what information the waggle dance conveys, for an audience new to the topic.",
      "In the waggle dance, the angle relative to vertical signals the food's direction from the sun, and the length of the waggle run signals its distance.",
      "Karl von Frisch decoded the honeybee's waggle dance in the 1940s and later shared the 1973 Nobel Prize in Physiology or Medicine for his work on animal behavior.|goal",
      "Honeybees use a waggle dance to tell their hive mates where to find food, a form of communication that is rare in the insect world.|unsup",
      "The angle of a bee's dance, measured relative to vertical, can tell the other bees which way to fly, though it does not say how far.|rev",
      "The correct choice states both the direction and distance information the dance carries.")
    S(3, ["The Smith Park pool opens on Saturday, June 1.", "It will be open daily from 10 a.m. to 6 p.m. through Labor Day.", "Admission is $4 for adults and free for children under 5.", "Swim lessons for ages 5 to 12 begin the week of June 10.", "Registration for lessons is open online."],
      "The student wants to inform parents about swim lessons at the pool.",
      "Swim lessons for children ages 5 to 12 at the Smith Park pool begin the week of June 10, and parents can register online.",
      "The Smith Park pool opens on Saturday, June 1, and will be open daily from 10 a.m. to 6 p.m. through Labor Day.|goal",
      "Admission to the Smith Park pool costs $4 for adults, but children under 5 can swim free of charge all summer long.|goal",
      "Registration is now open online for the summer, and the pool will welcome swimmers of all ages beginning the first of June.|goal",
      "The correct choice names the lessons, the ages, the start week and registration.")
    S(5, ["Dr. Rina Patel studies how city noise affects birdsong.", "In noisy neighborhoods, male great tits sing at a higher pitch.", "Higher-pitched songs are easier to hear over low-frequency traffic noise.", "The pitch shift was found in 20 of 24 cities she studied.", "Patel suggests the birds adjust their songs so that mates can hear them."],
      "The student wants to introduce Patel's research to readers unfamiliar with it.",
      "Dr. Rina Patel studies how city noise changes birdsong and has found that male great tits in 20 of 24 cities sing at a higher pitch, which carries over traffic.",
      "Patel suggests that great tits adjust their songs in noisy places so that potential mates can hear them above the sounds of the city and the traffic on its streets.|goal",
      "In noisy neighborhoods, male great tits sing at a higher pitch, and higher-pitched songs are easier to hear over low-frequency traffic noise, the researcher found.|goal",
      "Dr. Rina Patel, a researcher who studies birds, examined 24 cities in order to learn about the effects that noise has on animals.|unsup",
      "The correct choice names the researcher, the subject, the result and the reason.")
    S(4, ["Photosynthesis takes place in the chloroplasts of plant cells.", "Chloroplasts contain chlorophyll, a pigment that absorbs light.", "Plants use the absorbed energy to convert carbon dioxide and water into glucose.", "Oxygen is released as a by-product.", "Chlorophyll reflects green light, which is why most plants look green."],
      "The student wants to describe the inputs and outputs of photosynthesis.",
      "Using light energy absorbed by chlorophyll, plants convert carbon dioxide and water into glucose and release oxygen as a by-product.",
      "Photosynthesis takes place in chloroplasts, which contain chlorophyll, the pigment that absorbs light and reflects green light.|goal",
      "Most plants look green because their chlorophyll reflects green light instead of absorbing it, as it does with other colors of light.|goal",
      "Oxygen is released by plants during photosynthesis, a process that takes place inside the chloroplasts of the cells of their leaves.|goal",
      "The correct choice states inputs (carbon dioxide, water, light) and outputs (glucose, oxygen).")
    S(6, ["Many cities use salt to melt ice on roads in winter.", "Salt lowers the freezing point of water, so ice melts at colder temperatures.", "The salt washes into streams and lakes in the spring.", "A study of 371 lakes in North America found rising chloride levels in many of them.", "High chloride levels can harm freshwater animals such as water fleas."],
      "The student wants to present a drawback of using road salt, for readers who may not be aware of it.",
      "Road salt melts ice, but it washes into lakes in spring, and the rising chloride levels in many North American lakes can harm freshwater animals.",
      "Salt is spread on the roads of many cities in the winter because it lowers the freezing point of water, so ice melts at colder temperatures than usual.|goal",
      "A study of 371 lakes in North America found that chloride levels were rising in many of them, as salt from roads washed into the water.|goal",
      "High chloride levels can harm freshwater animals such as water fleas, which are small creatures that live in lakes and ponds.|goal",
      "Only the correct choice pairs the benefit with the drawback for an unaware audience.")
    S(5, ["The Erie Canal opened in 1825.", "It connected the Hudson River in New York with Lake Erie.", "Before the canal, shipping a ton of goods from Buffalo to New York City cost about $100.", "After the canal opened, the cost fell to about $10 per ton.", "The canal helped New York City become the nation's largest port."],
      "The student wants to emphasize how much the Erie Canal reduced shipping costs.",
      "After the Erie Canal opened in 1825, the cost of shipping a ton of goods from Buffalo to New York City fell from about $100 to about $10.",
      "The Erie Canal, which opened in 1825, connected the Hudson River in New York with Lake Erie and helped New York City become the nation's largest port.|goal",
      "Before the canal opened, shipping a ton of goods from Buffalo to New York City was expensive, and it cost about $100 to do so.|goal",
      "Because the Erie Canal made shipping cheaper, goods could move between Lake Erie and the Hudson River at a much lower cost than before.|goal",
      "Only the correct choice gives both the before and after costs.")
    S(6, ["Researchers asked 200 adults to memorize a list of 30 words.", "Half of the adults rested in a quiet, dark room for ten minutes right after studying the list.", "The other half spent ten minutes on a video game.", "A week later, the adults who rested recalled about 10 percent more words.", "The authors suggest that brief rest may help the brain consolidate new memories."],
      "The student wants to state the study's design and result concisely.",
      "Adults who rested quietly for ten minutes after memorizing 30 words recalled about 10 percent more of them a week later than adults who played a video game.",
      "Researchers had 200 adults memorize a list of 30 words, and half of the adults then rested in a quiet, dark room for ten minutes, which the authors say helps memory.|goal",
      "A week after memorizing the list, the adults who had rested recalled more words, and the authors suggest that brief rest helps the brain consolidate new memories.|goal",
      "Adults who spent ten minutes on a video game after studying a list of words recalled fewer of the words a week later than the others did.|goal",
      "The correct choice combines population, design and result.")
    S(4, ["The Aral Sea, in Central Asia, was once the fourth-largest lake in the world.", "In the 1960s, the Soviet Union diverted the rivers that fed the lake to irrigate cotton fields.", "By 2007, the sea had shrunk to about 10 percent of its original size.", "The fishing industry that had employed thousands of people collapsed."],
      "The student wants to explain a cause of the Aral Sea's shrinking.",
      "The Aral Sea shrank to about 10 percent of its size after the Soviet Union diverted its rivers to irrigate cotton fields in the 1960s.",
      "Once the fourth-largest lake in the world, the Aral Sea, in Central Asia, had shrunk to about a tenth of its original size by 2007 and kept shrinking.|goal",
      "When the Aral Sea shrank, the fishing industry that had employed thousands of people in the region collapsed, leaving many without work.|goal",
      "The Soviet Union irrigated cotton fields in Central Asia in the 1960s, and the project changed the landscape of the area for decades afterward.|goal",
      "Only the correct choice links the diversion of rivers to the shrinking.")
    S(6, ["Plastic bags take hundreds of years to break down.", "In 2002, Ireland introduced a tax of 15 cents on each plastic bag at checkout.", "Within a few months, plastic bag use in the country fell by more than 90 percent.", "Other countries, including Denmark and Botswana, have also taxed plastic bags."],
      "The student wants to argue that a small fee can strongly change consumer behavior.",
      "When Ireland added a 15-cent tax to each plastic bag at checkout in 2002, bag use in the country fell by more than 90 percent within a few months.",
      "Plastic bags take hundreds of years to break down, so reducing the number of bags used in a country is one way to cut down on waste.|goal",
      "Denmark and Botswana are among the countries that have also decided to tax plastic bags, following the example set by Ireland in 2002.|goal",
      "Ireland introduced a tax on plastic bags at checkout in 2002, and the tax was set at an amount of 15 cents on each bag.|goal",
      "Only the correct choice shows a small fee producing a large drop.")
    S(3, ["The Wright brothers made the first powered airplane flights on December 17, 1903.", "They flew near Kitty Hawk, North Carolina.", "The first flight lasted 12 seconds and covered 120 feet.", "The longest flight that day lasted 59 seconds and covered 852 feet."],
      "The student wants to contrast the first and longest flights of the day.",
      "The Wright brothers' first flight on December 17, 1903, lasted 12 seconds and covered 120 feet, whereas the longest flight that day lasted 59 seconds and covered 852 feet.",
      "On December 17, 1903, the Wright brothers made the first powered airplane flights near Kitty Hawk, North Carolina, with 12 seconds in the air.|goal",
      "The Wright brothers' longest flight at Kitty Hawk lasted 59 seconds and covered 852 feet, a distance much greater than the first flight.|goal",
      "Near Kitty Hawk, North Carolina, the Wright brothers flew a powered airplane that covered 120 feet, then 852 feet on a later attempt.|goal",
      "Only the correct choice sets the first flight beside the longest flight with both figures.")
    return e.items
