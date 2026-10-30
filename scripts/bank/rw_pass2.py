"""Cross-text (CAS-03), rhetorical synthesis (EOI-02), quantitative evidence (IAI-03), textual evidence (IAI-02)."""
from rw_build import Entries
from rw_pass1 import _split


def build_cas3() -> list[dict]:
    e = Entries("RW-CAS-03", "RW-CAS3", 808)
    Q = "Based on the texts, how would the author of Text 2 most likely respond to the claim made by the author of Text 1?"

    def X(d, t1, t2, ok, w1, w2, w3, expl, stem=Q):
        e.add(d, stem, ok, [_split(w) for w in (w1, w2, w3)], expl, stimulus=f"Text 1\n{t1}\n\nText 2\n{t2}")

    X(5, "Urban beekeeping is a clear win for the environment. Bees kept on rooftops pollinate city gardens and parks, and the hives require little space or care.",
      "Rooftop hives have a hidden cost. Honeybees compete with wild native bees for the limited flowers available in a city, and in some neighborhoods the native bees are losing out.",
      "By pointing out that rooftop hives can harm native bees, which complicates the view that urban beekeeping is simply beneficial.", "By agreeing that urban beekeeping benefits city gardens and requires little care.|rev", "By arguing that city gardens do not need pollinators.|unsup", "By proposing that wild native bees be moved onto rooftops.|unsup",
      "Text 2 introduces a drawback that qualifies Text 1's unqualified endorsement.")
    X(5, "Some critics claim that e-books will soon replace printed books entirely, citing the convenience of carrying thousands of titles on a single device.",
      "Sales figures show that printed books have remained popular for years even as e-books became widely available, and many readers say they prefer the feel of paper.",
      "It would offer sales data and reader preferences as reasons to doubt that printed books will disappear.", "It would agree that e-books are more convenient than printed books and will replace them.|rev", "It would argue that e-books have never been popular.|ovr", "It would claim that readers dislike carrying devices.|unsup",
      "Text 2 provides evidence that undercuts the prediction in Text 1.")
    X(6, "Historians have often credited the inventor with single-handedly creating the telegraph. Contemporary letters, however, show that he drew heavily on the work of earlier researchers.",
      "Though it is true that the inventor built on earlier work, that is how most inventions arise. His particular contribution was to combine existing ideas into a practical, working system.",
      "It would concede Text 1's point about earlier work but argue that the inventor's contribution was still significant.", "It would deny that the inventor used any earlier research.|rev", "It would argue that the inventor deserves no credit.|ovr", "It would claim that earlier researchers are well known to historians.|unsup",
      "Text 2 accepts the facts of Text 1 but reframes their significance.")
    X(6, "Many ecologists argue that reintroducing wolves to Yellowstone restored balance to the ecosystem by reducing the elk population, which allowed willows along streams to regrow.",
      "The recovery of Yellowstone's willows is more complicated than often described. Changes in rainfall and stream flow in the same period may have contributed as much as wolves did.",
      "It would suggest that factors other than wolves may explain part of the willows' recovery.", "It would argue that wolves had no effect on the elk.|ovr", "It would agree that wolves alone caused the recovery.|rev", "It would claim that willows are unimportant to the ecosystem.|unsup",
      "Text 2 questions the sole-cause attribution in Text 1.")
    X(5, "The author of a recent biography argues that the painter's late work, with its loose brushwork, reflects declining eyesight.",
      "Letters the painter wrote in her seventies describe deliberately seeking a looser style, which she admired in younger artists.",
      "The letters suggest that the painter's style may have been a choice rather than a result of poor vision.", "The letters confirm that the painter's eyesight was failing.|rev", "The letters prove that the biography contains factual errors throughout.|ovr", "The letters show that the painter disliked younger artists.|rev",
      "Text 2 offers evidence of intent, which challenges Text 1's explanation.", stem="Based on the texts, which choice best describes how the information in Text 2 relates to the claim in Text 1?")
    X(4, "Commuters who work from home save hours each week that would have been spent traveling, and many report higher satisfaction as a result.",
      "Working from home saves commuting time, but employees often report that the boundary between work and personal life blurs, leading to longer workdays.",
      "Text 2 acknowledges the time savings that Text 1 describes but adds a drawback.", "Text 2 disputes that commuters save any time.|rev", "Text 2 describes the benefits of commuting.|rev", "Text 2 reports the same benefits as Text 1 and nothing more.|part",
      "Text 2 grants the benefit and then complicates it.", stem="Based on the texts, which choice best describes the relationship between Text 1 and Text 2?")
    X(6, "The author argues that students retain more from reading on paper than on screens, because paper offers physical cues, such as a page's position in a book, that aid memory.",
      "Studies that find a paper advantage often compare students who are unfamiliar with reading on screens. Among students who regularly read digitally, the difference appears to shrink or disappear.",
      "Familiarity with screen reading may account for much of the paper advantage reported in Text 1.", "Physical cues are the only factor that matters for memory.|ovr", "Students who read digitally retain more than students who read on paper.|ovr", "Screens offer physical cues similar to those of paper.|unsup",
      "Text 2 proposes a confounding factor for the paper advantage.", stem="Which choice best describes how Text 2 relates to Text 1?")
    X(5, "Some argue that cities should ban cars from downtown streets to cut pollution and make neighborhoods safer for pedestrians.",
      "Banning cars downtown may reduce pollution there, but shops depend on drivers who arrive from outside the city, and a ban risks driving them away unless affordable transit is provided.",
      "It would support the goal of a ban but caution that its costs must be addressed.", "It would reject any effort to reduce downtown pollution.|rev", "It would insist that pedestrians do not need safer streets.|unsup", "It would argue that shops do not depend on customers.|rev",
      "Text 2 accepts the benefit but raises a cost that must be addressed.", stem="Based on the texts, how would the author of Text 2 most likely view the proposal in Text 1?")
    return e.items


