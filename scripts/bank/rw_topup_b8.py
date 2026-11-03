"""Coverage top-up batch 8 (2026-11-03): the largest remaining Reading and Writing gaps.

Rhetorical synthesis (RW-EOI-02, +40), textual evidence findings (RW-IAI-02, +20) and text structure and purpose
(RW-CAS-02, +20). Invented people, places and studies throughout, so no fact can be wrong or borrowed. Mostly bands
5 to 7: synthesis goals that need two notes combined, findings that must match the mechanism in a claim, and texts
whose structure turns on a concession or a qualification. All drafts.
"""
from __future__ import annotations

from rw_build import Entries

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


def synthesis() -> list[dict]:
    e = Entries("RW-EOI-02", "RW-EOI2", 6301, start=300)

    def S(d: int, goal: str, notes: list[str], ok: str, w1: str, w2: str, w3: str, expl: str) -> None:
        stim = INTRO + "\n".join(f"- {n}" for n in notes)
        e.add(d, SYNTH.format(goal=goal), ok, [_w(w) for w in (w1, w2, w3)], expl, stimulus=stim)

    S(5, "The student wants to emphasize the difference in the two bridges' lengths.",
      ["The Harlow Bridge opened in 1931.", "It is 410 meters long.", "The Vesk Bridge opened in 1964.", "It is 1,250 meters long.",
       "Both bridges cross the Tamsin River."],
      "At 1,250 meters, the Vesk Bridge over the Tamsin River is about three times as long as the 410-meter Harlow Bridge.",
      "Both the Harlow Bridge, which opened in 1931, and the Vesk Bridge, which opened in 1964, cross the Tamsin River.|goal",
      "The Harlow Bridge opened in 1931, more than thirty years before the Vesk Bridge opened across the Tamsin River in 1964.|goal",
      "The Vesk Bridge, which is 1,250 meters long, was opened across the Tamsin River in 1964, more than three decades after the other.|goal",
      "Only the key compares the two lengths.")
    S(6, "The student wants to explain why the study's result was surprising.",
      ["Ecologist Mina Sato studied foxes in the city of Dornfield.", "Most researchers expected city foxes to eat mainly human food waste.",
       "Sato examined 600 fox droppings over two years.", "Only 12 percent of the food remains came from human waste.",
       "Most of the remains came from rats, mice and fruit."],
      "Researchers expected Dornfield's foxes to live on human food waste, but Sato found it was only 12 percent of their food.",
      "Sato examined 600 fox droppings over two years and found that most of the food remains came from rats, mice and fruit.|goal",
      "Ecologist Mina Sato studied the diet of foxes in the city of Dornfield by examining 600 of their droppings over two years.|goal",
      "Most researchers expected the foxes living in cities such as Dornfield to eat mainly human food waste, Sato noted.|goal",
      "A result is surprising only against an expectation; the key gives both the expectation and the result that contradicts it.")
    S(5, "The student wants to introduce the invention to an audience unfamiliar with it.",
      ["The Alvar pump was designed by engineer Teodor Alvar in 1978.", "It is a hand-powered water pump.",
       "It lifts water from wells up to 50 meters deep.", "It is made of parts that can be repaired with simple tools.",
       "It is used in more than thirty countries."],
      "The Alvar pump, a hand-powered water pump designed in 1978, lifts water from wells as deep as 50 meters.",
      "Teodor Alvar was an engineer who designed a pump in 1978 that is now used in more than thirty countries around the world.|goal",
      "Made of parts that can be repaired with simple tools, the Alvar pump is now used in more than thirty different countries.|goal",
      "Teodor Alvar's 1978 design is now used in more than thirty countries and is made of parts that can be repaired with simple tools.|goal",
      "An unfamiliar audience needs to know what the Alvar pump is; only the key says it is a hand-powered water pump.")
    S(6, "The student wants to present the study's method.",
      ["Psychologist Dara Quinn studied how music affects reading speed.", "She asked 120 students to read the same passage.",
       "Half read in silence, and half read while hearing piano music.", "She timed each student and tested their understanding.",
       "Students who heard music read 8 percent more slowly."],
      "Quinn timed 120 students reading one passage, half in silence and half with piano music, and tested what they understood.",
      "Psychologist Dara Quinn wanted to find out whether hearing music makes students read faster or slower than reading in silence.|goal",
      "In Quinn's study, students who read while hearing piano music read 8 percent more slowly than those who read in silence.|goal",
      "Dara Quinn, a psychologist, studied how music affects reading speed and found that music slowed students down by 8 percent.|goal",
      "A method is how the study was done: the key describes who took part, the two conditions and what was measured.")
    S(7, "The student wants to emphasize that the two species solve the same problem in different ways.",
      ["The rock gecko and the sand viper both live in the Kesh Desert.", "Both must avoid overheating at midday.",
       "The rock gecko hides in cracks in shaded cliffs.", "The sand viper buries itself in the sand, where it is cooler.",
       "The rock gecko eats insects; the sand viper eats lizards."],
      "To avoid midday heat in the Kesh Desert, the rock gecko hides in shaded cracks, while the sand viper buries itself in cooler sand.",
      "The rock gecko and the sand viper both live in the Kesh Desert, where both of them must avoid overheating in the middle of the day.|goal",
      "The rock gecko of the Kesh Desert eats insects, while the sand viper, which shares the same desert, eats lizards instead.|goal",
      "In the Kesh Desert, the sand viper avoids overheating at midday by burying itself in the sand, where it is cooler than above.|goal",
      "The key names the shared problem (midday heat) and the two different solutions; the others give only the problem, a different contrast, or one solution.")
    S(5, "The student wants to specify when and where the festival is held.",
      ["The Lantern Festival of Marrow Bay celebrates the end of the fishing season.", "It is held every year on the first Saturday of October.",
       "It takes place on the harbor wall of Marrow Bay.", "Visitors float paper lanterns on the water at dusk.", "About 5,000 people attend."],
      "Marrow Bay's Lantern Festival is held on the town's harbor wall on the first Saturday of October each year.",
      "About 5,000 people attend Marrow Bay's Lantern Festival, which celebrates the end of the town's fishing season.|goal",
      "At Marrow Bay's Lantern Festival, visitors float paper lanterns on the water at dusk to mark the end of the season.|goal",
      "The Lantern Festival of Marrow Bay is a yearly celebration that marks the end of the town's fishing season.|goal",
      "Only the key gives both the date and the place.")
    S(6, "The student wants to present the study's conclusion.",
      ["Archaeologist Pell Oduya excavated a site at Tarn Hill.", "She found bronze tools and pottery from about 1200 BCE.",
       "The pottery was made from clay found only 300 kilometers to the south.", "Oduya concluded that Tarn Hill traded with distant communities.",
       "The excavation took three summers."],
      "Oduya concluded that Tarn Hill traded with distant communities, since its pottery was made from clay found 300 kilometers south.",
      "Over three summers, archaeologist Pell Oduya excavated a site at Tarn Hill and found bronze tools and pottery from about 1200 BCE.|goal",
      "The pottery found at Tarn Hill, which dates from about 1200 BCE, was made from clay found only 300 kilometers to the south.|goal",
      "At Tarn Hill, Pell Oduya found bronze tools and pottery dating from about 1200 BCE during an excavation lasting three summers.|goal",
      "A conclusion is what the researcher decided; only the key states it.")
    S(5, "The student wants to give an example of a building that was reused for a new purpose.",
      ["Many cities have converted old industrial buildings into public spaces.", "The Calder Mill in Brayford was a textile factory until 1962.",
       "It reopened in 2005 as a public library.", "The Selby Gasworks in Norhaven was torn down in 1990.", "Its site is now a car park."],
      "In Brayford, the Calder Mill, a textile factory until 1962, reopened in 2005 as a public library.",
      "Many cities have converted old industrial buildings, such as factories and gasworks, into new kinds of public spaces.|goal",
      "The Selby Gasworks in Norhaven was torn down in 1990, and the site where it once stood is now used as a car park.|goal",
      "The Calder Mill in Brayford, like many old industrial buildings, operated as a textile factory until the year 1962.|goal",
      "The key names a specific building and its new use; the gasworks was torn down, not reused.")
    S(7, "The student wants to make a generalization about the three languages.",
      ["Velan, Osko and Tirru are spoken in neighboring river valleys.", "Velan has six words for kinds of rain.",
       "Osko has five words for kinds of rain.", "Tirru has seven words for kinds of rain.", "English has fewer such words."],
      "All three neighboring river-valley languages, Velan, Osko and Tirru, have at least five words for kinds of rain.",
      "Tirru, which is spoken in a river valley next to those where Velan and Osko are spoken, has seven words for kinds of rain.|goal",
      "Velan has six words for kinds of rain, one more than Osko has and one fewer than Tirru has.|goal",
      "English has fewer words for kinds of rain than Velan, a language spoken in a river valley, does.|goal",
      "A generalization says something true of all three; the others describe one language or compare pairs.")
    S(6, "The student wants to explain the advantage of the new material.",
      ["Engineer Ravi Kohl developed a concrete that contains crushed seashells.", "Ordinary concrete cracks when water inside it freezes.",
       "The shell fragments leave tiny air pockets in the concrete.", "The pockets give freezing water room to expand.",
       "Kohl's concrete survived 300 freeze-thaw cycles without cracking."],
      "Because its shell fragments leave air pockets that give freezing water room to expand, Kohl's concrete resists cracking.",
      "Engineer Ravi Kohl developed a new kind of concrete that contains crushed seashells instead of only sand and stone.|goal",
      "Ordinary concrete is known to crack when the water that has seeped inside it freezes and expands in cold weather.|goal",
      "Kohl's concrete, which contains crushed seashells, was tested through 300 cycles of freezing and thawing.|goal",
      "Only the key states the advantage (resists cracking) together with why.")
    S(5, "The student wants to contrast the two writers' working habits.",
      ["Novelist Ana Ferro wrote every morning from 5 a.m. to 9 a.m.", "She wrote by hand in notebooks.",
       "Novelist Joss Brand wrote only at night.", "He typed his drafts directly.", "Both writers published their first novels in 1958."],
      "Ana Ferro wrote by hand in the early morning, whereas Joss Brand typed his drafts at night.",
      "Both Ana Ferro and Joss Brand published their first novels in the same year, 1958.|goal",
      "Ana Ferro wrote every morning from 5 a.m. to 9 a.m., filling notebook after notebook by hand.|goal",
      "Joss Brand, who published his first novel in 1958, preferred to write only at night.|goal",
      "Only the key sets the two writers' habits against each other.")
    S(6, "The student wants to emphasize the scale of the migration.",
      ["Every spring, the amber wing butterfly migrates from the Coastal Plain to the Ridge Mountains.", "The trip is about 2,000 kilometers.",
       "An estimated 40 million butterflies make the journey.", "No single butterfly completes the round trip.",
       "It takes four generations to complete the cycle."],
      "Each spring, some 40 million amber wing butterflies fly about 2,000 kilometers from the Coastal Plain to the Ridge Mountains.",
      "The amber wing butterfly's migration takes four generations to complete, so no single butterfly makes the round trip.|goal",
      "Every spring, the amber wing butterfly migrates from the Coastal Plain to the Ridge Mountains, where it spends the summer.|goal",
      "No single amber wing butterfly completes the round trip between the Coastal Plain and the Ridge Mountains.|goal",
      "Scale means size: the key gives the number of butterflies and the distance.")
    S(7, "The student wants to acknowledge a limitation of the study while presenting its main finding.",
      ["Nutrition researcher Ilse Varga studied 2,000 adults in one city.", "Those who ate breakfast daily reported more energy in the afternoon.",
       "The study relied on what participants reported, not on measurements.", "Participants were not randomly assigned to eat breakfast.",
       "Varga plans a follow-up study in three cities."],
      "Adults who ate breakfast daily reported more afternoon energy, though they were not randomly assigned to eat it.",
      "Ilse Varga studied 2,000 adults in one city and plans a follow-up study of breakfast habits in three more cities.|goal",
      "Because Varga's study relied on what participants reported, she plans to take measurements in a follow-up study.|goal",
      "In Varga's study of 2,000 adults, those who ate breakfast every day said they had more energy in the afternoon.|goal",
      "The key gives the finding and qualifies it with the lack of random assignment; the last option gives only the finding.")
    S(5, "The student wants to describe the purpose of the program.",
      ["The city of Arden started the Shade Street program in 2019.", "The program plants trees along streets with little shade.",
       "Its goal is to lower summer temperatures in the city's hottest neighborhoods.", "So far, 8,000 trees have been planted.",
       "Residents can request a tree online."],
      "Arden's Shade Street program plants trees along unshaded streets to cool the city's hottest neighborhoods in summer.",
      "Since Arden started its Shade Street program in 2019, the city has planted 8,000 trees along its streets.|goal",
      "Residents of Arden can go online to request that a tree be planted on their street through the Shade Street program.|goal",
      "In 2019, the city of Arden began a program called Shade Street that plants trees on streets that have little shade.|goal",
      "A purpose is a goal; only the key says why the trees are planted.")
    S(6, "The student wants to emphasize a similarity between the two findings.",
      ["Researchers in Norland studied sleep and test scores in 400 teenagers.", "Teens who slept more than eight hours scored higher on math tests.",
       "Researchers in Sella studied sleep and sports injuries in 300 athletes.", "Athletes who slept more than eight hours had fewer injuries.",
       "The Norland study lasted one year; the Sella study lasted two."],
      "In both studies, sleeping more than eight hours was linked to a better outcome: higher test scores in Norland, fewer injuries in Sella.",
      "The Norland study of sleep and test scores lasted one year, while the Sella study of sleep and injuries lasted two years.|goal",
      "Researchers in Norland studied 400 teenagers, while researchers in Sella studied 300 athletes, so the Norland study was larger.|goal",
      "In Sella, researchers found that athletes who slept more than eight hours a night had fewer injuries than other athletes.|goal",
      "The similarity is that more than eight hours of sleep went with a better result in both studies.")
    S(5, "The student wants to introduce the painting and its painter to a new audience.",
      ["Lua Mendes was a Brazilian painter who worked in the 1920s.", "She painted scenes of street markets in bright, flat colors.",
       "Her painting The Fruit Seller (1926) shows a woman selling mangoes.", "The painting hangs in the Museu Costa in Recife.",
       "Mendes painted more than 200 works."],
      "The Fruit Seller (1926), by Brazilian painter Lua Mendes, shows a woman selling mangoes in bright, flat colors.",
      "Lua Mendes painted more than 200 works during the 1920s, and one of them now hangs in the Museu Costa in Recife.|goal",
      "The Fruit Seller, which shows a woman selling mangoes, was painted in 1926 and now hangs in a museum in Recife.|goal",
      "Like other painters of the 1920s, Lua Mendes painted scenes of street markets, often using bright, flat colors.|goal",
      "Only the key names the painting, the painter and what the painting shows.")
    S(6, "The student wants to explain how the device works.",
      ["The fog net was designed by the Lomas Water Project.", "It is a fine plastic mesh stretched between two poles.",
       "When fog passes through, water droplets stick to the mesh.", "The droplets run down into a gutter and then into a tank.",
       "One net can collect about 200 liters of water a day."],
      "Water droplets in passing fog stick to the fog net's plastic mesh and run down into a gutter that feeds a tank.",
      "One fog net, designed by the Lomas Water Project, can collect about 200 liters of water on a single day.|goal",
      "The fog net, a fine plastic mesh stretched between two poles, was designed by the Lomas Water Project.|goal",
      "The Lomas Water Project designed the fog net to collect water from fog, up to 200 liters each day.|goal",
      "How it works is the process; only the key traces the water from the fog to the tank.")
    S(7, "The student wants to present the researchers' explanation for the pattern.",
      ["Glaciologists Theo Brandt and Ivy Lund studied the Sorrel Glacier.", "The glacier's west side is melting faster than its east side.",
       "The west side is covered in dark dust blown from a nearby quarry.", "The researchers think the dark dust absorbs more sunlight.",
       "They measured melt rates for five years."],
      "Brandt and Lund think the Sorrel Glacier's west side melts faster because dark quarry dust on it absorbs more sunlight.",
      "Over five years, Brandt and Lund measured melt rates on the Sorrel Glacier and found that its west side melts faster.|goal",
      "The west side of the Sorrel Glacier, which melts faster than its east side, is covered in dust from a nearby quarry.|goal",
      "Glaciologists Theo Brandt and Ivy Lund spent five years studying how quickly the Sorrel Glacier is melting.|goal",
      "Only the key gives the researchers' explanation: the dust absorbs more sunlight.")
    S(5, "The student wants to emphasize how quickly the town grew.",
      ["Pellston was founded in 1880 as a railway stop.", "In 1885, it had 300 residents.", "By 1895, it had 12,000 residents.",
       "Most new residents worked in the town's lumber mills.", "Today, Pellston has about 9,000 residents."],
      "Pellston grew from a town of 300 residents in 1885 to one of 12,000 just ten years later.",
      "Pellston, which was founded in 1880 as a railway stop, has about 9,000 residents today.|goal",
      "Most of the people who moved to Pellston in its early years worked in the town's lumber mills.|goal",
      "By 1895, Pellston had more residents than it has today, about 12,000 compared with 9,000.|goal",
      "The key gives the two figures and the short time between them.")
    S(6, "The student wants to present the significance of the discovery.",
      ["In 2021, divers found a shipwreck off Cape Morrow.", "The ship sank in about 1650.",
       "It carried porcelain made in a style never before found outside one region.", "The find shows that this porcelain was traded far more widely than historians thought.",
       "The wreck lies 40 meters underwater."],
      "The Cape Morrow wreck shows that a regional style of porcelain was traded far more widely than historians believed.",
      "In 2021, divers found a ship that had sunk off Cape Morrow in about 1650, lying 40 meters underwater.|goal",
      "The ship found off Cape Morrow carried porcelain made in a style never before found outside one region.|goal",
      "Divers found a shipwreck off Cape Morrow in 2021, about 370 years after the ship sank in about 1650.|goal",
      "Significance is why the find matters: it changes what historians know about trade.")
    S(5, "The student wants to emphasize a difference between the two telescopes.",
      ["The Orrin Telescope has a mirror 4 meters wide.", "The Pell Telescope has a mirror 10 meters wide.",
       "Both telescopes are on Mount Sava.", "The Orrin Telescope opened in 1975.", "The Pell Telescope opened in 2009."],
      "The Pell Telescope's mirror is 10 meters wide, more than twice as wide as the Orrin Telescope's mirror.",
      "Both the Orrin Telescope and the Pell Telescope are located near each other on the slopes of Mount Sava.|goal",
      "The Orrin Telescope, which opened on Mount Sava in 1975, has a mirror that is 4 meters wide.|goal",
      "The Pell Telescope opened on Mount Sava in 2009, where it joined the Orrin Telescope.|goal",
      "The key compares the two mirrors; the others give a similarity or describe one telescope.")
    S(6, "The student wants to explain why the farmers changed their planting schedule.",
      ["Farmers in the Ollan Valley used to plant wheat in March.", "Over the past 30 years, the valley's last spring frost has moved two weeks earlier.",
       "Earlier planting gives the wheat more time to grow before summer heat.", "Most farmers now plant in late February.",
       "The valley's wheat yields have risen by 10 percent."],
      "With the last frost two weeks earlier, Ollan farmers now plant in February so wheat grows longer before the heat.",
      "Most farmers in the Ollan Valley now plant their wheat in late February instead of in March as they once did.|goal",
      "Wheat yields in the Ollan Valley have risen by 10 percent since farmers began planting their crops in late February.|goal",
      "Over the past 30 years, the last spring frost in the Ollan Valley has moved about two weeks earlier in the year.|goal",
      "Only the key gives the reason for the change, the earlier frost and the benefit of more growing time.")
    S(7, "The student wants to emphasize that the result held across different groups.",
      ["Economist Rafa Lind studied a four-day work week at 60 companies.", "The companies were in manufacturing, retail and software.",
       "Output stayed the same or rose at 52 of the companies.", "This was true in all three industries.",
       "Employees reported less stress."],
      "Under a four-day week, output held or rose at most companies in all three industries Lind studied.",
      "Lind studied a four-day work week at 60 companies in three industries: manufacturing, retail and software.|goal",
      "Under a four-day work week, employees at the companies that Rafa Lind studied reported feeling less stress.|goal",
      "Output stayed the same or rose at 52 of the 60 companies that tried a four-day work week in Lind's study.|goal",
      "The key reports the result and that it held in all three industries.")
    S(5, "The student wants to describe the setting of the novel.",
      ["Ivo Rask's novel The Salt Road was published in 1994.", "It takes place in a fishing village on a northern island.",
       "The story is set during the winter of 1911.", "The main character is a young ferry pilot.", "The novel won the Hale Prize."],
      "The Salt Road is set in a fishing village on a northern island during the winter of 1911.",
      "Ivo Rask's novel The Salt Road, which won the Hale Prize, was published in 1994.|goal",
      "The main character of Ivo Rask's prize-winning novel The Salt Road is a young ferry pilot.|goal",
      "Published in 1994, Ivo Rask's novel The Salt Road tells the story of a young ferry pilot.|goal",
      "A setting is a place and time; only the key gives both.")
    S(6, "The student wants to emphasize that the plant is unusual among its relatives.",
      ["The moon lily belongs to a family of about 300 plant species.", "Almost all species in the family bloom during the day.",
       "The moon lily blooms only at night.", "Its flowers are pollinated by moths.", "It grows in wetlands in the Tavin Basin."],
      "Unlike nearly all of its 300 or so relatives, which bloom by day, the moon lily blooms only at night.",
      "The moon lily, which grows in wetlands in the Tavin Basin, has flowers that are pollinated by moths.|goal",
      "The moon lily blooms only at night, when its flowers are pollinated by moths in the Tavin Basin.|goal",
      "The moon lily belongs to a family of about 300 plant species, most of which bloom during the day.|goal",
      "Only the key sets the moon lily against its relatives.")
    S(5, "The student wants to present the results of the survey.",
      ["The town of Grell surveyed 800 residents in 2023.", "The survey asked whether residents would use a new bike lane.",
       "62 percent said they would use it at least once a week.", "18 percent said they would never use it.", "The survey was conducted by phone."],
      "In Grell's survey, 62 percent of residents said they would use a bike lane weekly; 18 percent said never.",
      "In 2023, the town of Grell surveyed 800 of its residents by phone about a proposed bike lane.|goal",
      "Grell's survey asked 800 residents whether they would use a new bike lane if the town built one.|goal",
      "The town of Grell wanted to know whether its residents would use a new bike lane, so it ran a survey.|goal",
      "Results are what people answered; only the key reports them.")
    S(7, "The student wants to emphasize that the new method is both cheaper and faster.",
      ["Engineer Hana Brill designed a new way to test bridge cables.", "The old method costs about $40,000 per bridge.",
       "Brill's method costs about $9,000 per bridge.", "The old method takes about three weeks.", "Brill's method takes about four days."],
      "Brill's cable test costs about $9,000 and takes four days; the old one costs $40,000 and takes three weeks.",
      "Engineer Hana Brill designed a new way to test bridge cables that costs about $9,000 per bridge.|goal",
      "The old method of testing bridge cables costs about $40,000 per bridge and takes about three weeks.|goal",
      "Hana Brill's new method of testing bridge cables takes about four days, far less time than before.|goal",
      "Only the key compares both cost and time.")
    S(6, "The student wants to introduce the scientist's main contribution.",
      ["Edda Morn was a chemist who worked from 1920 to 1965.", "She discovered a way to make dyes from coal tar without toxic metals.",
       "Her method is still used by textile makers.", "She taught at Vell University for thirty years.", "She was born in a small fishing town."],
      "Chemist Edda Morn found a way to make dyes from coal tar without toxic metals, a method textile makers still use.",
      "Edda Morn, who was born in a small fishing town, worked as a chemist from 1920 to 1965.|goal",
      "Edda Morn taught chemistry to students at Vell University for thirty years during her long career.|goal",
      "Textile makers still use a method that was developed by Edda Morn, a chemist who worked until 1965.|goal",
      "A contribution is what she achieved; only the key says what her method was.")
    S(5, "The student wants to compare the two cities' rainfall.",
      ["Carrow receives about 1,100 millimeters of rain a year.", "Delmont receives about 450 millimeters a year.",
       "Both cities are on the same coast.", "Carrow lies west of a mountain range; Delmont lies east of it."],
      "Carrow receives about 1,100 millimeters of rain a year, more than twice Delmont's 450 millimeters.",
      "Carrow and Delmont, two cities on the same coast, lie on opposite sides of a mountain range.|goal",
      "Delmont, a coastal city that lies east of a mountain range, receives about 450 millimeters of rain a year.|goal",
      "Both Carrow and Delmont are cities on the same coast, but Carrow lies to the west of the mountains.|goal",
      "Only the key compares the two rainfall figures.")
    S(6, "The student wants to emphasize the aim of the restoration project.",
      ["The Brask Marsh was drained for farmland in 1950.", "In 2015, a conservation group bought the land.",
       "The group wants to return the marsh to the condition it was in before 1950.", "It has blocked the old drainage ditches.",
       "Wading birds have begun to return."],
      "The group that bought Brask Marsh in 2015 aims to restore it to how it was before it was drained in 1950.",
      "After a conservation group blocked the old drainage ditches in Brask Marsh, wading birds began to return.|goal",
      "Brask Marsh, which was drained for farmland in 1950, was bought by a conservation group in 2015.|goal",
      "The conservation group that bought Brask Marsh has blocked the drainage ditches that were dug in 1950.|goal",
      "An aim is a goal; only the key states what the group wants to achieve.")
    S(7, "The student wants to show that the finding challenges an earlier belief.",
      ["Scientists long believed that the Velo crab could not survive in fresh water.", "Biologist Sun Park found Velo crabs living in a freshwater lake.",
       "The lake is 30 kilometers from the sea.", "Park counted more than 500 crabs.", "The crabs appeared healthy."],
      "Velo crabs were thought unable to live in fresh water, yet Park found over 500 healthy ones in a freshwater lake.",
      "Biologist Sun Park counted more than 500 Velo crabs in a lake that lies 30 kilometers from the sea.|goal",
      "The Velo crabs that Sun Park found in the freshwater lake appeared healthy and numbered more than 500.|goal",
      "For many years, scientists believed that the Velo crab could not survive in fresh water.|goal",
      "Only the key states the earlier belief and the finding that challenges it.")
    S(5, "The student wants to explain what a sundial measures.",
      ["A sundial is one of the oldest known instruments for telling time.", "It has a flat plate marked with hours.",
       "A raised edge, called a gnomon, casts a shadow on the plate.", "As the sun moves, the shadow points to the hour.",
       "Some sundials are thousands of years old."],
      "A sundial tells the time of day: the shadow cast by its gnomon points to the hour as the sun moves.",
      "A sundial has a flat plate that is marked with hours and a raised edge called a gnomon.|goal",
      "Some sundials, which are among the oldest known instruments for telling time, are thousands of years old.|goal",
      "The raised edge of a sundial, which casts a shadow on its plate, is known as the gnomon.|goal",
      "The key says what a sundial measures (the time of day) and how.")
    S(6, "The student wants to present an example of the pattern described in the first note.",
      ["Some animals change color with the seasons.", "The snowshoe hare is brown in summer and white in winter.",
       "The red fox keeps the same color all year.", "Color change helps animals blend in with snow or soil.", "Hares live in northern forests."],
      "The snowshoe hare changes color with the seasons, turning from summer brown to winter white.",
      "The red fox, like many other animals of northern forests, keeps the same color all year.|goal",
      "By changing color, animals that live in snowy regions can blend in with snow in winter.|goal",
      "Snowshoe hares live in northern forests, where many animals must blend in with snow or soil.|goal",
      "The key gives a specific animal that shows the seasonal color change.")
    S(7, "The student wants to emphasize that the two experiments produced opposite results.",
      ["Team A tested whether a new fertilizer increases lettuce growth.", "Team A found that lettuce grew 15 percent faster with the fertilizer.",
       "Team B ran the same test in a different greenhouse.", "Team B found that lettuce grew 5 percent slower with the fertilizer.",
       "Both teams used the same lettuce variety."],
      "Using the same fertilizer and lettuce, Team A saw 15 percent faster growth, but Team B saw 5 percent slower growth.",
      "Team A and Team B both tested the same new fertilizer on the same variety of lettuce in two greenhouses.|goal",
      "Team B tested the fertilizer in a different greenhouse and found that lettuce grew 5 percent slower.|goal",
      "Team A found that lettuce grew 15 percent faster when the new fertilizer was used in its greenhouse.|goal",
      "Only the key sets the two opposite results side by side.")
    S(6, "The student wants to describe the structure of the building to an audience unfamiliar with it.",
      ["The Kiran Tower in Solvi was completed in 2018.", "It is 120 meters tall.", "It is built mainly of wood, with a concrete core.",
       "The wood comes from forests in the region.", "It holds offices and apartments."],
      "The 120-meter Kiran Tower in Solvi is built mainly of wood around a concrete core.",
      "The Kiran Tower, completed in 2018, holds offices and apartments in the city of Solvi.|goal",
      "The wood that was used to build Solvi's Kiran Tower comes from forests in the surrounding region.|goal",
      "Completed in 2018, the Kiran Tower in Solvi rises to a height of 120 meters.|goal",
      "The structure is what the building is made of and how; only the key describes it.")
    S(5, "The student wants to identify the main subject of the book.",
      ["Mara Thell's book Long Water was published in 2020.", "It tells the history of the Vell Canal.",
       "The canal was dug between 1810 and 1825.", "Thell spent six years on research.", "The book includes 80 maps."],
      "Mara Thell's book Long Water, published in 2020, is a history of the Vell Canal.",
      "Mara Thell spent six years researching her book Long Water, which was finally published in 2020.|goal",
      "Long Water, a book by Mara Thell that was published in 2020, includes a total of 80 maps.|goal",
      "The Vell Canal, the subject of much historical research, was dug between the years 1810 and 1825.|goal",
      "Only the key names what the book is about.")
    S(6, "The student wants to explain a cause of the decline.",
      ["The number of puffins nesting on Grey Island fell by half between 2000 and 2020.", "Puffins feed their chicks small fish called sand eels.",
       "Warmer water has driven sand eels deeper, out of the puffins' reach.", "Researchers counted puffin burrows every five years.",
       "Grey Island is a protected area."],
      "Puffins on Grey Island declined as warmer water drove the sand eels they feed their chicks out of reach.",
      "Researchers who counted burrows every five years found that Grey Island's puffins fell by half from 2000 to 2020.|goal",
      "Grey Island, a protected area, is a nesting site for puffins, which feed their chicks small fish called sand eels.|goal",
      "Between 2000 and 2020, the number of puffins nesting on Grey Island fell by about half.|goal",
      "Only the key links the decline to a cause.")
    S(5, "The student wants to emphasize when the tradition began.",
      ["The town of Hollin holds a boat race every August.", "The race began in 1802.",
       "It started as a contest between two fishing families.", "Today, about 40 boats take part."],
      "Hollin's August boat race, which today is a contest of about 40 boats, began in 1802.",
      "Hollin's yearly boat race in August started as a friendly contest between two of the town's fishing families.|goal",
      "Every year in August, about 40 boats take part in the boat race held by the town of Hollin.|goal",
      "The town of Hollin holds a yearly boat race in which about 40 boats now compete.|goal",
      "Only the key gives the year the tradition began.")
    S(6, "The student wants to make a recommendation based on the findings.",
      ["A school tested two ways of teaching fractions.", "Students taught with drawings scored 20 percent higher than students taught with rules alone.",
       "The two groups had similar scores before the study.", "The study lasted one term."],
      "Since students taught fractions with drawings scored 20 percent higher, schools should consider using drawings.",
      "Students taught fractions with drawings scored 20 percent higher than those taught with rules alone.|goal",
      "A school tested two ways of teaching fractions over one term, using drawings or rules alone.|goal",
      "Before the term-long study began, students in the two fraction groups had similar test scores.|goal",
      "A recommendation says what should be done; only the key does.")
    S(7, "The student wants to present the main finding and explain why it matters.",
      ["Geologist Omar Hask dated rocks from the Teal Plateau.", "He found they are 3.1 billion years old.",
       "Earlier estimates put them at 2.4 billion years.", "If correct, the plateau is among the oldest land surfaces known.",
       "Hask used a newer dating method."],
      "Hask found the Teal Plateau's rocks to be 3.1 billion years old, placing it among the oldest land surfaces known.",
      "Earlier estimates put the rocks of the Teal Plateau at 2.4 billion years old, but Hask used a newer method.|goal",
      "Using a newer dating method than earlier researchers, geologist Omar Hask dated rocks from the Teal Plateau.|goal",
      "Omar Hask found that rocks from the Teal Plateau are 3.1 billion years old, a result he reached with a newer dating method.|goal",
      "The key gives the finding and why it matters; the last option gives the finding without its significance.")
    return e.items


