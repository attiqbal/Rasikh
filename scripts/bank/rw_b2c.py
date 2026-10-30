"""Batch 2 evidence, data, cross-text and synthesis items. IDs continue after batch 1."""
from rw_build import Entries
from rw_pass1 import _split


def iai2() -> list[dict]:
    e = Entries("RW-IAI-02", "RW-IAI2", 1212, start=6)

    def V(d, stim, stem, ok, w1, w2, w3, expl):
        e.add(d, stem, ok, [_split(w) for w in (w1, w2, w3)], expl, stimulus=stim)

    CL = "Which quotation from the story most effectively illustrates the claim?"
    V(2, "In Marta Silva's short story, a boy named Teo is afraid of the dark basement in his grandmother's house. A student claims that Teo's fear is overcome by his love for his grandmother.",
      CL, "Hearing her call for help from the cellar, Teo took a breath and went down the stairs two at a time.", "Teo had never liked the smell of the cellar, which was damp and sour.|det", "His grandmother kept preserves on shelves along the far wall.|irr", "Teo told his sister that he would never go downstairs again.|opp",
      "Running down despite fear shows love overcoming fear.")
    V(3, "In Hyun-woo Lee's novel, the narrator, a retired sailor, resists leaving the coastal town where he has lived all his life. A critic claims the narrator's attachment to the town is more than habit.",
      CL, "'I could sell the house and be rich,' he said, 'but who would I be without the harbor to watch each morning?'", "The house had stood on the hill since before his father was born.|det", "He ate breakfast at the same hour every day, as he had for decades.|det", "Rain fell on the harbor for most of that October.|irr",
      "The question about identity shows emotional attachment beyond routine.")
    V(4, "In a lecture, a historian claims that the invention of the printing press did not immediately lower the price of books but instead first increased the variety of titles available.",
      "Which finding, if true, would most directly support the historian's claim?", "Records show that in the first decades after the press arrived, book prices stayed roughly the same while the number of different titles published rose sharply.", "Records show that book prices fell by half within ten years of the press's arrival.|rev", "Records show that most printed books in the first decades were copies of a few popular texts.|rev", "Records show that printers were often paid in goods rather than in coins.|irr",
      "Stable prices and rising titles match the historian's claim.")
    V(5, "A marine biologist claims that a particular species of reef fish changes the color of its markings to signal aggression only when other fish of its species are nearby.",
      "Which finding, if true, would most directly support the biologist's claim?", "In tank trials, the fish's markings darkened when other members of its species were present but stayed unchanged when it was alone or with other species.", "In tank trials, the fish's markings darkened in the presence of any other fish.|rev", "In tank trials, the fish's markings darkened when it was alone.|opp", "In tank trials, the fish's markings did not darken regardless of what was present.|opp",
      "Only a response to its own species supports the claim.")
    V(5, "Researcher Priya Nair suggests that students who explain what they have learned to a classmate remember it better than students who reread their notes.",
      "Which finding, if true, would most directly support Nair's suggestion?", "On a test given one week later, students who had explained the material to a classmate scored higher than students who had reread their notes.", "On a test given one week later, students who had reread their notes scored higher.|rev", "Students who explained the material reported enjoying class more.|det", "Students who reread their notes spent more total time studying.|irr",
      "Higher delayed scores for explainers support the suggestion.")
    V(6, "A critic argues that the poet's use of enjambment, running a sentence across line breaks, is meant to mimic the restless motion of the sea described in the poem.",
      "Which quotation from the poem most effectively illustrates the critic's claim?", "'The tide goes out and out, then / turns, as if undecided, / and spills back across the sand'", "'The sea is vast and gray and cold.'|det", "'Gulls wheel over the empty harbor.'|det", "'I counted the boats at noon.'|irr",
      "Sentences spilling across line breaks echo the tide's motion.")
    return e.items