def build_eoi2() -> list[dict]:
    e = Entries("RW-EOI-02", "RW-EOI2", 909)

    def S(d, notes, goal, ok, w1, w2, w3, expl):
        stim = "While researching a topic, a student has taken the following notes:\n" + "\n".join(f"- {n}" for n in notes)
        stem = f"The student wants {goal} Which choice most effectively uses relevant information from the notes to accomplish this goal?"
        e.add(d, stem, ok, [_split(w) for w in (w1, w2, w3)], expl, stimulus=stim)

    S(3, ["The Bay Bridge opened in 1936.", "It connects San Francisco and Oakland.", "It is about 4.5 miles long.", "It carries more than 100,000 vehicles per day."],
      "to emphasize the bridge's size and usage.",
      "Opened in 1936, the Bay Bridge stretches about 4.5 miles between San Francisco and Oakland and carries more than 100,000 vehicles daily.", "The Bay Bridge, which opened in 1936, connects two cities.|goal", "The Bay Bridge is in California and is a large bridge.|goal", "San Francisco and Oakland are connected by a bridge that opened in 1936.|goal",
      "Only the correct choice combines the length and traffic figures that show size and usage.")
    S(3, ["Researcher Ana Lim studied sleep in teenagers.", "She found teens who slept 8 or more hours had higher test scores.", "The study included 400 students.", "She published it in 2022."],
      "to present the study's main finding.",
      "Ana Lim's 2022 study of 400 students found that teens who slept eight or more hours scored higher on tests.", "Ana Lim published a study in 2022 about teenagers.|goal", "Lim studied sleep in teenagers and included 400 students.|goal", "In 2022, a study was published by a researcher.|goal",
      "Only the correct choice states the finding.")
    S(4, ["The Great Lakes hold about 20 percent of the world's surface fresh water.", "Lake Superior is the largest of the five.", "Lake Erie is the shallowest."],
      "to contrast two of the lakes.",
      "Lake Superior is the largest of the five Great Lakes, whereas Lake Erie is the shallowest.", "The Great Lakes hold about 20 percent of the world's surface fresh water.|goal", "Lake Superior and Lake Erie are among the five Great Lakes.|goal", "Lake Erie is the shallowest of the Great Lakes, which are large.|goal",
      "'Whereas' contrasts the largest with the shallowest.")
    S(4, ["Mathematician Emmy Noether was born in Germany in 1882.", "She proved a theorem linking symmetry and conservation laws in physics.", "Albert Einstein praised her work.", "She was barred from formal professorship because she was a woman."],
      "to introduce Noether to an audience unfamiliar with her.",
      "Born in Germany in 1882, mathematician Emmy Noether proved a theorem linking symmetry to conservation laws in physics.", "Emmy Noether was praised by Albert Einstein for her work.|goal", "Because she was a woman, Noether was barred from a formal professorship.|goal", "Noether proved a theorem that is important in physics.|goal",
      "The correct choice identifies who she was, when and where, and her key achievement, which suits an unfamiliar audience.")
    S(5, ["Monarch butterflies migrate up to 3,000 miles each fall.", "They overwinter in central Mexico.", "No single butterfly makes the whole round trip.", "Multiple generations are needed to complete the cycle."],
      "to explain why the migration is unusual.",
      "Although monarch butterflies migrate up to 3,000 miles each fall to central Mexico, no single butterfly makes the whole round trip; it takes several generations.", "Monarch butterflies overwinter in central Mexico each fall.|goal", "Monarch butterflies migrate up to 3,000 miles each fall.|goal", "Multiple generations are needed for monarchs to complete the cycle.|goal",
      "Only the correct choice combines the distance with the multi-generation detail that makes it unusual.")
    S(5, ["The 2018 survey of 1,200 adults asked about reading habits.", "62 percent said they read at least one book in the past year.", "Among adults under 30, the figure was 78 percent.", "Among adults over 60, it was 51 percent."],
      "to highlight a difference between age groups.",
      "In the 2018 survey, 78 percent of adults under 30 had read a book in the past year, compared with 51 percent of those over 60.", "In the 2018 survey, 62 percent of adults said they read at least one book in the past year.|goal", "The 2018 survey of 1,200 adults asked about their reading habits.|goal", "Most adults surveyed in 2018 had read at least one book.|goal",
      "Only the correct choice sets the two age-group figures side by side.")
    S(4, ["Kente is a handwoven cloth from Ghana.", "It is made of narrow strips sewn together.", "Different patterns carry different meanings.", "It was once reserved for royalty."],
      "to explain what makes kente culturally significant.",
      "Kente, a handwoven cloth from Ghana made of narrow strips sewn together, features patterns that carry different meanings and was once reserved for royalty.", "Kente is a handwoven cloth made of narrow strips sewn together.|goal", "Kente is from Ghana, where it is woven by hand.|goal", "Narrow strips are sewn together to make kente.|goal",
      "Only the correct choice includes the meanings and royal associations, which show cultural significance.")
    S(3, ["The new library opens on Monday.", "It has a children's room, a computer lab, and a quiet study floor.", "Opening-day events begin at 10 a.m.", "Free library cards will be given to all attendees."],
      "to announce the opening and encourage families to attend.",
      "The new library opens Monday at 10 a.m. with events for the community, and free library cards will be given to everyone who attends.", "The new library has a children's room, a computer lab, and a quiet study floor.|goal", "A library is opening on Monday.|goal", "The library's computer lab will be open.|goal",
      "Only the correct choice gives the opening time and an incentive for attendees.")
    S(6, ["A 2019 study tracked 800 bird species in North America.", "Over fifty years, total bird abundance declined by about 3 billion birds.", "Grassland birds declined the most, by more than 50 percent.", "The study used radar and long-term survey data."],
      "to present the study's key result to a general audience.",
      "A 2019 study of North American birds found a loss of about 3 billion birds over fifty years, with grassland species declining by more than half.", "A 2019 study used radar and long-term survey data to track 800 bird species.|goal", "Grassland birds declined more than any other group of birds.|goal", "Researchers tracked bird populations in North America for fifty years.|goal",
      "Only the correct choice presents the key quantitative result and its most striking detail.")
    S(6, ["Researchers tested a new battery design.", "The design replaces liquid electrolyte with a solid one.", "In tests, the cell retained 90 percent of its capacity after 1,000 charge cycles.", "Conventional cells in the same test retained 70 percent."],
      "to emphasize the advantage of the new design.",
      "Replacing the liquid electrolyte with a solid one let the new cell keep 90 percent of its capacity after 1,000 charge cycles, compared with 70 percent for conventional cells.", "The new battery design replaces a liquid electrolyte with a solid one.|goal", "Researchers tested the battery design, and conventional cells retained 70 percent of capacity.|goal", "The new cell was tested for 1,000 charge cycles.|goal",
      "The correct choice states the design change and compares the retained capacity with that of conventional cells.")
    S(5, ["Poet Gwendolyn Brooks was born in 1917.", "She won the Pulitzer Prize for Poetry in 1950.", "She was the first African American to win the prize.", "Her collection was titled Annie Allen."],
      "to emphasize the significance of Brooks's achievement.",
      "In 1950, Gwendolyn Brooks became the first African American to win the Pulitzer Prize for Poetry, for her collection Annie Allen.", "Gwendolyn Brooks was born in 1917 and later became a poet.|goal", "Brooks's collection Annie Allen was published and later won an award.|goal", "A Pulitzer Prize for Poetry was awarded in 1950.|goal",
      "Only the correct choice conveys the historic first.")
    S(4, ["A fossil of a new dinosaur species was found in Argentina.", "It was named Aeolosaurus minor.", "It measured about 6 meters in length.", "Most related species measured over 12 meters."],
      "to emphasize how small the new species was.",
      "At about 6 meters long, the newly found Argentine dinosaur Aeolosaurus minor was half the size of most related species, which exceeded 12 meters.", "A fossil of a new dinosaur species, named Aeolosaurus minor, was found in Argentina.|goal", "The new species measured about 6 meters long.|goal", "Most related species measured over 12 meters in length.|goal",
      "Only the correct choice sets the size beside the related species to stress smallness.")
    return e.items


