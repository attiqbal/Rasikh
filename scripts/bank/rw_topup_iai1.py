"""Top-up batch 3 for Central ideas and details (RW-IAI-01), written 2026-11-03 after the bank coverage audit.

13 literary items on word-for-word public-domain excerpts (see rw_pd.py; none reuse a passage from
rw-open-public-domain.json) and 27 informational items about invented people, places and studies.
About a third ask for a detail ("According to the text") rather than the main idea. All are drafts that need an
independent blind solve and human review.
"""
from rw_build import Entries
from rw_pd import WORKS, mark_public_domain

MAIN = "Which choice best states the main idea of the text?"


def _w(s: str) -> tuple[str, str]:
    text, code = s.rsplit("|", 1)
    return text, code


def _intro(work_key: str, kind: str, context: str) -> str:
    author, title, year, _ = WORKS[work_key]
    return f"The following text is from {author}'s {year} {kind} {title}. {context}\n\n"


def literary() -> list[dict]:
    e = Entries("RW-IAI-01", "RW-IAI1", 5601, start=200)

    def L(d, work_key, kind, context, excerpt, stem, ok, w1, w2, w3, expl):
        e.add(d, stem, ok, [_w(w) for w in (w1, w2, w3)], expl, stimulus=_intro(work_key, kind, context) + excerpt)
        mark_public_domain(e.items[-1], work_key)

    L(5, "moby", "novel", "The narrator is about to sort whales into groups.",
      "Now the various species of whales need some sort of popular comprehensive classification, if only an easy outline one for the present, "
      "hereafter to be filled in all its departments by subsequent laborers. As no better man advances to take this matter in hand, I hereupon offer my own poor endeavors. "
      "I promise nothing complete; because any human thing supposed to be complete, must for that very reason infallibly be faulty. "
      "I shall not pretend to a minute anatomical description of the various species, or--in this place at least--to much of any description. "
      "My object here is simply to project the draught of a systematization of cetology. I am the architect, not the builder.",
      MAIN,
      "The narrator offers a rough outline for classifying whales and leaves the details for others to complete.",
      "The narrator argues that whales cannot be classified at all, since every attempt at completeness is faulty.|ovr",
      "The narrator gives a detailed description of each species of whale based on careful study of its anatomy.|opp",
      "The narrator complains that other scholars have refused to help him with his classification of the whales.|unsup",
      "He offers 'an easy outline' and calls himself 'the architect, not the builder', leaving the filling-in to 'subsequent laborers'.")
    L(6, "moby", "novel", "The narrator has been describing the forehead of a sperm whale.",
      "Champollion deciphered the wrinkled granite hieroglyphics. But there is no Champollion to decipher the Egypt of every man's and every being's face. "
      "Physiognomy, like every other human science, is but a passing fable. If then, Sir William Jones, who read in thirty languages, could not read the simplest peasant's face "
      "in its profounder and more subtle meanings, how may unlettered Ishmael hope to read the awful Chaldee of the Sperm Whale's brow? I but put that brow before you. Read it if you can.",
      MAIN,
      "If even learned people cannot fully read a human face, the narrator cannot hope to interpret the whale's brow.",
      "With enough study of ancient languages, a careful observer could learn to read the meaning of the whale's brow.|opp",
      "Champollion's success with hieroglyphics shows that every kind of face can eventually be deciphered by experts.|rev",
      "Sir William Jones was the most skilled reader of faces among the scholars of his time, having read thirty languages.|det",
      "The text builds from scholars who could not read faces to the narrator's admission that he cannot read the whale's brow.")
    L(5, "moby", "novel", "The narrator describes calm days at sea in a small whaling boat.",
      "These are the times, when in his whale-boat the rover softly feels a certain filial, confident, land-like feeling towards the sea; that he regards it as so much flowery earth; "
      "and the distant ship revealing only the tops of her masts, seems struggling forward, not through high rolling waves, but through the tall grass of a rolling prairie.",
      MAIN,
      "In calm weather, a sailor can come to feel as comfortable on the sea as on land.",
      "Sailors in small boats are often afraid that the distant ship will not return for them.|unsup",
      "Ships sailing through high waves are hard to see from a small whaling boat.|det",
      "Sailors in whale boats wish they could leave the sea and farm the prairies instead.|unsup",
      "The sea feels 'land-like', like 'flowery earth', and the ship seems to move through prairie grass.")
    L(6, "ball", "novel", "The narrator introduces a father and his daughter.",
      "Both the father and the daughter were of the sort that would normally have avoided all observation; that is, all observation in that extraordinary modern world "
      "which calls out everything except strength. Both of them had strength below the surface; they were like quiet peasants owning enormous and unquarried mines. "
      "The father with his square face and grey side whiskers, the daughter with her square face and golden fringe of hair, were both stronger than they know; stronger than anyone knew.",
      MAIN,
      "The father and daughter are quiet people whose great strength goes unnoticed by others and even by themselves.",
      "The father and daughter are wealthy landowners whose enormous mines have made them famous throughout the modern world.|fig",
      "The father and daughter look so alike that people who meet them often mistake one for the other.|det",
      "The father and daughter are weak and timid, so they try to avoid the notice of everyone around them.|opp",
      "'Strength below the surface' and 'stronger than anyone knew' state the idea; the mines are a comparison, not a fact.")
    L(5, "ball", "novel", "A group of prisoners has just recognized one another when the man in charge of them appears.",
      "Then all these bewildered but partly amicable recognitions were cloven by a cruel voice which always made all human blood turn bitter. "
      "The Master was standing in the middle of the room surveying the scene like a great artist looking at a completed picture. "
      "Handsome as he looked, they had never seen so clearly what was really hateful in his face; and even then they could only express it by saying that the arched brows "
      "and the long emphatic chin gave it always a look of being lit from below, like the face of some infernal actor.",
      MAIN,
      "The Master's arrival interrupts the group, and despite his good looks his face now seems clearly sinister to them.",
      "The prisoners are pleased by the Master's arrival because he looks like a great artist calmly admiring his finished work.|opp",
      "The Master is an actor who has been hired to frighten the prisoners by standing in strange lighting.|fig",
      "The prisoners are so confused by their recognitions that they do not notice when the Master enters the room.|opp",
      "His 'cruel voice' breaks in, and they see 'what was really hateful in his face'.")
    L(5, "emma", "novel", "Emma Woodhouse has just learned that her matchmaking plans for her friend Harriet have gone badly wrong.",
      "The hair was curled, and the maid sent away, and Emma sat down to think and be miserable.--It was a wretched business indeed!--Such an overthrow of every thing she had been wishing for!"
      "--Such a development of every thing most unwelcome!--Such a blow for Harriet!--that was the worst of all. Every part of it brought pain and humiliation, of some sort or other; "
      "but, compared with the evil to Harriet, all was light.",
      MAIN,
      "Emma is miserable about the failed plan, and what troubles her most is the harm done to Harriet.",
      "Emma is relieved that the plan has failed, since she never really wanted it to succeed for Harriet.|opp",
      "Emma blames Harriet for the failure of the plan and resolves to stop seeing her as a friend.|unsup",
      "Emma is mainly upset about her own humiliation and gives little thought to Harriet's feelings.|rev",
      "'Such a blow for Harriet!--that was the worst of all' and 'compared with the evil to Harriet, all was light.'")
    L(6, "emma", "novel", "Mrs. Elton, a newcomer to the village, has been invited by Mr. Knightley to visit his estate, Donwell.",
      "Donwell was famous for its strawberry-beds, which seemed a plea for the invitation: but no plea was necessary; cabbage-beds would have been enough to tempt the lady, "
      "who only wanted to be going somewhere. She promised him again and again to come--much oftener than he doubted--and was extremely gratified by such a proof of intimacy, "
      "such a distinguishing compliment as she chose to consider it.",
      "According to the text, why would Mrs. Elton have accepted the invitation even without the strawberries?",
      "She was eager to go anywhere at all.",
      "She preferred cabbages to strawberries.|fig",
      "Mr. Knightley had asked her many times.|rev",
      "She wanted to buy plants for her garden.|unsup",
      "She 'only wanted to be going somewhere', so 'cabbage-beds would have been enough'.")
    L(5, "emma", "novel", "Emma has realized that her advice to her friend Harriet was based on a mistake.",
      "She now resolved to keep Harriet no longer in the dark. She had reason to believe her nearly recovered from her cold, and it was desirable that she should have as much time as possible "
      "for getting the better of her other complaint before the gentleman's return. She went to Mrs. Goddard's accordingly the very next day, to undergo the necessary penance of communication; "
      "and a severe one it was.",
      MAIN,
      "Emma decides she must tell Harriet the truth soon, even though doing so will be painful for her.",
      "Emma decides to wait until Harriet has fully recovered from her cold before telling her anything at all.|rev",
      "Emma visits Mrs. Goddard to ask her advice about how to help Harriet recover from her cold.|det",
      "Emma is pleased to have good news to share with Harriet about the gentleman's return.|opp",
      "She resolves to keep Harriet 'no longer in the dark' and goes 'the very next day' to a 'severe' penance.")
    L(6, "emma", "novel", "Emma has just met Mrs. Elton, a bride who has recently arrived in the village.",
      "She did not really like her. She would not be in a hurry to find fault, but she suspected that there was no elegance;--ease, but not elegance.-- "
      "She was almost sure that for a young woman, a stranger, a bride, there was too much ease. Her person was rather good; her face not unpretty; "
      "but neither feature, nor air, nor voice, nor manner, were elegant. Emma thought at least it would turn out so.",
      MAIN,
      "Emma forms an unfavorable first impression of Mrs. Elton, though she admits it is not yet a settled judgment.",
      "Emma admires Mrs. Elton's elegant manner but finds her face and figure rather plain on first meeting.|rev",
      "Emma decides that Mrs. Elton is a pleasant stranger whom she would like to know much better.|opp",
      "Emma is certain that Mrs. Elton is unpleasant and is eager to find fault with her as soon as she possibly can.|ovr",
      "She 'did not really like her' but 'would not be in a hurry to find fault' and thinks it 'would turn out so'.")
    L(5, "persuasion", "novel", "Anne Elliot is visiting friends when her sister Mary points out a man on the street.",
      "Mary, resenting that she should be supposed not to know her own cousin, began talking very warmly about the family features, and protesting still more positively that it was Mr Elliot, "
      "calling again upon Anne to come and look for herself, but Anne did not mean to stir, and tried to be cool and unconcerned. Her distress returned, however, on perceiving smiles and "
      "intelligent glances pass between two or three of the lady visitors, as if they believed themselves quite in the secret. It was evident that the report concerning her had spread.",
      MAIN,
      "Anne tries to seem calm, but she is upset to see signs that others are gossiping about her.",
      "Anne eagerly joins Mary at the window to confirm that the man on the street is their cousin.|opp",
      "Mary is embarrassed to discover that she was wrong about the identity of the man in the street.|unsup",
      "The lady visitors are amused by Mary's mistake and laugh at her for not knowing her cousin.|unsup",
      "Anne 'tried to be cool', but 'her distress returned' at the knowing glances showing 'the report concerning her had spread'.")
    L(6, "persuasion", "novel", "Anne Elliot is being urged to go to the theater instead of attending a family party.",
      "\"If it depended only on my inclination, ma'am, the party at home (excepting on Mary's account) would not be the smallest impediment. "
      "I have no pleasure in the sort of meeting, and should be too happy to change it for a play, and with you. But, it had better not be attempted, perhaps.\" "
      "She had spoken it; but she trembled when it was done, conscious that her words were listened to, and daring not even to try to observe their effect.",
      MAIN,
      "Anne admits she would rather go to the play, and she is nervous about how her words will be received.",
      "Anne says firmly that she will go to the play, since she has no interest at all in the family party at home.|ovr",
      "Anne refuses the invitation to the play because she is looking forward to the party at home.|opp",
      "Anne speaks calmly and watches closely to see how the others in the room respond to her words.|opp",
      "She would be 'too happy to change it for a play' but 'trembled' and dared not observe the effect.")
    L(5, "persuasion", "novel", "Mr Elliot, Anne's cousin, has been talking with her about the people her father spends time with.",
      "He looked, as he spoke, to the seat which Mrs Clay had been lately occupying: a sufficient explanation of what he particularly meant; and though Anne could not believe in their having "
      "the same sort of pride, she was pleased with him for not liking Mrs Clay.",
      "According to the text, why is Anne pleased with Mr Elliot?",
      "He seems to share her dislike of Mrs Clay.",
      "He has the same sort of pride that she has.|rev",
      "He has offered Mrs Clay a seat beside him.|unsup",
      "He has explained his views to her clearly.|det",
      "She 'was pleased with him for not liking Mrs Clay'; she doubts they share the same pride.")
    L(4, "moby", "novel", "The narrator, Ishmael, is signing on to a whaling ship and is being offered a share of its future profits.",
      "It might be thought that this was a poor way to accumulate a princely fortune--and so it was, a very poor way indeed. But I am one of those that never take on about princely fortunes, "
      "and am quite content if the world is ready to board and lodge me, while I am putting up at this grim sign of the Thunder Cloud.",
      "According to the text, what is the narrator's attitude toward his likely earnings?",
      "He accepts that they will be small, since he wants little more than food and a place to stay.",
      "He is angry that the share he is offered is too small to make him rich after the voyage.|opp",
      "He expects that a whaling voyage will make him a fortune large enough to live like a prince for the rest of his life.|rev",
      "He worries that he will not be able to pay for his food and lodging while he is at sea.|unsup",
      "He is 'quite content if the world is ready to board and lodge me'.")
    return e.items