def iai3() -> list[dict]:
    e = Entries("RW-IAI-03", "RW-IAI3", 1313, start=8)
    Q = "Which choice most effectively uses data from the table to complete the statement?"

    def D(d, intro, table, ok, w1, w2, w3, expl, stem=Q):
        rows = ["| " + " | ".join(r) + " |" for r in table]
        e.add(d, stem, ok, [_split(w) for w in (w1, w2, w3)], expl, stimulus=intro + "\n\n" + "\n".join(rows))

    D(2, "A class recorded the number of birds seen at a feeder on three days.",
      [["Day", "Birds seen"], ["Monday", "12"], ["Wednesday", "20"], ["Friday", "16"]],
      "The most birds were seen on Wednesday, when students counted 20.", "The most birds were seen on Monday, when students counted 12.|data", "Fewer birds were seen on Wednesday than on Friday.|data", "The same number of birds was seen on Monday and Friday.|data",
      "Wednesday's 20 is the highest value.")
    D(3, "A bakery tracked how many loaves of each type it sold on a Saturday.",
      [["Loaf", "Sold"], ["Sourdough", "45"], ["Rye", "18"], ["Whole wheat", "27"]],
      "Sourdough was the best seller, with 45 loaves sold, while rye sold the fewest, at 18.", "Rye was the best seller, with 18 loaves sold.|data", "Whole wheat sold the fewest loaves, at 27.|data", "Sourdough and whole wheat sold the same number of loaves.|data",
      "Sourdough 45 is the highest and rye 18 the lowest.")
    D(4, "A scientist measured the amount of dissolved oxygen in a stream at three distances downstream from a factory outflow.",
      [["Distance from outflow (km)", "Dissolved oxygen (mg/L)"], ["1", "3.1"], ["5", "5.8"], ["10", "7.4"]],
      "Dissolved oxygen increased with distance from the outflow, from 3.1 mg/L at 1 km to 7.4 mg/L at 10 km.", "Dissolved oxygen decreased with distance from the outflow.|rev", "Dissolved oxygen was highest at 1 km.|data", "Dissolved oxygen was the same at 5 km and 10 km.|data",
      "The values rise as distance increases.")
    D(4, "A survey asked 200 students at each of two schools whether they preferred taking tests on paper or on a computer.",
      [["School", "Prefer paper", "Prefer computer"], ["Hillcrest", "128", "72"], ["Lakeview", "84", "116"]],
      "A majority of Hillcrest students preferred paper, whereas a majority of Lakeview students preferred computers.", "A majority of students at both schools preferred paper.|data", "A majority of students at both schools preferred computers.|data", "Fewer Hillcrest students than Lakeview students preferred paper.|rev",
      "Hillcrest: 128 of 200 prefer paper; Lakeview: 116 of 200 prefer computers.")
    D(5, "A coach claims that her team's players improved their sprint times after a new training program. She recorded the average time, in seconds, for the 100-meter sprint across three months.",
      [["Month", "Average time (s)"], ["January", "13.2"], ["February", "12.9"], ["March", "12.4"]],
      "The players' average time fell each month, from 13.2 seconds in January to 12.4 seconds in March, which is consistent with the claim.", "The players' average time rose each month, which supports the claim.|rev", "The players' average time was lowest in January.|data", "The players' average time stayed the same from February to March.|data",
      "A lower sprint time means improvement; the times drop each month.",
      stem="Which choice most effectively uses data from the table to support the coach's claim?")
    D(6, "A study compared the 5-year survival rate of patients at two clinics, adjusting for age group.",
      [["Age group", "Clinic X", "Clinic Y"], ["Under 40", "92%", "90%"], ["40 to 64", "81%", "84%"], ["65 and over", "60%", "66%"]],
      "Clinic Y had the higher survival rate in two of the three age groups, including the oldest group, but Clinic X did better among patients under 40.", "Clinic X had the higher survival rate in every age group.|data", "Clinic Y had the higher survival rate in every age group.|data", "Both clinics had identical survival rates among patients 65 and over.|data",
      "Clinic Y is higher for 40 to 64 and 65 and over; Clinic X is higher for under 40.")
    D(6, "A town measured the share of its energy from renewable sources and the share of households using them for heat.",
      [["Year", "Renewable share of energy", "Households using renewables for heat"], ["2015", "12%", "5%"], ["2020", "24%", "9%"], ["2025", "41%", "22%"]],
      "Between 2015 and 2025, the renewable share of the town's energy more than tripled, while the share of households using renewables for heat more than quadrupled.", "The renewable share of the town's energy quadrupled, while the share of households using renewables for heat doubled.|data", "Between 2015 and 2025, both shares less than doubled.|data", "The share of households using renewables for heat grew faster than the share of energy from renewables between 2015 and 2020 only.|data",
      "41/12 is about 3.4, and 22/5 is 4.4. The first option misstates both ratios.")
    return e.items