def build_iai3() -> list[dict]:
    e = Entries("RW-IAI-03", "RW-IAI3", 1010)
    Q = "Which choice most effectively uses data from the table to complete the statement?"

    def D(d, intro, table, ok, w1, w2, w3, expl, stem=Q):
        rows = ["| " + " | ".join(r) + " |" for r in table]
        stim = intro + "\n\n" + "\n".join(rows)
        e.add(d, stem, ok, [_split(w) for w in (w1, w2, w3)], expl, stimulus=stim)

    D(2, "A student recorded the number of books checked out from the school library, by grade.",
      [["Grade", "Books checked out"], ["6th", "120"], ["7th", "95"], ["8th", "140"]],
      "Eighth graders checked out the most books, with 140.", "Seventh graders checked out the most books, with 95.|data", "Sixth graders checked out fewer books than seventh graders.|data", "Eighth graders checked out 40 fewer books than sixth graders.|data",
      "The table shows 140 for 8th grade, the highest figure.")
    D(3, "A researcher measured the average height of a plant after four weeks under three kinds of light.",
      [["Light type", "Average height (cm)"], ["Red", "18"], ["Blue", "12"], ["White", "15"]],
      "Plants grown under red light were taller, on average, than those under blue or white light.", "Plants grown under blue light were taller than those under white light.|data", "Plants grown under white light averaged the most growth, at 15 cm.|data", "Plants under red and blue light grew to the same height.|data",
      "Red light has the highest average, 18 cm.")
    D(4, "A city tracked the percentage of residents who commute by bike, by year.",
      [["Year", "Bike commuters (%)"], ["2018", "4"], ["2020", "6"], ["2022", "9"]],
      "The percentage of residents who commute by bike rose each time it was measured, from 4 percent in 2018 to 9 percent in 2022.", "The percentage of residents who commute by bike fell from 2018 to 2022.|rev", "The percentage of bike commuters doubled between 2020 and 2022.|data", "In 2020, the percentage of bike commuters was 9 percent.|data",
      "The figures increase from 4 to 6 to 9. Doubling from 6 would be 12, so that option is wrong.")
    D(4, "A study compared the number of daily steps taken by participants who used a walking app and those who did not.",
      [["Group", "Average daily steps"], ["App users", "8,400"], ["Non-users", "6,100"]],
      "On average, participants who used the app took about 2,300 more steps per day than those who did not.", "On average, participants who did not use the app took more steps than app users.|rev", "On average, app users took about 14,500 steps a day.|data", "App users and non-users averaged nearly the same number of steps.|data",
      "8,400 minus 6,100 equals 2,300.")
    D(5, "A student claims that coffee shops in her town are more likely to close in their first year than restaurants. She collected data on 100 businesses of each type.",
      [["Business type", "Closed within first year", "Still open after first year"], ["Coffee shop", "22", "78"], ["Restaurant", "30", "70"]],
      "Fewer coffee shops than restaurants closed within the first year, which does not support her claim.", "More coffee shops than restaurants closed within the first year, which supports her claim.|rev", "The same number of coffee shops and restaurants closed within the first year.|data", "Most coffee shops and restaurants closed within the first year, which supports her claim.|data",
      "22 of 100 coffee shops versus 30 of 100 restaurants closed, which contradicts the claim.",
      stem="Which choice most effectively uses data from the table to evaluate the student's claim?")
    D(5, "A hospital recorded recovery times, in days, for patients given two treatments.",
      [["Treatment", "Patients", "Average recovery (days)"], ["A", "40", "9"], ["B", "40", "12"]],
      "With equal numbers of patients in each group, treatment A led to an average recovery three days faster than treatment B.", "Treatment B led to faster recovery because more days were spent in the hospital.|rev", "Treatment A included more patients than treatment B.|data", "Treatment A and treatment B produced identical recovery times.|data",
      "12 minus 9 equals 3 and both groups have 40 patients.")
    D(6, "An ecologist counted nesting pairs of three bird species at a wetland before and after restoring the habitat.",
      [["Species", "Before restoration", "After restoration"], ["Heron", "14", "31"], ["Egret", "22", "25"], ["Ibis", "9", "8"]],
      "The restoration appears to have benefited herons far more than egrets, and ibises did not increase at all.", "The restoration benefited all three species by roughly equal amounts.|data", "The restoration benefited ibises more than the other two species.|rev", "Egret pairs more than doubled after restoration.|data",
      "Herons rose by 17, egrets by 3, ibises fell by 1.")
    D(6, "Researchers measured average daily water use in households before and after an awareness campaign, by household size.",
      [["Household size", "Before (gallons)", "After (gallons)"], ["1 person", "70", "62"], ["2 people", "130", "104"], ["4 people", "240", "216"]],
      "The two-person households reduced their water use by the greatest percentage, from 130 to 104 gallons, a 20 percent drop.", "The four-person households reduced their water use by the greatest percentage.|data", "The one-person households reduced their water use by the greatest amount in gallons.|data", "All three household sizes reduced their water use by exactly 10 percent.|data",
      "1-person: 8/70 (about 11 percent). 2-person: 26/130 = 20 percent. 4-person: 24/240 = 10 percent.")
    return e.items


