"""Longer Reading and Writing items written after the competitor review: synthesis, cross-text and inference.

The audit found synthesis at 5% of R&W against about 11% officially, and cross-text and inference passages shorter than
official ones. These items use longer notes and texts, options of similar length, and invented people, places and
studies so no fact can be wrong or borrowed. All are drafts that need an independent blind solve and human review.
"""
from rw_build import Entries
from rw_pass1 import LOGIC, _split

SYNTH = "{goal} Which choice most effectively uses relevant information from the notes to accomplish this goal?"
INTRO = "While researching a topic, a student has taken the following notes:\n"
RELATION = "Which choice best describes the relationship between the two texts?"
RESPOND = "How would Text 2's author most likely react to {what}, judging from the two texts?"


def synthesis() -> list[dict]:
    e = Entries("RW-EOI-02", "RW-EOI2", 3101, start=100)

    def S(d, goal, notes, ok, w1, w2, w3, expl):
        stim = INTRO + "\n".join(f"- {n}" for n in notes)
        e.add(d, SYNTH.format(goal=goal), ok, [_split(w) for w in (w1, w2, w3)], expl, stimulus=stim)

    S(4, "The student wants to show how the poet's job shaped her poems.",
      ["Inés Calderón (1921-1994) was a Chilean poet.", "Her first collection, Salt Ledger, appeared in 1952.", "She worked for thirty years as a harbor clerk in Valparaíso.",
       "Many of her poems describe the cargo, weather and workers she saw there.", "Salt Ledger was translated into English for the first time in 2019."],
      "A harbor clerk in Valparaíso for thirty years, Inés Calderón filled her poems, including those in Salt Ledger, with the cargo, weather and workers she saw there.",
      "Inés Calderón (1921-1994) was a Chilean poet whose first collection, Salt Ledger, appeared in 1952 and was translated into English in 2019.|goal",
      "For thirty years Inés Calderón worked as a harbor clerk in Valparaíso, and in 2019 her first collection, Salt Ledger, was translated into English.|goal",
      "Many of Inés Calderón's poems describe cargo, weather and workers, and Salt Ledger, her first collection, appeared in Chile in 1952.|goal",
      "Only the key links her thirty years as a harbor clerk to the subjects of her poems.")
    S(4, "The student wants to contrast how the two bridges hold up their decks.",
      ["The Harlan Bridge (1931) is a suspension bridge with a main span of 520 meters.", "The Orrin Bridge (1968) is a cable-stayed bridge with a main span of 410 meters.",
       "A suspension bridge hangs its deck from two large cables anchored at each end.", "A cable-stayed bridge connects its deck directly to towers with many short cables.",
       "The Orrin Bridge took three years to build, and the Harlan Bridge took six."],
      "The Harlan Bridge hangs its deck from two large cables anchored at each end, while the Orrin Bridge ties its deck to towers with many short cables.",
      "The Harlan Bridge (1931) has a main span of 520 meters, while the Orrin Bridge (1968) has a main span of 410 meters, so the Harlan Bridge spans the greater distance.|goal",
      "The Orrin Bridge took three years to build, which is half as long as the six years that the Harlan Bridge took, so it was finished in much less time.|goal",
      "Both the Harlan Bridge and the Orrin Bridge rely on cables to support their decks, though the Harlan Bridge is the older and longer of the two.|goal",
      "Only the key contrasts the two ways of supporting the deck.")
    S(5, "The student wants to present the study's finding cautiously, without overstating it.",
      ["Researchers followed 1,200 adults in a coastal town for five years.", "Adults who walked at least 30 minutes a day reported fewer sleepless nights.",
       "Participants chose their own activity levels.", "The study did not compare walkers with a group told not to walk.", "Sleep was measured with a weekly self-report survey."],
      "In a five-year study of 1,200 adults, those who walked 30 minutes a day reported fewer sleepless nights, though the study cannot show that walking was the reason.",
      "A five-year study of 1,200 adults showed that walking at least 30 minutes a day reduces the number of sleepless nights that adults have.|ovr",
      "Researchers followed 1,200 adults in a coastal town for five years and measured their sleep with a weekly self-report survey of sleepless nights.|goal",
      "Participants in the five-year study chose their own activity levels, and no one in the study was told to avoid walking altogether.|goal",
      "Only the key reports the association and its limit.")
    S(3, "The student wants to explain the term \"keystone species\" to readers who have not heard it.",
      ["A keystone species is one whose effect on its ecosystem is much larger than its numbers suggest.", "Sea stars on the Pacific coast eat mussels.",
       "When researchers removed sea stars from a rocky shore, mussels spread and crowded out other species.", "Within a few years, the number of species on that shore dropped from 15 to 8."],
      "A keystone species, like the sea star that keeps mussels from crowding out other species, affects its ecosystem far more than its numbers suggest.",
      "When researchers removed sea stars from a rocky shore, the number of species on that shore dropped from 15 to 8 within a few years.|goal",
      "Sea stars on the Pacific coast eat mussels, which spread across rocky shores and crowd out other species once the sea stars are gone.|goal",
      "Ecologists use the term \"keystone species\" for animals such as the sea star, which eats mussels along the rocky Pacific coast.|goal",
      "Only the key defines the term and illustrates it.")
    S(4, "The student wants to emphasize that a village's decline has begun to reverse.",
      ["In 1990, the village of Ostra had 640 residents.", "By 2020, it had 215 residents.", "Most of those who left were under 30.",
       "A fiber-optic line reached Ostra in 2021.", "Since 2021, 40 remote workers have moved to the village."],
      "Ostra's population fell from 640 in 1990 to 215 in 2020, but since a fiber-optic line arrived in 2021, 40 remote workers have moved in.",
      "A fiber-optic line reached the village of Ostra in 2021, and since then 40 remote workers have moved there.|goal",
      "Most of the people who left Ostra between 1990 and 2020 were under 30, when the village shrank from 640 residents to 215.|goal",
      "Ostra, which had 640 residents in 1990, got a fiber-optic line in 2021 and now has 40 remote workers who moved there.|goal",
      "Only the key sets the long decline against the recent arrivals.")
    S(6, "The student wants to recommend Material B for a project in which strength matters most.",
      ["Material A is a concrete mix made with fly ash; Material B is a concrete mix made with slag.", "Both mixes take 28 days to cure.",
       "In testing, Material A withstood 41 megapascals and Material B withstood 47 megapascals.", "Material A costs $98 per cubic meter, and Material B costs $112.",
       "Both mixes reduce the amount of cement needed."],
      "Because strength matters most, Material B is the better choice: it withstood 47 megapascals, compared with 41 for Material A, though it costs more per cubic meter.",
      "Material A costs $98 per cubic meter and Material B costs $112, and both mixes need 28 days to cure before they can be used.|goal",
      "Both Material A, which is made with fly ash, and Material B, which is made with slag, reduce the amount of cement that a project needs.|goal",
      "Material A withstood 41 megapascals in testing, and it costs less per cubic meter than Material B does, at $98 compared with $112.|goal",
      "Only the key uses the strength results to support Material B.")
    S(3, "The student wants to tell visitors what they can see and do at the exhibit.",
      ["The exhibit Light Before Electricity opens March 4 at the Dunmore Museum.", "It displays more than 90 lamps made between 1600 and 1880.",
       "Visitors can try lighting a replica oil lamp.", "The exhibit runs through September 30.", "Admission is free for visitors under 18."],
      "In Light Before Electricity, opening March 4 at the Dunmore Museum, visitors can see more than 90 lamps from 1600 to 1880 and try lighting a replica oil lamp.",
      "Light Before Electricity runs through September 30 at the Dunmore Museum, and admission is free for visitors under 18.|goal",
      "The Dunmore Museum's exhibit includes a replica oil lamp that visitors can try lighting, and admission is free for visitors under 18.|goal",
      "More than 90 lamps made between 1600 and 1880 are on display in an exhibit that opens March 4 and runs through September 30.|goal",
      "Only the key names both what visitors will see and what they can do.")
    S(5, "The student wants to explain why the research team did not simply count the bats.",
      ["A research team studied bats in a forest preserve.", "Bats are active at night and roost in places that are hard to reach.",
       "The team placed microphones that record the ultrasonic calls bats make.", "Each bat species makes a distinct pattern of calls.",
       "Over 60 nights, the microphones recorded calls from 9 species."],
      "Because bats are active at night and roost in hard-to-reach places, the team recorded their ultrasonic calls, which differ by species, and identified 9 species.",
      "Over 60 nights in a forest preserve, microphones placed by a research team recorded the calls of 9 different species of bats.|goal",
      "Each bat species makes a distinct pattern of calls, so a team studying a forest preserve used microphones to tell the species apart.|goal",
      "The microphones that the research team used record ultrasonic calls, which bats make in patterns that differ from one species to the next.|goal",
      "Only the key gives the reason the team did not count the bats directly.")
    return e.items