def cas3() -> list[dict]:
    e = Entries("RW-CAS-03", "RW-CAS3", 818, start=8)
    Q = "Based on the texts, how would the author of Text 2 most likely respond to the claim made by the author of Text 1?"

    def X(d, t1, t2, ok, w1, w2, w3, expl, stem=Q):
        e.add(d, stem, ok, [_split(w) for w in (w1, w2, w3)], expl, stimulus=f"Text 1\n{t1}\n\nText 2\n{t2}")

    X(5, "A recent essay argues that the rise of video games is harming young people's reading, since time spent on games takes time away from books.",
      "Surveys suggest that young people who play games also read as often as those who do not. In some cases, game-related books and wikis draw players into reading.",
      "By citing evidence that gaming and reading are not necessarily in competition.", "By agreeing that games take time away from books.|rev", "By arguing that young people should stop reading.|unsup", "By proposing that games be banned in schools.|unsup",
      "Text 2 provides evidence that undercuts the supposed trade-off.")
    X(5, "Some argue that the moon landings were inspired mainly by Cold War rivalry rather than by a desire for scientific discovery.",
      "Rivalry did drive the timing and funding of the landings, but scientists played a central role in planning the missions and in analyzing the rock samples that came back.",
      "It would grant that rivalry mattered but insist that science was also central.", "It would deny that rivalry played any part.|ovr", "It would claim that the landings had no scientific results.|rev", "It would argue that the landings were funded entirely by private donors.|unsup",
      "Text 2 accepts part of Text 1 and adds a competing factor.")
    X(6, "The author contends that the novel's ending is deliberately ambiguous, leaving readers to decide whether the protagonist escapes.",
      "The final chapter drops several clues, including a train ticket and a letter dated after the supposed escape, that point to only one reading. The ending is more resolved than critics admit.",
      "By arguing that the novel's final chapter contains clues that make the ending less ambiguous than Text 1 claims.", "By agreeing that the ending leaves the protagonist's fate open.|rev", "By claiming that the novel has no final chapter.|unsup", "By suggesting that the protagonist is not a major character.|unsup",
      "Text 2 asserts that clues resolve the ambiguity.")
    X(4, "The author argues that city parks improve residents' mental health because contact with nature lowers stress.",
      "A study of ten neighborhoods found that residents near parks reported lower stress, but also found that residents of parkside neighborhoods tended to have higher incomes, which may itself reduce stress.",
      "It would suggest that income may account for part of the link Text 1 attributes to parks.", "It would deny that parks exist in most neighborhoods.|unsup", "It would claim that stress cannot be measured.|unsup", "It would argue that parks increase stress.|opp",
      "Text 2 raises a confounding factor.")
    X(5, "In Text 1, a critic maintains that the composer's late quartets are difficult because they deliberately defy listeners' expectations.",
      "In Text 2, a performer observes that the late quartets reward repeated listening: passages that first seem abrupt come to feel inevitable once the listener learns the larger pattern.",
      "Text 2 suggests that the difficulty Text 1 describes may ease with familiarity.", "Text 2 agrees that the quartets cannot be understood.|rev", "Text 2 claims that the quartets are easy to follow at first hearing.|opp", "Text 2 argues that the composer wrote the quartets quickly.|unsup",
      "Text 2 points to repeated listening as the way the pieces make sense.", stem="Which choice best describes the relationship between the two texts?")
    return e.items