def build_iai2() -> list[dict]:
    e = Entries("RW-IAI-02", "RW-IAI2", 1111)
    Q = "Which finding, if true, would most directly support Amir's hypothesis?"

    def V(d, stim, ok, w1, w2, w3, expl, stem=Q):
        e.add(d, stem, ok, [_split(w) for w in (w1, w2, w3)], expl, stimulus=stim)

    V(4, "Amir, a biologist, hypothesizes that a certain songbird sings at higher pitch in noisy cities so that its song can be heard over traffic.",
      "Birds of the species living in cities sing at higher pitch than birds of the same species living in quiet forests.", "Birds of the species living in forests sing more often than birds in cities.|det", "City birds of the species have shorter lifespans than forest birds.|irr", "Birds of the species sing at the same pitch in cities and in forests.|rev",
      "Higher pitch in noisy places matches the hypothesis.")
    V(5, "Dr. Park proposes that people recall a story better when it is presented in a vivid, sequential narrative than when it is presented as a list of facts.",
      "Participants who heard the information as a narrative recalled more details a week later than those who heard it as a list.", "Participants who read the list recalled more details than those who heard the narrative.|rev", "Participants enjoyed the narrative more than the list.|det", "Participants recalled the same number of details in both conditions.|rev",
      "Greater recall of the narrative directly supports the hypothesis.", stem="Which finding, if true, would most directly support Dr. Park's proposal?")
    V(6, "Economist Lena Torres argues that a city's public bike-share program reduces car trips mainly for short distances, not long ones.",
      "Surveys show that most bike-share riders replaced car trips of under two miles but not trips over five miles.", "Surveys show that bike-share riders also ride the bus more often than non-riders.|det", "Surveys show that most bike-share trips are taken for exercise.|irr", "Surveys show that riders replaced car trips of all lengths equally.|rev",
      "Replacing short trips but not long ones is exactly the claim.", stem="Which finding, if true, would most directly support Torres's argument?")
    V(4, "In a literary essay, a critic claims that the novel's narrator grows more trusting of others over the course of the story.",
      "Early in the novel, the narrator keeps her door locked and refuses help; by the end, she invites her neighbors to dinner.", "The narrator spends most of the novel alone in her apartment.|det", "The narrator describes her neighbors in the novel's first chapter.|det", "By the end of the novel, the narrator moves to another city.|irr",
      "The change from refusing help to inviting neighbors shows growing trust.", stem="Which quotation or detail from the novel would best support the critic's claim?")
    V(5, "A historian argues that the town's growth in the 1880s was driven mainly by the arrival of the railroad rather than by the discovery of coal.",
      "Census records show that the population doubled in the two years after the railroad opened but grew only slowly in the years after coal was first mined.", "Coal mining employed more residents in 1890 than farming did.|det", "The railroad was built with funds from distant investors.|irr", "The population doubled in the year coal was discovered.|rev",
      "Growth that followed the railroad, not the coal, supports the historian's claim.", stem="Which finding, if true, would most directly support the historian's argument?")
    V(6, "A psychologist hypothesizes that background music reduces accuracy on tasks that require reading but not on tasks that require only pattern matching.",
      "Participants made more errors on a reading task while music played, but their errors on a pattern-matching task were unchanged.", "Participants made fewer errors on the reading task while music played.|rev", "Participants reported preferring tasks with music to tasks without it.|det", "Participants made more errors on both tasks while music played.|rev",
      "The result contrasts reading and pattern matching exactly as hypothesized.", stem="Which finding, if true, would most directly support the psychologist's hypothesis?")
    return e.items