def findings() -> list[dict]:
    e = Entries("RW-IAI-02", "RW-IAI2", 6303, start=300)

    def F(d: int, stim: str, who: str, what: str, ok: str, w1: str, w2: str, w3: str, expl: str, weaken: bool = False) -> None:
        stem = (WEAKEN if weaken else SUPPORT).format(who=who, what=what)
        e.add(d, stem, ok, [_w(w) for w in (w1, w2, w3)], expl, stimulus=stim)

    F(5, "Ecologist Rhea Dunn hypothesizes that the bright orange spots on the Tarlo newt warn birds that the newt is poisonous.",
      "Dunn", "hypothesis",
      "Birds that had eaten a Tarlo newt later avoided spotted clay models but attacked plain ones.",
      "Tarlo newts with larger orange spots tend to be older than newts with smaller spots.|irr",
      "Birds attacked clay models with orange spots and plain clay models at about the same rate.|opp",
      "Tarlo newts spend most of the day hidden under logs and stones.|det",
      "Birds learning to avoid the spots after a bad experience shows the spots act as a warning.")
    F(6, "Historian Juno Wade argues that the town of Ferris declined in the 1890s mainly because a new highway bypassed it.",
      "Wade", "argument",
      "Ferris's population had already fallen by a third before the highway was planned.",
      "Several shops in Ferris closed within two years after the highway opened.|opp",
      "The highway was built mainly to carry goods from mines in the hills.|irr",
      "Ferris was founded about fifty years before the highway was built.|irr",
      "A decline that began before the highway existed cannot be explained mainly by the highway.", weaken=True)
    F(6, "Psychologist Lev Arno claims that people are more likely to finish a task when they can see a progress bar.",
      "Arno", "claim",
      "Users who saw a progress bar finished an online survey 30 percent more often than users who saw no bar.",
      "In a follow-up survey, most users said they preferred blue progress bars to green ones of the same size.|irr",
      "Users who saw a progress bar rated the survey as slightly more difficult than users who did not see one.|irr",
      "Users who saw a progress bar and users who saw no bar finished the online survey at almost exactly the same rate.|opp",
      "A higher finishing rate with a visible bar supports the claim.")
    F(7, "Botanist Oriel Fenn hypothesizes that the cliff daisy grows taller on the north face of Mount Brin because the north face receives less wind, not because it receives more rain.",
      "Fenn", "hypothesis",
      "With rainfall unchanged, south-face daisies grew as tall as northern ones once windbreaks were built.",
      "Cliff daisies on the north face of Mount Brin grow, on average, about twice as tall as those on the south face.|det",
      "Weather records show that the north face of Mount Brin receives somewhat more rain each year than the south face.|unsup",
      "Cliff daisies on both faces of the mountain grew taller when they were watered more often, whatever the wind.|opp",
      "Blocking wind alone, with rain unchanged, made the plants taller, which isolates wind as the cause.")
    F(5, "Economist Tara Velde argues that the town's new farmers' market increased sales at nearby shops.",
      "Velde", "argument",
      "Sales rose 15 percent at shops within a block of the market but did not change at shops farther away.",
      "Most of the vendors who sell at the market live on farms outside the town and drive in early each morning.|irr",
      "Sales at shops near the market and at shops across town changed by about the same amount after it opened.|opp",
      "The market is open only on Saturdays, from early morning until shortly after lunchtime, in the main square.|det",
      "A rise only near the market links the increase to the market.")
    F(6, "Zoologist Kai Moro claims that the shrill calls of grey jays warn other birds of nearby hawks.",
      "Moro", "claim",
      "When recordings of the calls were played, small birds nearby stopped feeding and hid in bushes.",
      "Grey jays make their shrill calls far more often in spring, when they nest, than they do in autumn.|irr",
      "Grey jays often make the same shrill calls when there are no hawks or other predators anywhere nearby.|opp",
      "Hawks in the area hunt grey jays less often than they hunt smaller birds such as finches and sparrows.|irr",
      "Other birds reacting to the call by hiding shows it works as a warning.")
    F(7, "Linguist Mara Esk argues that children in the village of Orlo learn the local dialect mainly from older siblings rather than from parents.",
      "Esk", "argument",
      "With parents using the dialect equally, only children used fewer dialect words than children with older siblings.",
      "Parents in Orlo use the local dialect at home more often than they use it at work or in shops in town.|irr",
      "Children in Orlo who have older siblings and children with no siblings used the dialect equally often.|opp",
      "The Orlo dialect has hundreds of words for farming and weather that are not found in the national language.|irr",
      "With parents held equal, children without older siblings used less dialect, pointing to siblings as the source.")
    F(5, "Engineer Bo Lindt claims that the new paving stones reduce flooding by letting rainwater soak into the ground.",
      "Lindt", "claim",
      "After heavy rain, streets paved with the new stones had far less standing water than streets with ordinary asphalt.",
      "The new paving stones cost about a third more to buy and lay than the ordinary asphalt that most streets use.|irr",
      "The new stones come in several colors, so towns can use them to mark bike lanes and crossings on streets.|irr",
      "Streets paved with the new stones flooded as often after heavy rain as nearby streets paved with asphalt.|opp",
      "Less standing water after rain supports the flood-reduction claim.")
    F(6, "Sociologist Ivy Coll hypothesizes that residents of the city of Darn walk more when their neighborhood has more parks.",
      "Coll", "hypothesis",
      "Residents of neighborhoods where new parks opened walked about 20 minutes more per week afterward.",
      "Residents of Darn walk more in summer than in winter, whether or not they live near one of the city's parks.|irr",
      "The newest parks in Darn are larger than its older parks, and most of them include sports fields and ponds.|irr",
      "Residents walked about the same number of minutes each week whether or not a new park opened near their homes.|opp",
      "More walking after parks opened supports a link between parks and walking.")
    F(7, "Archaeologist Ren Talo claims that a stone wall at the site of Bast was built to control floods, not for defense.",
      "Talo", "claim",
      "The wall runs only along the riverbank and is lowest where the ground is highest.",
      "The wall was built from stone quarried in the hills nearby and carried to the site by river boat.|irr",
      "Dozens of arrowheads have been found lodged in the outer face of the wall, facing away from the town.|opp",
      "The wall is about 2 meters tall along most of its length, though parts of it have since collapsed.|det",
      "A wall that follows the river and is lowest on high ground fits flood control, not defense.")
    F(6, "Nutritionist Ada Vo hypothesizes that drinking water before meals leads people to eat less.",
      "Vo", "hypothesis",
      "Participants who drank water before lunch ate about 13 percent fewer calories than those who did not.",
      "When asked afterward, most participants said that they preferred cold water to water at room temperature.|irr",
      "Participants given water before lunch ate about the same number of calories as participants given none.|opp",
      "Most participants said that they usually drink a glass of water with their meals at home as well.|irr",
      "Eating less after drinking water supports the hypothesis.")
    F(7, "Ecologist Tam Rhee argues that wolves returning to Kell Valley caused willow trees there to grow back, by scaring deer away from riverbanks.",
      "Rhee", "argument",
      "Willows also grew back in a nearby valley with no wolves, after a harsh winter cut the deer population there.",
      "After the wolves returned, deer in Kell Valley spent much less of their time grazing near the riverbanks.|opp",
      "Kell Valley's willows are found mostly along its riverbanks, where the soil stays wet through the summer.|det",
      "The wolves that returned to Kell Valley mainly hunt elk and hares rather than the valley's deer.|irr",
      "Regrowth without wolves suggests that fewer deer, not fear of wolves, could explain it.", weaken=True)
    F(5, "Engineer Nia Graf claims that a white roof keeps a building cooler in summer than a dark roof does.",
      "Graf", "claim",
      "On hot days, rooms under white roofs were about 3 degrees Celsius cooler than identical rooms under dark roofs.",
      "White roofs must be cleaned more often than dark roofs, because dirt makes them less bright over time.|irr",
      "On hot days, rooms under white roofs were just as warm as identical rooms under dark roofs.|opp",
      "White roofs are much more common in towns with hot, dry summers than in towns with cool summers.|irr",
      "Cooler rooms under white roofs support the claim.")
    F(6, "Musicologist Cy Bern argues that the composer Odile Mars wrote her songs for amateur singers, not professionals.",
      "Bern", "argument",
      "Mars's songs stay within a narrow vocal range and her letters describe them being sung in village choirs.",
      "Mars's songs were printed by a small publisher that sold most of its music to schools and churches.|irr",
      "Many of Mars's songs require a vocal range so wide that only trained opera singers could perform them.|opp",
      "Mars wrote more songs than any other composer in her region during the years she was working.|irr",
      "Easy vocal ranges and village performances fit songs meant for amateurs.")
    F(7, "Climatologist Lio Pratt claims that the town of Hesk has become warmer mainly because of the paving of its center, not because of regional warming.",
      "Pratt", "claim",
      "Over the same decades, rural areas around Hesk warmed far less than the paved town center did.",
      "Most of the streets and squares in Hesk's town center were paved during the 1960s.|det",
      "Over the same decades, rural areas around Hesk warmed by as much as the paved town center did.|opp",
      "Most of Hesk's residents live and work within the town center rather than in the countryside.|irr",
      "Warming concentrated in the paved center, with little in the countryside, points to paving rather than regional change.")
    F(6, "Physiologist Ora Keen claims that her new stretching routine reduces muscle soreness after running.",
      "Keen", "claim",
      "Runners who did the routine were less sore the next day than runners who did not stretch.",
      "The routine takes about ten minutes to complete.|det",
      "Runners preferred doing the routine in the morning.|irr",
      "Runners who did the routine were just as sore the next day as those who did not.|opp",
      "Less soreness after the routine supports the claim.")
    F(5, "Biologist Dex Hale hypothesizes that the long tails of the Vira finch help females choose healthy mates.",
      "Hale", "hypothesis",
      "Females paired more often with long-tailed males, and long-tailed males carried fewer parasites.",
      "Vira finches live in dry grasslands, where they nest in low bushes and feed on grass seeds.|irr",
      "Female Vira finches paired with short-tailed and long-tailed males about equally often.|opp",
      "Male Vira finches grow their longest tails in their third year, after which the tails shorten.|det",
      "Females favoring long tails that signal health supports the hypothesis.")
    F(7, "Historian Pia Lund claims that the 1840 harvest failure, not a new tax, caused most families to leave the village of Wern.",
      "Lund", "claim",
      "Families left at the same rate from villages that paid the new tax as from neighboring villages that were exempt.",
      "The new tax was passed in 1839, a year before the harvest failed across the region.|det",
      "Records show that most of the families who left Wern moved to the nearest city to find work.|irr",
      "Families left in large numbers from villages that paid the new tax but rarely from villages that did not.|opp",
      "If leaving was the same with or without the tax, the tax does not explain it, which supports the harvest explanation.")
    F(6, "Chemist Fen Ray argues that adding a small amount of salt makes her glue set faster.",
      "Ray", "argument",
      "Under identical conditions, glue with salt set in 12 minutes and the same glue without salt in 20.",
      "Glue with salt added dries to a slightly darker color than the same glue without salt.|irr",
      "Ray's glue holds pieces of wood together more strongly than it holds pieces of metal together.|irr",
      "Glue with salt and the same glue without salt took the same number of minutes to set.|opp",
      "Faster setting with salt, all else equal, supports the argument.")
    F(5, "Geographer Ida Morr claims that the river has moved west over the past century.",
      "Morr", "claim",
      "Maps drawn in 1920 show the river about 200 meters east of where it flows today.",
      "The river floods its banks in most years in early spring, when snow melts in the hills.|irr",
      "Maps drawn in 1920 show the river flowing in almost exactly the same place as it does today.|opp",
      "The river is about 40 meters wide at the town, and about twice that at its mouth.|irr",
      "An older eastern position shows the river has moved west.")
    return e.items