def eoi2() -> list[dict]:
    e = Entries("RW-EOI-02", "RW-EOI2", 919, start=12)

    def S(d, notes, goal, ok, w1, w2, w3, expl):
        stim = "While researching a topic, a student has taken the following notes:\n" + "\n".join(f"- {n}" for n in notes)
        stem = f"The student wants {goal} Which choice most effectively uses relevant information from the notes to accomplish this goal?"
        e.add(d, stem, ok, [(w[: w.rfind("|")], w[w.rfind("|") + 1 :]) for w in (w1, w2, w3)], expl, stimulus=stim)

    S(3, ["The Nile is about 6,650 kilometers long.", "It flows north through Egypt to the Mediterranean.", "Ancient Egyptians used its annual floods to grow crops."],
      "to explain why the Nile was important to ancient Egypt.",
      "Ancient Egyptians relied on the annual floods of the Nile, which flows north to the Mediterranean, to grow their crops.", "The Nile is about 6,650 kilometers long and flows north.|goal", "The Nile flows north through Egypt to the Mediterranean.|goal", "The Nile is a long river in Africa.|goal",
      "Only the correct choice ties the river to ancient farming.")
    S(4, ["Sea otters have the densest fur of any animal.", "They have up to one million hairs per square inch.", "They have little body fat, so fur keeps them warm."],
      "to explain how sea otters stay warm.",
      "Because sea otters have little body fat, they stay warm with the densest fur of any animal, up to one million hairs per square inch.", "Sea otters have up to one million hairs per square inch.|goal", "Sea otters have the densest fur of any animal and little body fat.|goal", "Many animals have fur to keep them warm.|goal",
      "The correct choice links the fur to the lack of fat and warmth.")
    S(4, ["The city built a new light-rail line in 2015.", "Ridership reached 40,000 per weekday by 2020.", "Before the line opened, the city's bus system averaged 25,000 weekday riders."],
      "to emphasize the growth in transit use.",
      "After the city built a light-rail line in 2015, weekday ridership reached 40,000 by 2020, up from 25,000 on the former bus system.", "The city built a light-rail line in 2015.|goal", "By 2020, the light-rail line carried 40,000 riders per weekday.|goal", "The city's former bus system averaged 25,000 riders per weekday.|goal",
      "Only the correct choice compares before and after.")
    S(5, ["Octavia Butler was an American science fiction writer.", "She won both the Hugo and Nebula awards.", "In 1995, she became the first science fiction writer to receive a MacArthur Fellowship."],
      "to highlight a distinction in Butler's career.",
      "In 1995, Octavia Butler became the first science fiction writer to receive a MacArthur Fellowship.", "Octavia Butler, an American science fiction writer, won the Hugo and Nebula awards.|goal", "Octavia Butler was an American writer who received awards.|goal", "Octavia Butler wrote science fiction and won two awards.|goal",
      "The correct choice states the first-of-its-kind distinction.")
    S(5, ["Researchers studied a coral reef off Belize.", "They counted fish species before and after a fishing ban.", "Before the ban, they counted 31 species.", "Two years after the ban, they counted 47 species."],
      "to present the study's result to an audience unfamiliar with it.",
      "Researchers counting fish at a reef off Belize found 47 species two years after a fishing ban, compared with 31 before it.", "Researchers studied a coral reef off Belize.|goal", "Researchers counted 31 species before the fishing ban.|goal", "Fish species were counted at a reef by researchers.|goal",
      "Only the correct choice states the setting, the intervention and the result.")
    S(6, ["Researchers tested whether reading aloud helps vocabulary growth.", "They compared 50 children read to daily with 50 children not read to.", "After a year, the first group learned 30 percent more new words.", "The study did not control for family income."],
      "to state the study's finding while noting a limitation.",
      "After a year, children read to daily had learned 30 percent more new words than those not read to, although the study did not control for family income.", "After a year, children read to daily had learned 30 percent more new words.|goal", "The study did not control for family income, and it compared 100 children.|goal", "Researchers tested whether reading aloud helps vocabulary growth.|goal",
      "Only the correct choice gives the finding and the limitation.")
    S(3, ["The community garden opens on April 1.", "Plots are available for $20 per season.", "Sign-ups close on March 15."],
      "to encourage readers to act soon.",
      "Plots in the community garden, which opens April 1, cost just $20 per season, but sign-ups close March 15.", "The community garden opens on April 1.|goal", "Plots are available for $20 per season.|goal", "A community garden exists.|goal",
      "The correct choice includes the deadline and the low cost.")
    S(5, ["The Great Wall of China was built over many centuries.", "Its total length is more than 20,000 kilometers.", "Much of it was rebuilt in the Ming dynasty."],
      "to emphasize the wall's scale and long history.",
      "Built over many centuries and largely rebuilt in the Ming dynasty, the Great Wall of China stretches more than 20,000 kilometers.", "The Great Wall of China is more than 20,000 kilometers long.|goal", "Much of the Great Wall was rebuilt during the Ming dynasty.|goal", "The Great Wall is in China.|goal",
      "Only the correct choice combines time and length.")
    return e.items