def cross_text() -> list[dict]:
    e = Entries("RW-CAS-03", "RW-CAS3", 3203, start=100)

    def X(d, t1, t2, stem, ok, w1, w2, w3, expl):
        e.add(d, stem, ok, [_split(w) for w in (w1, w2, w3)], expl, stimulus=f"Text 1\n{t1}\n\nText 2\n{t2}")

    X(4, "Cities that add protected bike lanes often see cycling rise sharply, and planners treat the rise as proof that the lanes work. But a rise in cycling is only part of the picture. Our survey of three cities found that most new riders were people who had previously walked or taken the bus, not people who had driven. If the goal is fewer cars on the road, protected lanes may deliver less than their supporters claim.",
      "Skeptics point out that many new cyclists once walked or took transit, and the finding is real. Yet it overlooks a slower effect. In the cities we followed, the share of residents who owned a car fell steadily over a decade after protected lanes opened, as cycling became a routine part of daily life. Lanes may not pull drivers out of cars overnight, but they appear to change what people buy and plan for.",
      RESPOND.format(what="the claim in the last sentence of Text 1"),
      "By granting the survey result but arguing that lanes change behavior gradually in ways it missed.",
      "By arguing that the survey in Text 1 covered too few cities and riders to be trusted.|unsup", "By agreeing that protected lanes deliver less than their supporters claim and should be reconsidered.|rev", "By insisting that most of the new riders in the surveyed cities had previously driven cars.|rev",
      "Text 2 accepts the survey result but points to a slower effect on car ownership.")
    X(5, "The Aldrich Chronicle, long treated as an eyewitness account of the siege, may be a later fabrication. Its author describes the siege engines in terms of a design that, as far as surviving records show, did not exist until forty years after the events. A genuine eyewitness would hardly have described a machine he had never seen.",
      "The mismatch of designs is suspicious, but it is not decisive. Our analysis of the chronicle's ink found a recipe in use during the decade of the siege and not afterward. A later forger would have had to reproduce the ink along with the handwriting, a far harder task than simply getting a detail wrong. The more likely explanation is that the records of the machine's design are incomplete.",
      RELATION,
      "Text 2 grants the evidence in Text 1 but offers evidence pointing to a different conclusion.",
      "Text 2 provides further evidence that supports the conclusion that Text 1 draws about the chronicle.|rev", "Text 2 rejects the design evidence in Text 1 as irrelevant to whether the chronicle is genuine.|ovr", "Text 2 repeats the argument of Text 1 using a different kind of evidence about the chronicle.|rev",
      "Text 2 calls the design mismatch suspicious but offers ink evidence that favors authenticity.")
    X(3, "In a pilot program, 24 companies shortened the work week to four days without cutting pay. After six months, most reported that output held steady and that employees took fewer sick days. These results suggest that a shorter week can be adopted widely without harming business.",
      "The pilot results are encouraging, but they come from firms that chose to take part. Companies that volunteer for such a program tend to be confident in their management and flexible in their operations. Whether a firm with rigid schedules or thin margins would see the same outcome is a question the pilot cannot answer.",
      RESPOND.format(what="the conclusion drawn in Text 1"),
      "By cautioning that the pilot companies may not be representative of other companies.",
      "By arguing that no company, whatever its size or schedule, could adopt a shorter work week.|ovr", "By noting that the companies in the pilot did not cut their employees' pay for the shorter week.|det", "By disputing that employees in the pilot took fewer sick days than they had before.|unsup",
      "Text 2 questions whether volunteers resemble companies in general.")
    X(4, "Restoring a wetland takes patience. Within two years of reflooding a former farm field, the site we studied had a thick growth of reeds and a dozen bird species. But the plants that most improve water quality, those that absorb nitrogen from runoff, took nearly a decade to become established.",
      "A restored wetland is often judged by the birds it attracts, since birds are easy to count. Yet a site that teems with birds may still be doing little to clean the water that passes through it. Measuring the nitrogen leaving the wetland, as our team did each season for eight years, shows whether the restoration is doing its most important work.",
      "Based on the texts, which choice describes a view that both authors would most likely share?",
      "The success of a restored wetland cannot be judged from its bird life alone.",
      "Restored wetlands improve water quality within two years.|rev", "Reflooded farm fields attract more birds than natural wetlands do.|unsup", "Counting birds is the most reliable way to measure a restoration.|rev",
      "Both texts separate quick bird recovery from the slower work of cleaning water.")
    X(5, "Some educators insist that students be corrected whenever they use a regional dialect in class, on the grounds that standard English is the language of opportunity. But correction without explanation teaches students that their home speech is wrong, and many respond by speaking less.",
      "The linguist's concern is fair, and nothing in a teacher's duty requires shaming a child. Still, students will meet employers and examiners who judge them by their command of standard English. Teaching that command openly, as a second register to be added to the home dialect, serves students better than leaving them to find out the hard way.",
      RESPOND.format(what="the concern about correction raised in Text 1"),
      "By agreeing that correction should not shame students but insisting that standard English be taught.",
      "By arguing that regional dialects should be kept out of classroom discussion altogether.|ovr", "By claiming that students who speak less in class tend to learn standard English faster.|unsup", "By denying that employers and examiners judge students by their command of standard English.|rev",
      "Text 2 concedes the point about shame but keeps the case for teaching standard English.")
    X(5, "Every spring, the fishing villages along the northern coast report that cod appear in shallow bays two weeks earlier than they did a generation ago. Older residents link the shift to warmer water, and ocean records back them up: the bays now warm past the temperature cod prefer in early April rather than in late April.",
      "Warmer water cannot be the whole story. A study of tagged cod suggests that the fish follow the herring they feed on, and herring respond not to temperature but to the spring growth of tiny algae, which depends on sunlight and wind as much as heat. Temperature may be a marker of the change rather than its cause.",
      RELATION,
      "Text 2 questions the explanation of the shift in Text 1 and proposes a different one.",
      "Text 2 offers new data that confirm the explanation for the shift given in Text 1.|rev", "Text 2 denies that the timing of the cod's arrival in the bays has changed.|rev", "Text 2 summarizes the findings of Text 1 in more detail without questioning them.|part",
      "Text 2 treats warming as a marker and proposes the herring's food supply as the cause.")
    return e.items