def structure() -> list[dict]:
    e = Entries("RW-CAS-02", "RW-CAS2", 6305, start=320)

    def I(d: int, stim: str, stem: str, ok: str, w1: str, w2: str, w3: str, expl: str) -> None:
        e.add(d, stem, ok, [_w(w) for w in (w1, w2, w3)], expl, stimulus=stim)

    I(6, "For decades, historians assumed that the medieval town of Orran made its wealth from wool. Recent study of its tax records tells a different story: "
         "most of the town's income came from tolls on a bridge across the river. Wool, it seems, was a smaller part of Orran's economy than once thought.",
      STRUCTURE, "It gives an assumption, then evidence against it, then a revised view.",
      "It describes a town's trade, explains how it ended, and then predicts what came next.|unsup",
      "It presents an assumption, gives evidence that supports it, and then asks a new question.|rev",
      "It compares two towns, explains why one grew richer, and then describes their bridges.|unsup",
      "Assumption (wool), evidence (bridge tolls), revision (wool mattered less).")
    I(5, "The Lantern Library in the town of Ebb has no building. Instead, a van carries 3,000 books to six villages each week, and borrowers return books "
         "when the van comes back. Since the service began, the share of village children who read for pleasure has nearly doubled.",
      PURPOSE, "To describe an unusual library service and its effect on young readers.",
      "To argue that every town should replace its library building with a van.|ovr",
      "To explain how the books in the van are chosen each week.|unsup",
      "To compare the number of books in the van with those in a library building.|unsup",
      "The text explains how the van library works and reports its effect on children's reading.")
    I(7, "Many people believe that birds sing mainly to attract mates. This is true of many species. But researchers studying the river wren found that "
         "both males and females sing year-round, long after pairs have formed. The wrens' songs, the researchers argue, also help mark and defend territory.",
      FUNCTION.format(start="This is true"), "It concedes part of a common belief before the text adds to it.",
      "It gives the main finding of the study of river wrens.|det",
      "It rejects the common belief about why birds sing.|opp",
      "It explains why researchers chose to study river wrens.|unsup",
      "'This is true of many species' grants the belief, and 'But' then adds the wrens' other reason for singing.")
    I(6, "Engineers had expected the old stone bridge at Tolle to need replacing within ten years. A detailed survey, however, found its arches sound and "
         "its foundations deeper than the plans had shown. The town now plans to repair the bridge rather than replace it.",
      STRUCTURE, "It gives an expectation, a survey that contradicts it, then a decision.",
      "It describes a bridge's design, explains how it was built, and then tells when it opened.|unsup",
      "It states an expectation, reports a survey that confirms it, and then describes the new bridge.|rev",
      "It compares two bridges, explains which is older, and then describes their repairs.|unsup",
      "Expectation (replacement), survey (sound arches), decision (repair).")
    I(5, "Most bakers measure flour by the cup. Pastry chef Lise Arno weighs it instead, because a cup of flour can weigh anywhere from 120 to 150 grams "
         "depending on how tightly it is packed. Weighing, she says, makes her recipes turn out the same every time.",
      PURPOSE, "To explain why one chef weighs her flour instead of using cups.",
      "To argue that cups should no longer be sold for use in baking.|ovr",
      "To describe how flour is made and how it is packed for sale.|unsup",
      "To compare the prices of different kinds of flour.|unsup",
      "The text gives Arno's practice and her reason for it.")
    I(7, "The painter Teo Lind is best known for his crowded city scenes. Yet in the last decade of his life, he painted almost nothing but empty rooms. "
         "Critics once saw these late works as a sign of failing inspiration. More recent critics see them as his most daring experiments with light.",
      STRUCTURE, "It contrasts an artist's familiar work with his late work, then gives two views of the late work.",
      "It describes an artist's early training and then lists the cities that he painted most often.|unsup",
      "It argues that the artist's crowded city scenes are better than the paintings of his last decade.|ovr",
      "It describes the artist's late work and then explains why the artist eventually stopped painting.|unsup",
      "Known work, contrasting late work, then an older and a newer critical view.")
    I(6, "A city that adds lanes to a crowded highway often finds that traffic soon returns to its old level. Economists call this 'induced demand': "
         "when driving becomes easier, more people choose to drive. Some cities have therefore turned to buses and trains instead of wider roads.",
      FUNCTION.format(start="Economists call this"), "It names and explains the pattern described in the first sentence.",
      "It gives an example of a city that widened its highways.|unsup",
      "It argues that cities should never widen highways.|ovr",
      "It describes a solution that some cities have tried.|det",
      "The sentence gives the pattern a name and says why it happens.")
    I(5, "The town of Wyre once dumped its food waste in a landfill. In 2018, it began collecting food scraps separately and turning them into compost. "
         "The compost is now sold to local farms, and the landfill receives about a third less waste than before.",
      PURPOSE, "To describe a change in how a town handles food waste and what it achieved.",
      "To argue that every town should close its landfill and compost all of its waste.|ovr",
      "To explain how compost made from food scraps helps the crops on local farms grow.|unsup",
      "To describe the local farms that now buy the compost that the town of Wyre makes.|det",
      "The text gives the old practice, the change and its results.")
    I(7, "It is often said that the octopus is solitary. Observations at a site called Octopolis, where dozens of octopuses live close together, complicate that view. "
         "There, octopuses signal to one another by changing color and posture. The species may be more social, at least in some places, than was thought.",
      STRUCTURE, "It gives a common view, observations that complicate it, then a cautious conclusion.",
      "It states a common view, gives observations that confirm it, and then offers a firm conclusion.|rev",
      "It describes a place, explains how it got its name, and then lists the animals there.|unsup",
      "It compares two species and explains why one is more social.|unsup",
      "The conclusion is qualified ('may be', 'at least in some places').")
    I(6, "When the Aldo Dam was built, engineers expected the lake behind it to fill in about three years. It took eleven. Rainfall in the following decade "
         "was the lowest on record, and far more water evaporated from the shallow new lake than the engineers had calculated.",
      FUNCTION.format(start="It took eleven"), "It reveals that the expectation in the first sentence was wrong.",
      "It explains why the lake filled more slowly than expected.|det",
      "It gives the year in which the dam was completed.|unsup",
      "It suggests that the engineers' calculations were correct.|opp",
      "The short sentence contrasts the actual time with the expected one; the next sentence explains why.")
    I(5, "Many visitors to the coastal town of Brin come for its beaches. Fewer know about the salt marshes just north of town, where more than "
         "two hundred kinds of birds stop each year during migration. A new boardwalk now lets visitors walk into the marsh without harming it.",
      PURPOSE, "To point out a lesser-known natural feature near a town.",
      "To argue that the town's beaches have become too crowded.|unsup",
      "To list the bird species that stop in the salt marshes.|scope",
      "To explain how and when the new marsh boardwalk was built.|unsup",
      "The text moves from the well-known beaches to the lesser-known marshes and how to visit them.")
    I(7, "Early scientists classified the giant panda as a raccoon, because of its teeth and paws. Later studies of its blood proteins suggested it was a bear. "
         "Genetic studies in the 1980s settled the question: the giant panda is a bear, though one that split from other bears early.",
      STRUCTURE, "It traces how scientists' classification of an animal changed until the question was settled.",
      "It argues that early scientists were careless and hasty in the way they studied the giant panda.|ovr",
      "It describes the panda's diet and then explains why the giant panda eats so much bamboo.|unsup",
      "It compares the panda with raccoons and concludes that the two animals are closely related.|rev",
      "Raccoon, then bear by proteins, then confirmed bear by genetics.")
    I(6, "Most of the world's vanilla is grown in a few countries and is pollinated by hand, flower by flower. In 2019, researchers in Edra tested a small "
         "drone that carries pollen between vanilla flowers. In trials, the drone pollinated flowers about as well as skilled workers, though more slowly.",
      PURPOSE, "To describe a test of a new way to pollinate vanilla and its results.",
      "To argue that drones should replace all of the workers who pollinate vanilla by hand.|ovr",
      "To explain why vanilla costs so much more than most other spices that cooks buy.|unsup",
      "To describe the few countries where most of the world's vanilla is grown today.|det",
      "The text gives the usual method, the drone test and how the two compared.")
    I(7, "Critics have called the novel's ending abrupt. The final chapter is only two pages long, and several questions are never answered. "
         "But the author has said that she wanted readers to finish the book still wondering, as the characters do.",
      FUNCTION.format(start="But the author"), "It gives the author's reason for the feature that critics objected to.",
      "It agrees with the critics that the novel's ending is a flaw.|opp",
      "It describes the questions that the novel's ending leaves open.|unsup",
      "It explains why the final chapter is only two pages long.|det",
      "The sentence answers the criticism with the author's stated intent.")
    I(5, "The village of Tamm has a single school with just nine students. Rather than close it, the town council voted to keep it open "
         "and to share a science teacher with two other villages. Parents say the small school lets teachers know every child well.",
      PURPOSE, "To describe a village's choice to keep its school and why parents like it.",
      "To argue that small village schools like the one in Tamm should be closed.|opp",
      "To explain how the shared science teacher travels between the three villages.|det",
      "To compare the test scores of students at small schools and at large schools.|unsup",
      "The text reports the decision and the parents' view.")
    I(6, "Some astronomers once thought that the planet Kepler-X had a thick atmosphere. New observations show that starlight passing the planet's edge "
         "is hardly dimmed at all. The planet, it now appears, has little or no atmosphere.",
      STRUCTURE, "It presents an earlier view, describes new evidence, and then gives the revised conclusion.",
      "It presents an earlier view, describes new evidence that supports it, and then asks a question.|rev",
      "It describes a planet's orbit and then explains how it was discovered.|unsup",
      "It compares two planets and explains which has the thicker atmosphere.|unsup",
      "Earlier view, new evidence, revised conclusion.")
    I(7, "The town of Ferro banned cars from its main street in 2015. Shop owners feared they would lose customers. Their fears proved unfounded: "
         "sales rose in most shops, and the number of people walking the street doubled. A few shops that relied on drive-up customers, however, did close.",
      FUNCTION.format(start="A few shops"), "It qualifies the mostly positive result in the previous sentence.",
      "It gives the main reason that sales rose in most of the shops.|det",
      "It shows that the shop owners' fears were justified after all.|ovr",
      "It explains why the town decided to ban cars from its main street.|unsup",
      "'However' marks an exception to the overall success.")
    I(6, "Sea otters eat sea urchins, and sea urchins eat kelp. Where otters disappeared from the Ardis coast, urchins multiplied and the kelp forests shrank. "
         "When otters were reintroduced, the kelp returned within a decade.",
      PURPOSE, "To show how the presence of one animal affects a whole coastal ecosystem.",
      "To argue that sea urchins should be removed from the Ardis coast.|ovr",
      "To describe how sea otters hunt sea urchins.|unsup",
      "To explain why kelp grows quickly in cold water.|unsup",
      "Otters keep urchins down, which lets kelp grow: one animal shapes the ecosystem.")
    I(5, "The poet Rina Vale wrote her first book in her native Estonian. After moving abroad, she began writing in English. Her later books mix the two "
         "languages, sometimes within a single line.",
      STRUCTURE, "It traces how a poet's choice of language changed over her career.",
      "It explains why the poet left her native country.|unsup",
      "It argues that the poet's English books are better than her Estonian ones.|ovr",
      "It compares the poet's work with that of other writers.|unsup",
      "Estonian, then English, then a mix: a change over time.")
    I(6, "The new subway line was expected to reduce traffic downtown. One year after it opened, car trips into the center had fallen by only 2 percent. "
         "Planners note, however, that the line carries 60,000 riders a day, many of whom say they would not have made the trip at all without it.",
      FUNCTION.format(start="Planners note"), "It suggests that the line has value even though it missed its expected goal.",
      "It shows that the line succeeded in its goal of reducing traffic downtown.|opp",
      "It explains why car trips into the center fell by only 2 percent.|unsup",
      "It describes how the new subway line was planned and paid for.|unsup",
      "The riders it carries are a benefit beyond the traffic goal it missed.")
    return e.items