def informational() -> list[dict]:
    e = Entries("RW-IAI-01", "RW-IAI1", 5603, start=220)

    def I(d, stim, stem, ok, w1, w2, w3, expl):
        e.add(d, stem, ok, [_w(w) for w in (w1, w2, w3)], expl, stimulus=stim)

    I(4, "Many people picture glaciers as frozen in place, but glaciers flow. Under their own weight, the deep layers of ice deform slowly, like very thick syrup, "
         "and meltwater at the base can let the whole glacier slide over the rock beneath it. Some glaciers in Greenland move more than 30 meters a day.",
      MAIN,
      "Glaciers are not fixed in place but move, sometimes quickly.",
      "Glaciers in Greenland are melting faster than glaciers in other parts of the world.|unsup",
      "The deep layers of a glacier are made of thick syrup rather than of solid ice.|fig",
      "Meltwater at the base of a glacier is the only reason that the glacier moves.|ovr",
      "The text corrects the 'frozen in place' picture and explains two ways glaciers move.")
    I(5, "In 1907, engineer Amalia Rojas proposed a tunnel under the Varn River to replace the ferry that carried most of the city's traffic. City leaders rejected the plan as too costly. "
         "Rojas spent the next twelve years refining the design and collecting traffic counts that showed the ferry could no longer keep up. In 1923 the city finally approved a tunnel "
         "built almost exactly to her plan.",
      MAIN,
      "Rojas's persistence and evidence eventually won approval for a tunnel she had first proposed years earlier.",
      "City leaders rejected Rojas's tunnel because the ferry already carried most of the city's traffic efficiently.|opp",
      "Rojas designed both the ferry and the tunnel that later replaced it under the Varn River in 1923.|unsup",
      "The tunnel under the Varn River cost far more to build in 1923 than it would have cost in 1907.|unsup",
      "Rejection, twelve years of refining and evidence, then approval of her plan.")
    I(6, "Ecologist Priya Anand studied why some meadows recover quickly after a drought while others do not. Meadows with many plant species recovered faster than meadows dominated "
         "by one or two species, even when the dominant species were themselves drought-tolerant. Anand suggests that a mix of species with different root depths and growth seasons "
         "lets some plants thrive whatever conditions follow a drought.",
      MAIN,
      "Meadows with many plant species tend to recover from drought faster, possibly because their variety covers more conditions.",
      "Meadows dominated by drought-tolerant species recover from drought faster than meadows with a mix of species.|opp",
      "Plants with deep roots are the only plants that survive a drought in most meadows that Anand studied.|ovr",
      "Anand found that droughts are becoming more frequent in meadows around the world, harming most plants.|unsup",
      "The finding is that diverse meadows recover faster; the last sentence gives the possible reason.")
    I(4, "Before the town of Lissa built a library in 1965, its only books were kept in the back room of the post office. The postmaster, Ruth Calloway, "
         "lent them to anyone who asked, kept careful records in a notebook, and bought new titles with money raised at bake sales. When the library opened, her notebook "
         "listed more than 9,000 loans.",
      "According to the text, how did Calloway pay for new books?",
      "By selling homemade cakes and pastries.",
      "With small fees charged for each loan.|unsup",
      "With money from the post office.|unsup",
      "With funds from the new library.|rev",
      "She 'bought new titles with money raised at bake sales'.")
    I(5, "The violinist Teo Brandt rarely performs the famous concertos that most soloists build their careers on. Instead, he searches archives for works by forgotten composers, "
         "many of whom were women or lived outside the major musical capitals. His recordings have returned more than forty such pieces to concert programs, and other violinists "
         "have begun to perform them as well.",
      MAIN,
      "Brandt has built his career on reviving neglected works, and his efforts have influenced other performers.",
      "Brandt believes that the famous violin concertos are poorly written and should no longer be performed.|ovr",
      "Brandt has composed more than forty pieces for the violin, many of them in the style of earlier, forgotten composers.|unsup",
      "Most violinists build their careers on famous concertos because audiences refuse to hear unfamiliar works.|unsup",
      "He searches archives for forgotten works and has returned forty to programs, and others now play them.")
    I(6, "For decades, historians assumed that ordinary people in the medieval town of Hollin could not read, since few owned books. A recent study of the town's court records "
         "complicates that view. Hundreds of witnesses, including servants and laborers, were asked to read short documents aloud in court, and most of them could. "
         "Owning books, the study suggests, was a poor measure of whether people could read.",
      MAIN,
      "Court records suggest that many ordinary people in Hollin could read, even though few of them owned books.",
      "Most servants and laborers in medieval Hollin owned books, which they brought with them to court.|rev",
      "Historians have shown that ordinary people in Hollin could not read, because so few of them owned any books.|opp",
      "The court in medieval Hollin required every witness to learn to read before giving any evidence.|unsup",
      "The study 'complicates' the old view: most witnesses could read, so book ownership was a poor measure.")
    I(3, "Rain gardens are shallow beds of plants placed where rainwater runs off roofs and driveways. Instead of flowing into storm drains, the water soaks into the soil "
         "beneath the garden, where roots and soil filter out some pollutants. A well-placed rain garden can absorb much of the water from a typical storm.",
      MAIN,
      "Rain gardens catch runoff and let it soak into the ground, cleaning some of it along the way.",
      "Rain gardens need to be watered more often than other gardens because they are so shallow.|unsup",
      "Rain gardens are usually built beside storm drains to carry away water from roofs and driveways.|rev",
      "Rain gardens remove every pollutant from rainwater before it reaches the soil beneath them.|ovr",
      "The text explains what rain gardens are and what they do with runoff.")
    I(5, "Psychologist Leo Varga gave two groups of volunteers the same puzzle. One group was told that the puzzle measured intelligence; the other was told it was a game. "
         "The 'game' group solved the puzzle faster and reported enjoying it more. Varga argues that describing a task as a test can create pressure that makes the task harder.",
      MAIN,
      "Varga's experiment suggests that calling a task a test can make people perform worse on it.",
      "Varga's experiment shows that people who enjoy puzzles are more intelligent than people who do not enjoy them.|unsup",
      "Varga's experiment shows that games are more difficult to solve than puzzles that measure intelligence.|rev",
      "Varga's volunteers were told that the puzzle measured intelligence, and most of them found it enjoyable.|det",
      "The 'game' group did better, and Varga argues that test framing adds pressure.")
    I(4, "The Marsh Street bakery in Corvel has used the same sourdough starter since 1891. Each night, bakers feed it with flour and water and set some aside for the next day. "
         "Scientists who tested the starter found that the yeasts in it today are closely related to those described in a 1902 report on the bakery's bread.",
      "According to the text, what did scientists find when they tested the starter?",
      "Its yeasts are closely related to those described in 1902.",
      "Its yeasts have changed completely since the bakery opened.|opp",
      "Its flour and water come from the same source as in 1891.|unsup",
      "It has been fed only once a week for most of its history.|unsup",
      "The yeasts 'are closely related to those described in a 1902 report'.")
    I(6, "Cities often plant fast-growing trees to provide shade quickly. Urban forester Mina Park argues this can backfire. Fast-growing species tend to have weak wood, "
         "and in storms they drop branches that damage cars and power lines. Many also die within thirty years, so cities must replant just as the trees reach full size. "
         "Slower-growing species, she says, cost less over a tree's lifetime.",
      MAIN,
      "Park argues that slower-growing trees are a better long-term choice for cities than fast-growing ones.",
      "Park argues that cities should plant fast-growing trees because they provide shade sooner than other trees.|opp",
      "Park argues that cities should stop planting trees near cars and power lines because of storm damage.|ovr",
      "Park argues that most city trees die within thirty years no matter which species a city decides to plant.|ovr",
      "Problems with fast growers lead to her conclusion that slow growers cost less over time.")
    I(5, "The Kessler Prize for science writing has been awarded every year since 1974. Early winners were mostly scientists writing about their own research. "
         "Since 2000, however, most winners have been journalists who write about many fields. The prize's organizers say the change reflects how science writing itself has changed: "
         "more of it is now done by people who explain other people's work.",
      MAIN,
      "The kind of writer who wins the Kessler Prize has shifted, which organizers link to changes in science writing.",
      "The Kessler Prize was created in 1974 to reward scientists who write clearly about their own research.|det",
      "Journalists write about science more accurately than scientists do, according to the prize's organizers.|unsup",
      "The organizers changed the rules of the Kessler Prize in 2000 so that scientists could no longer win.|unsup",
      "Winners moved from scientists to journalists, and organizers explain why.")
    I(7, "Linguist Ada Okonkwo studied how speakers of Teln, a language with no word for 'left' or 'right,' describe locations. Instead of saying 'the cup is to your left,' "
         "Teln speakers say 'the cup is to the north.' Okonkwo found that even young Teln children keep track of compass directions indoors and in unfamiliar places, "
         "a skill that speakers of English rarely develop without training. She suggests that the way a language describes space may shape the skills its speakers practice.",
      MAIN,
      "Teln speakers track compass directions unusually well, which Okonkwo links to how their language describes space.",
      "Teln speakers have no way to describe where objects are located, so they rely on gestures to point to them.|unsup",
      "English speakers are better than Teln speakers at describing locations, since English has words for left and right.|rev",
      "Young Teln children cannot find their way in unfamiliar places until they have learned the compass directions.|opp",
      "The finding (children track directions) and the suggestion (language shapes practiced skills) form the main idea.")
    I(4, "When the Port Alba fish market moved to a new building in 2015, its managers expected sales to rise. Instead, many longtime customers stopped coming. "
         "Surveys found that the new site, at the edge of town, was hard to reach without a car, and that customers missed talking with the fishers at the old harbor stalls.",
      "According to the text, why did many longtime customers stop coming?",
      "The new site was hard to reach and lacked the contact with fishers they valued.",
      "The new building charged higher prices than the old harbor stalls had charged their customers.|unsup",
      "The fishers who sold at the old stalls refused to move to the new building.|unsup",
      "The managers closed the market on the days when most customers used to visit.|unsup",
      "Surveys cite access without a car and missing the fishers.")
    I(6, "For centuries, the people of the island of Ketu built houses on tall wooden posts. Visitors often assumed the posts protected against floods. "
         "But Ketu rarely floods. Anthropologist Sara Mendez found that the space under each house serves as a shaded workshop where families weave, repair nets and "
         "meet neighbors during the hottest hours, which suggests the design is mainly about daily life rather than disaster.",
      MAIN,
      "Ketu's raised houses seem designed mainly to create useful shaded space, not to guard against floods.",
      "Ketu's raised houses were built to protect families from the floods that often strike the island.|opp",
      "Visitors to Ketu often help families weave and repair nets in the shade beneath their houses.|unsup",
      "Families on Ketu prefer to work outdoors in the sun rather than in the shade beneath their houses.|opp",
      "Mendez's finding overturns the flood explanation in favor of daily use.")
    I(5, "Most people think of the cello as an instrument for slow, mournful music. Composer Ilse Haug set out to challenge that image. Her Cello Sonata No. 2 includes "
         "a fast dance, a section in which the cellist taps the body of the instrument like a drum, and a finale played almost entirely in the instrument's highest range.",
      MAIN,
      "Haug wrote a sonata meant to show that the cello can do far more than play slow, sad music.",
      "Haug believes that slow, mournful music is the most difficult kind of music for a cello to play.|unsup",
      "Haug's sonata was written for a drummer and a cellist who perform its fast dance together.|fig",
      "Haug's sonata is played almost entirely in the cello's lowest range to create a mournful sound.|rev",
      "She 'set out to challenge that image', and the examples show how.")
    I(3, "Cranberries do not grow underwater. They grow on low vines in sandy bogs. At harvest time, farmers flood the bogs, and the ripe berries, which contain small pockets of air, "
         "float to the surface, where they can be gathered easily.",
      "According to the text, why do cranberries float when the bogs are flooded?",
      "They hold trapped air inside them.",
      "They grow on vines underwater.|opp",
      "Farmers add sand to the water.|unsup",
      "The vines are cut before the flooding.|unsup",
      "The berries 'contain small pockets of air'.")
    I(6, "Economist Hana Ito studied neighborhoods where a large grocery store opened in an area that previously had only small corner shops. Residents bought more fresh produce "
         "afterward, but only slightly more, and much of the increase came from people who had already been buying produce elsewhere. Ito concludes that store access matters, "
         "but that habits and prices matter more for what people eat.",
      MAIN,
      "Opening a grocery store changed residents' eating only a little, suggesting habits and prices matter more than access.",
      "Opening a large grocery store greatly increased the amount of fresh produce that residents of each neighborhood ate.|ovr",
      "Corner shops in the neighborhoods sold more fresh produce than the large grocery stores that later opened there.|unsup",
      "Residents of the neighborhoods stopped buying any fresh produce once the large grocery stores had opened.|opp",
      "Small change, mostly from existing buyers, so access matters less than habits and prices.")
    I(5, "The children's author Nell Osei wrote her first book at 61, after a career as a nurse. Her stories, set in hospital waiting rooms and night shifts, "
         "are full of details that only someone who had worked there would know. Critics have said that her late start gave her books a depth that is rare in writing for children.",
      MAIN,
      "Osei's long nursing career, before she began writing, gave her children's books unusual depth and detail.",
      "Osei stopped working as a nurse because she wanted to write books for children full time.|unsup",
      "Critics have complained that Osei's books contain too many details about hospitals for young children to enjoy.|opp",
      "Osei wrote most of her children's books during night shifts at the hospital where she worked.|unsup",
      "Her nursing experience supplies details and, critics say, depth.")
    I(7, "Astronomers once believed that planets could form only around single stars, since the pull of a second star would disrupt the disk of gas and dust from which planets grow. "
         "Over the past two decades, however, telescopes have found dozens of planets orbiting pairs of stars. Models now show that disks can survive around a close pair, "
         "as long as the planets form far enough out to avoid the strongest pulls.",
      MAIN,
      "Discoveries have shown that planets can form around pairs of stars, contrary to an earlier belief.",
      "Planets can form only around single stars, because a second star always disrupts the disk of gas and dust.|opp",
      "Planets orbiting pairs of stars form closer to their stars than planets that orbit single stars do.|rev",
      "Telescopes built in the past two decades have found that most stars exist in close pairs.|unsup",
      "The old belief is overturned by discoveries and explained by new models.")
    I(4, "The Selby Canal, opened in 1832, once carried coal barges between the mines and the coast. Railways took its traffic within thirty years, and by 1950 it was choked with weeds. "
         "Volunteers began clearing it in 1978. Today the canal carries pleasure boats, and its towpath is one of the region's most popular walking routes.",
      MAIN,
      "The Selby Canal declined after railways arrived but has been restored for leisure use.",
      "The Selby Canal still carries coal barges, though fewer than when it first opened in 1832.|opp",
      "Railways were built along the Selby Canal's towpath to carry coal more quickly to the coast.|unsup",
      "Volunteers built the Selby Canal in 1978 to give walkers and boaters a new route.|rev",
      "Use, decline, then revival for pleasure boats and walkers.")
    I(5, "Many species of ants farm. Leafcutter ants, for example, do not eat the leaves they carry. They chew them into a paste on which they grow a fungus, "
         "and the fungus is what they eat. The ants weed their gardens, removing molds that would harm the fungus, and when a young queen founds a new colony, "
         "she carries a piece of the fungus with her to start a new garden.",
      "According to the text, what do leafcutter ants eat?",
      "A crop they raise on leaf pulp.",
      "The leaves that they carry back to the nest.|opp",
      "The molds that they remove from their gardens.|rev",
      "Small insects that they find on the leaves.|unsup",
      "They 'grow a fungus, and the fungus is what they eat'.")
    I(6, "Museum curator Elias Moore argues that labels in art museums are often too long. In a study at the Harlow Gallery, visitors spent an average of eight seconds reading labels "
         "of over 150 words, often stopping partway through, but read labels of 50 words to the end. Visitors who read short labels also spent more time looking at the artworks themselves.",
      MAIN,
      "Moore's study suggests that shorter labels are read more fully and leave visitors more time for the art.",
      "Moore's study suggests that visitors learn more from long labels because long labels contain more information about each work.|opp",
      "Moore's study shows that most visitors to the Harlow Gallery never look at the artworks at all.|ovr",
      "Moore's study shows that visitors spend about eight seconds looking at each artwork in the gallery.|det",
      "Short labels were finished and freed attention for the art.")
    I(5, "In the 1800s, many cities in Europe got their drinking water from rivers that also carried waste. Engineer Johann Kerr argued that water should instead come from springs "
         "in the hills and travel to the city through closed pipes. When the city of Edran adopted his plan in 1868, deaths from waterborne illness fell by half within five years.",
      MAIN,
      "Kerr's plan to bring clean water from hill springs sharply reduced illness when Edran adopted it.",
      "Kerr argued that cities should clean the river water that also carried waste before people drank it.|unsup",
      "Most European cities stopped taking drinking water from rivers in 1868 after Kerr proposed his plan.|ovr",
      "Deaths from waterborne illness in Edran rose after the city began piping water from springs.|opp",
      "Kerr's plan and its result in Edran are the core.")
    I(7, "Biologists have long been puzzled by why some songbirds learn many songs while close relatives learn only a few. A study of 40 species by ornithologist Lena Ruiz "
         "found that species with larger song repertoires tended to live in dense forests, where sound fades quickly and a varied song may be easier to pick out. "
         "Ruiz cautions that the pattern does not prove the forests caused the difference.",
      MAIN,
      "Ruiz found that larger song repertoires are linked to dense forests, though the cause is not yet proven.",
      "Ruiz proved that living in dense forests causes songbirds of every species to learn larger numbers of songs.|ovr",
      "Ruiz found that songbirds in dense forests learn fewer songs than birds in open country.|opp",
      "Ruiz found that sound fades more slowly in dense forests than it does in open country.|rev",
      "An association with a stated caution about cause.")
    I(4, "The town of Oakridge replaced its old streetlights with lamps that point downward instead of spreading light in all directions. "
         "The new lamps use less electricity, and residents report that they can now see the stars from their gardens for the first time in years.",
      MAIN,
      "Oakridge's new downward-pointing lamps save energy and have made the night sky visible again.",
      "Oakridge's residents asked for brighter streetlights so that they could see their gardens at night.|unsup",
      "Oakridge's new lamps spread light in all directions, which uses more electricity than before.|rev",
      "Oakridge's residents can see the stars because the town turned off all of its streetlights.|ovr",
      "Two benefits of the new lamps: less electricity and visible stars.")
    I(6, "The poet Ama Darko wrote in both English and Twi, but she did not simply translate her poems from one language to the other. Scholar Kofi Asante has shown that "
         "her paired poems often differ in imagery and even in their endings, each written to fit the sounds and associations of its own language. "
         "Readers who know only one version, he argues, are reading only half of each poem.",
      MAIN,
      "Darko wrote distinct versions of her poems in two languages, so each version adds something to the whole.",
      "Darko translated each of her poems word for word so that English and Twi readers would read the same poem.|opp",
      "Darko wrote most of her poems in Twi and later asked other writers to translate them into English.|unsup",
      "Asante argues that Darko's English poems are better than her poems in Twi because they have more imagery.|unsup",
      "The paired poems differ by design, and Asante concludes each version is 'half' of the poem.")
    I(5, "Weather forecasters in the city of Brask once relied mainly on a few large weather stations. In 2019 the city began collecting readings from 4,000 small sensors "
         "mounted on streetlights. Forecasters found that rain often began in some neighborhoods twenty minutes before it reached the stations, and the city's flood warnings "
         "now go out earlier as a result.",
      MAIN,
      "Brask's many small sensors have helped forecasters spot rain sooner and issue earlier flood warnings.",
      "Brask replaced its large weather stations with streetlights that measure how much rain has fallen in each neighborhood.|unsup",
      "Rain in Brask usually falls on the large weather stations about twenty minutes before reaching other neighborhoods.|rev",
      "Brask's forecasters have found that small sensors are less accurate than large weather stations at measuring rain.|unsup",
      "The sensors catch rain earlier, so warnings go out sooner.")
    return e.items