def inference() -> list[dict]:
    e = Entries("RW-IAI-04", "RW-IAI4", 3307, start=100)

    def I(d, text, ok, w1, w2, w3, expl, stem=LOGIC):
        e.add(d, stem, ok, [_split(w) for w in (w1, w2, w3)], expl, stimulus=text)

    I(4, "Botanist Ines Marlow noted that in her greenhouse, tomato plants grown under blue-tinted panels grew taller but produced fewer fruits than plants grown under clear panels. She measured the leaves and found that the blue-grown plants had thinner, larger leaves, a form associated with plants reaching for light in shade. Marlow concluded that the blue panels may have signaled to the plants that they were shaded, prompting them to invest energy in height rather than in fruit. If Marlow's conclusion is correct, then tomato plants grown under panels that let in more light of every color should _______",
      "grow shorter and produce more fruit than the plants grown under blue panels.",
      "grow taller and produce fewer fruits than the plants grown under blue panels.|rev", "produce the same number of fruits as the plants grown under blue panels.|unsup", "develop thinner, larger leaves than the plants grown under blue panels.|rev",
      "Less shade signaling means less height and more fruit.")
    I(5, "Excavators at the Terrel site found clay storage jars, each stamped with a seal bearing one of six symbols. In the earliest layer, jars with all six symbols were found in every room of the settlement's main building. In the later layers, each room held jars bearing only one symbol, and no symbol appeared in more than one room. The excavators think the seals identified the households that contributed grain to a shared store. If that reading is right, the change between the layers suggests that _______",
      "households that once pooled their grain in a common store began keeping it separately.",
      "the settlement was abandoned shortly after the earliest layer was built.|unsup", "the six symbols stopped being used on storage jars.|rev", "every household began contributing grain to every room in the building.|rev",
      "Mixed symbols in every room point to pooling; one symbol per room points to separate stores.")
    I(6, "A study of 200 bakeries found that those using a new scheduling software had, on average, 9 percent less unsold bread at the end of each day. The software predicts demand from past sales and the weather. However, the bakeries that adopted the software were also larger and more recently renovated, on average, than those that did not. A critic argues that the reduction in waste may owe more to the bakeries' size and equipment than to the software.",
      "Among bakeries of similar size and equipment, software users still had less unsold bread.",
      "The software predicts demand using past sales and the weather forecast for each day.|det", "Larger bakeries throw away more bread in total than smaller bakeries do each day.|scope", "Some bakeries that adopted the software stopped using it before the study ended.|unsup",
      "Only a comparison that holds size and equipment fixed weakens the critic's explanation.",
      stem="If it were found to be true, which finding would do most to weaken the critic's argument?")
    I(3, "Nadia placed the unopened letter on the windowsill and went to water the ferns. When she returned an hour later, she moved it to the table, and after dinner she moved it again, to the drawer beneath the stove where the matches were kept. Each time, she studied the handwriting on the envelope as if it were an animal that might bite. The text most strongly suggests that Nadia _______",
      "is anxious about the letter and unsure what to do with it.",
      "has already read the letter and wishes to forget it.|rev", "is angry at the sender and plans to burn the letter.|ovr", "is indifferent to the letter and treats it as clutter.|rev",
      "Moving the unopened letter around while studying the handwriting shows anxious indecision.")
    I(4, "Engineers testing a new road surface embedded with small sensors found that the sensors in the left lane failed three times as often as those in the right lane. The left lane carries the heaviest trucks. The engineers wondered whether the failures were caused by the weight of the vehicles or by a manufacturing flaw in the sensors placed in the left lane. They swapped sensors between the two lanes and monitored them for a year. If the weight of the vehicles is the cause, the sensors moved to the right lane should now _______",
      "fail less often than they did in the left lane.",
      "fail three times as often as the other sensors in the right lane.|rev", "fail more often than they did in the left lane.|rev", "stop sending any signals at all.|unsup",
      "A weight effect would follow the lane, not the sensor.")
    I(5, "Linguist Tomas Weir recorded how often speakers in two towns used each of two words for a couch. Speakers over 60 in both towns mostly used the older word. Speakers under 30 in the larger town mostly used a newer word that had spread on a regional television station, while speakers under 30 in the smaller town, which the station's signal barely reaches, mostly used the older word. These data best support the idea that _______",
      "exposure to television contributed to the spread of the newer word among younger speakers.",
      "younger speakers in small towns are less likely than older speakers to adopt new words.|ovr", "older speakers in both towns invented the older word.|unsup", "television caused the older word to disappear from the larger town.|ovr",
      "The newer word spread only where the station reaches.")
    return e.items
