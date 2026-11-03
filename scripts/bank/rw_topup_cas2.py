"""Top-up batch 1 for Text structure and purpose (RW-CAS-02), written 2026-11-02 after the bank coverage audit.

Literary items use word-for-word public-domain excerpts (see rw_pd.py); informational items use invented people,
places and studies. Stems cover main purpose, overall structure and the function of one sentence.
All are drafts that need an independent blind solve and human review.
"""
from rw_build import Entries
from rw_pd import WORKS, mark_public_domain

PURPOSE = "Which choice best states the main purpose of the text?"
STRUCTURE = "Which choice best describes the overall structure of the text?"
FUNCTION = "Which choice best describes the function of the sentence that begins '{start}' in the text as a whole?"


def _w(s: str) -> tuple[str, str]:
    text, code = s.rsplit("|", 1)
    return text, code


def _intro(work_key: str, kind: str, context: str) -> str:
    author, title, year, _ = WORKS[work_key]
    return f"The following text is from {author}'s {year} {kind} {title}. {context}\n\n"


def literary() -> list[dict]:
    e = Entries("RW-CAS-02", "RW-CAS2", 5301, start=200)

    def L(d, work_key, kind, context, excerpt, stem, ok, w1, w2, w3, expl):
        e.add(d, stem, ok, [_w(w) for w in (w1, w2, w3)], expl, stimulus=_intro(work_key, kind, context) + excerpt)
        mark_public_domain(e.items[-1], work_key)

    L(4, "brown", "short story collection", "The narrator is a newspaper reporter writing up an investigation.",
      "I know it is the practice of journalists to put the end of the story at the beginning and call it a headline. "
      "I know that journalism largely consists in saying \"Lord Jones Dead\" to people who never knew that Lord Jones was alive. "
      "Your present correspondent thinks that this, like many other journalistic customs, is bad journalism; and that the Daily Reformer has to set a better example in such things. "
      "He proposes to tell his story as it occurred, step by step.",
      PURPOSE,
      "To criticize a common newspaper habit and explain that the narrator will tell his story in order.",
      "To report the death of Lord Jones and describe how the public first learned of it from the newspapers.|det",
      "To argue that newspapers should stop writing about public figures whom most readers have never met.|ovr",
      "To describe how the Daily Reformer chooses which stories to place at the start of each edition.|unsup",
      "The narrator mocks headline-first reporting as 'bad journalism' and announces he will go 'step by step'. Lord Jones is only an example.")
    L(5, "brown", "short story collection", "The narrator is walking through the English countryside.",
      "I was walking along a public path that threads through a private Devonshire orchard and seems to point towards Devonshire cider, "
      "when I came suddenly upon just such a place as the path suggested. It was a long, low inn, consisting really of a cottage and two barns; "
      "thatched all over with the thatch that looks like brown and grey hair grown before history. But outside the door was a sign which called it the Blue Dragon; "
      "and under the sign was one of those long rustic tables that used to stand outside most of the free English inns, before teetotallers and brewers between them destroyed freedom. "
      "And at this table sat three gentlemen, who might have lived a hundred years ago.",
      PURPOSE,
      "To describe a country inn and its guests so that the scene seems to belong to an earlier time.",
      "To explain why the inn called the Blue Dragon had become less popular than it was a century earlier.|unsup",
      "To compare the inns of Devonshire with the inns that can be found in other parts of England.|unsup",
      "To introduce three gentlemen by describing what each one looked like and how each one was dressed.|det",
      "Thatch 'grown before history', tables that 'used to stand' outside inns, and men who 'might have lived a hundred years ago' all make the scene feel old.")
    L(5, "moby", "novel", "The narrator has been describing the heads of two kinds of whale.",
      "Ere this, you must have plainly seen the truth of what I started with--that the Sperm Whale and the Right Whale have almost entirely different heads. "
      "To sum up, then: in the Right Whale's there is no great well of sperm; no ivory teeth at all; no long, slender mandible of a lower jaw, like the Sperm Whale's. "
      "Nor in the Sperm Whale are there any of those blinds of bone; no huge lower lip; and scarcely anything of a tongue. "
      "Again, the Right Whale has two external spout-holes, the Sperm Whale only one.",
      STRUCTURE,
      "It restates a claim made earlier and then lists features that the two whales do not share.",
      "It describes the head of one whale in detail and then explains why the other whale is harder to study.|unsup",
      "It presents a common belief about two whales and then gives evidence that the belief is mistaken.|rev",
      "It explains how whalers tell the two whales apart and then describes how each one is hunted.|unsup",
      "The first sentence recalls 'what I started with', and the rest sums up differences between the two heads.")
    L(6, "moby", "novel", "The narrator pauses the story of a hunt for a white whale named Moby Dick.",
      "I do not know where I can find a better place than just here, to make mention of one or two other things, which to me seem important, "
      "as in printed form establishing in all respects the reasonableness of the whole story of the White Whale, more especially the catastrophe. "
      "For this is one of those disheartening instances where truth requires full as much bolstering as error. "
      "So ignorant are most landsmen of some of the plainest and most palpable wonders of the world, that without some hints touching the plain facts, "
      "historical and otherwise, of the fishery, they might scout at Moby Dick as a monstrous fable, or still worse and more detestable, a hideous and intolerable allegory.",
      PURPOSE,
      "To explain that the narrator will give some facts about whaling so that readers do not dismiss his story as invented.",
      "To admit that parts of the story of the White Whale were exaggerated to make the tale more exciting for readers.|rev",
      "To complain that people on land are less intelligent than the sailors who work in the whale fishery.|ovr",
      "To describe the catastrophe at the end of the hunt before telling how the hunt began.|unsup",
      "He offers 'plain facts' about the fishery so that readers who know little of it will not 'scout at Moby Dick as a monstrous fable'.")
    L(4, "persuasion", "novel", "Sir Walter Elliot, a proud baronet, has run into debt.",
      "The undesirableness of any other house in the same neighbourhood for Sir Walter was certainly much strengthened by one part, and a very material part of the scheme, "
      "which had been happily engrafted on the beginning. He was not only to quit his home, but to see it in the hands of others; "
      "a trial of fortitude, which stronger heads than Sir Walter's have found too much. Kellynch Hall was to be let. "
      "This, however, was a profound secret, not to be breathed beyond their own circle.",
      FUNCTION.format(start="Kellynch Hall was"),
      "It names directly the step that the previous sentence calls a trial of fortitude for Sir Walter.",
      "It introduces a new problem that makes the family's plan impossible to carry out.|unsup",
      "It explains why Sir Walter would prefer to live in another house near Kellynch Hall.|rev",
      "It reveals that Sir Walter's neighbors have already learned the family's secret about Kellynch Hall.|opp",
      "The previous sentence speaks of seeing his home 'in the hands of others'; this short sentence names that step directly.")
    L(5, "persuasion", "novel", "Anne Elliot meets two friends of Captain Wentworth, a naval officer.",
      "They all met, and were introduced. Captain Harville was a tall, dark man, with a sensible, benevolent countenance; a little lame; "
      "and from strong features and want of health, looking much older than Captain Wentworth. Captain Benwick looked, and was, the youngest of the three, "
      "and, compared with either of them, a little man. He had a pleasing face and a melancholy air, just as he ought to have, and drew back from conversation.",
      PURPOSE,
      "To introduce two characters by describing how each looks and carries himself.",
      "To explain why Captain Wentworth admires his two friends more than he admires anyone else.|unsup",
      "To show that Captain Harville is in poor health because of an injury suffered at sea.|ovr",
      "To suggest that Captain Benwick is unhappy with the way the introductions were made.|unsup",
      "The text describes Harville and then Benwick: their looks, ages and manner.")
    L(6, "persuasion", "novel", "Anne Elliot visits Mrs Smith, a friend who is ill and cannot go out.",
      "An account of the concert was immediately claimed; and Anne's recollections of the concert were quite happy enough to animate her features and make her rejoice to talk of it. "
      "All that she could tell she told most gladly, but the all was little for one who had been there, and unsatisfactory for such an enquirer as Mrs Smith, "
      "who had already heard, through the short cut of a laundress and a waiter, rather more of the general success and produce of the evening than Anne could relate, "
      "and who now asked in vain for several particulars of the company.",
      PURPOSE,
      "To show, with some humor, that Mrs Smith already knows more about the evening than Anne can tell her.",
      "To show that Anne is unwilling to talk about the concert because the evening made her unhappy and restless.|opp",
      "To explain how Anne came to hear about the concert from a laundress and a waiter.|rev",
      "To describe the music that was played at the concert and how the audience received it.|unsup",
      "Mrs Smith, informed 'through the short cut of a laundress and a waiter', knows 'rather more' than Anne and asks 'in vain' for details.")
    L(5, "emma", "novel", "Emma Woodhouse has been trying to avoid a man who has upset her.",
      "The weather was most favourable for her; though Christmas Day, she could not go to church. Mr. Woodhouse would have been miserable had his daughter attempted it, "
      "and she was therefore safe from either exciting or receiving unpleasant and most unsuitable ideas. The ground covered with snow, and the atmosphere in that unsettled state "
      "between frost and thaw, which is of all others the most unfriendly for exercise, every morning beginning in rain or snow, and every evening setting in to freeze, "
      "she was for many days a most honourable prisoner.",
      PURPOSE,
      "To show that bad weather keeps Emma at home, which spares her from meeting people she would rather avoid.",
      "To show that Emma is unhappy about missing church on Christmas Day because of the snow.|opp",
      "To explain why Mr. Woodhouse dislikes winter more than any other season of the year.|unsup",
      "To describe how the people of the village spend their days when the roads are covered with snow and ice.|irr",
      "The weather is 'most favourable for her' because it keeps her 'safe' at home; 'honourable prisoner' is said with some relief.")
    L(6, "sense", "novel", "Elinor and Marianne Dashwood are dining with new acquaintances.",
      "Mrs. Jennings, Lady Middleton's mother, was a good-humoured, merry, fat, elderly woman, who talked a great deal, seemed very happy, and rather vulgar. "
      "She was full of jokes and laughter, and before dinner was over had said many witty things on the subject of lovers and husbands; "
      "hoped they had not left their hearts behind them in Sussex, and pretended to see them blush whether they did or not. "
      "Marianne was vexed at it for her sister's sake, and turned her eyes towards Elinor to see how she bore these attacks, "
      "with an earnestness which gave Elinor far more pain than could arise from such common-place raillery as Mrs. Jennings's.",
      STRUCTURE,
      "It describes a guest's teasing and then shows that one sister's concern hurts the other more than the teasing does.",
      "It describes a guest's teasing and then explains why both sisters found the teasing amusing.|opp",
      "It praises a guest's wit and then shows how the sisters try to imitate her manner of speaking.|unsup",
      "It describes the sisters' life in Sussex and then contrasts it with their new life at the dinner.|det",
      "After Mrs. Jennings's jokes, Marianne's earnest look gives Elinor 'far more pain' than the 'common-place raillery'.")
    L(6, "sense", "novel", "Willoughby, a young man, has just carried Marianne home after she hurt her ankle in the rain.",
      "She thanked him again and again; and, with a sweetness of address which always attended her, invited him to be seated. "
      "But this he declined, as he was dirty and wet. Mrs. Dashwood then begged to know to whom she was obliged. "
      "His name, he replied, was Willoughby, and his present home was at Allenham, from whence he hoped she would allow him the honour of calling tomorrow to enquire after Miss Dashwood. "
      "The honour was readily granted, and he then departed, to make himself still more interesting, in the midst of a heavy rain.",
      FUNCTION.format(start="The honour was"),
      "It suggests, with gentle irony, that leaving in the rain only makes Willoughby more appealing.",
      "It shows that Mrs. Dashwood is reluctant to let Willoughby call on the family again.|opp",
      "It explains that Willoughby must leave quickly because his home at Allenham is a long ride away.|unsup",
      "It reveals that Willoughby is worried that he has caught a cold from the heavy rain.|unsup",
      "Departing 'to make himself still more interesting' in heavy rain is the narrator's light joke about the romantic picture he makes.")
    L(5, "sense", "novel", "Marianne Dashwood has been badly hurt by a broken engagement, and Elinor has written to their mother.",
      "To give the feelings or the language of Mrs. Dashwood on receiving and answering Elinor's letter would be only to give a repetition of what her daughters had already felt and said; "
      "of a disappointment hardly less painful than Marianne's, and an indignation even greater than Elinor's. Long letters from her, quickly succeeding each other, "
      "arrived to tell all that she suffered and thought; to express her anxious solicitude for Marianne, and entreat she would bear up with fortitude under this misfortune. "
      "Bad indeed must the nature of Marianne's affliction be, when her mother could talk of fortitude!",
      FUNCTION.format(start="Bad indeed must"),
      "It draws a conclusion about how serious Marianne's suffering is from her mother's unusual advice.",
      "It shows that Mrs. Dashwood blames Marianne for the misfortune described in the letter.|unsup",
      "It explains why the narrator chooses not to repeat Mrs. Dashwood's letters in full.|det",
      "It suggests that Mrs. Dashwood is less upset by the news than her daughters are.|opp",
      "A mother who does not usually urge 'fortitude' now does, so the narrator concludes the trouble must be bad.")
    L(4, "thursday", "novel", "Gabriel Syme is crossing London on a winter afternoon.",
      "He set off at a smart pace, twisting and whirling his stick, in the direction of Covent Garden. As he crossed the great market the snow increased, "
      "growing blinding and bewildering as the afternoon began to darken. The snow-flakes tormented him like a swarm of silver bees. "
      "Getting into his eyes and beard, they added their unremitting futility to his already irritated nerves; and by the time that he had come at a swinging pace to the beginning of Fleet Street, "
      "he lost patience, and finding a Sunday teashop, turned into it to take shelter.",
      FUNCTION.format(start="The snow-flakes tormented"),
      "It uses a comparison to show how the snow adds to Syme's irritation before he takes shelter.",
      "It explains why the market at Covent Garden is closed on Sunday afternoons in winter.|unsup",
      "It shows that Syme enjoys walking through the city when the weather is at its worst.|opp",
      "It introduces a danger that forces Syme to change the direction of his walk across the snowy city.|ovr",
      "Comparing the flakes to 'a swarm of silver bees' that 'tormented him' leads into his lost patience and the teashop.")
    L(6, "thursday", "novel", "Several men are fleeing by car when a bomb explodes and shots are fired at them.",
      "Almost at the same second as the puff of white cloud went up from this atrocious explosion a long puff of white cloud went up also from the cigarette of the cynical Ratcliffe. "
      "Like all the rest he turned a little pale, but he smiled. Dr. Bull, at whom the bullets had been fired, just missing his scalp, "
      "stood quite still in the middle of the road without a sign of fear, and then turned very slowly and crawled back to the car, and climbed in with two holes through his hat.",
      PURPOSE,
      "To show two characters responding to sudden danger with remarkable calm.",
      "To explain who set off the explosion and why the men were attacked.|unsup",
      "To show that Ratcliffe is more frightened than he wants the others to know.|ovr",
      "To describe the damage that the explosion did to the car and the road.|det",
      "Ratcliffe smiles and smokes, and Bull stands 'without a sign of fear' with bullet holes in his hat.")
    return e.items


def informational() -> list[dict]:
    e = Entries("RW-CAS-02", "RW-CAS2", 5303, start=220)

    def I(d, stim, stem, ok, w1, w2, w3, expl):
        e.add(d, stem, ok, [_w(w) for w in (w1, w2, w3)], expl, stimulus=stim)

    I(3, "Every autumn, the town of Brenna holds a festival for its apple growers. Stalls sell cider, pies and dozens of apple varieties. "
         "This year, organizers added a new event: a contest in which children name apple varieties by taste alone. "
         "More than two hundred children signed up, and the contest is likely to return next year.",
      PURPOSE,
      "To describe a new event at a town festival and how popular it was.",
      "To explain how apple growers in Brenna choose which varieties to plant.|unsup",
      "To argue that children know more about apples than adults do.|ovr",
      "To list the foods that are sold at the stalls of the Brenna festival.|det",
      "Most of the text is about the new tasting contest and its large turnout.")
    I(4, "Many people assume that deserts are silent places. Yet sound recordist Leo Varela, who has spent ten years recording in the Atacama, "
         "has captured the hum of wind over salt flats, the ticking of rocks cooling at night and the calls of birds that most visitors never notice. "
         "His recordings suggest that deserts are quiet only to those who do not listen closely.",
      STRUCTURE,
      "It states a common belief, presents a person's work that challenges it, and then gives a conclusion drawn from that work.",
      "It describes a person's work, explains how the work was paid for, and then lists the places it was shown.|unsup",
      "It states a common belief, gives evidence that supports it, and then raises a question for further study.|rev",
      "It compares two deserts, explains why one is quieter, and then describes the animals living in each.|unsup",
      "Belief ('deserts are silent'), challenge (Varela's recordings) and conclusion ('quiet only to those who do not listen').")
    I(5, "In the 1930s, engineers building dams in the Pellow Valley expected the river's fish to disappear. Some species did. "
         "But the brown sucker, a fish few people had studied, began spawning in the cold water released from the bottom of the dams. "
         "Today it is more common in the valley than it was before the dams were built.",
      FUNCTION.format(start="But the brown sucker"),
      "It introduces an exception to the expectation described at the start of the text.",
      "It gives an example of one of the species that disappeared after the dams were built.|opp",
      "It explains why engineers in the 1930s expected the river's fish to disappear.|rev",
      "It describes how scientists first discovered the brown sucker in the valley.|unsup",
      "Engineers expected fish to vanish; 'But' introduces a fish that did the opposite.")
    I(4, "Community gardens are often praised for supplying fresh vegetables. A survey of gardeners in the city of Marlow, however, found that only a third "
         "named food as their main reason for joining. Far more said they joined to meet neighbors or to spend time outdoors after work.",
      PURPOSE,
      "To report a finding about why people join community gardens that differs from a common view.",
      "To argue that community gardens should stop growing vegetables and grow flowers and herbs instead.|ovr",
      "To explain how the city of Marlow chose the locations of its community gardens.|unsup",
      "To show that most gardeners in Marlow join gardens mainly to grow their own food.|opp",
      "The text contrasts the usual praise (food) with the survey's finding (meeting people, time outdoors).")
    I(6, "Most bees live alone, not in hives. The female blue mason bee, for instance, builds a nest in a hollow stem, stocks each cell with pollen, lays one egg in each cell, and then leaves. "
         "She never meets her young. Because such bees do not defend a hive, they rarely sting, which makes them useful to farmers who want pollinators "
         "that workers can handle safely.",
      FUNCTION.format(start="The female blue mason bee"),
      "It gives an example that illustrates the general statement made in the first sentence.",
      "It describes an exception to the general statement made in the first sentence.|rev",
      "It explains why farmers prefer blue mason bees to honeybees for pollinating most of their crops.|ovr",
      "It introduces a claim about stinging that the rest of the text then disputes.|unsup",
      "'For instance' signals an example of a bee that lives alone.")
    I(5, "The painter Dalia Ortiz is best known for her large city scenes. Less well known are the hundreds of small sketches she made on bus rides between her home and studio. "
         "A new exhibition places these sketches beside the finished paintings, and visitors can see that many crowded street corners in the paintings "
         "began as quick drawings of passengers glimpsed through a bus window.",
      PURPOSE,
      "To point out a link between a painter's lesser-known sketches and her famous paintings.",
      "To argue that Ortiz's small sketches are more skillful and original than her famous paintings.|ovr",
      "To describe the route of the bus that Ortiz took between her home and studio.|det",
      "To explain why Ortiz stopped making large city scenes late in her career.|unsup",
      "The exhibition shows that street corners in the paintings 'began as quick drawings' from the bus.")
    I(6, "When the Hallam Library began lending tools such as drills and ladders, some council members predicted that few people would use the service. "
         "In its first year, the library lent more than 4,000 tools. Librarians say many borrowers had never visited the library before, "
         "and a third of them have since borrowed books as well.",
      FUNCTION.format(start="Librarians say many"),
      "It adds a further benefit of the program beyond the number of tools that were lent.",
      "It supports the council members' prediction that few people would use the service.|opp",
      "It explains which tools were the most popular among the library's borrowers.|unsup",
      "It describes how the library paid for the drills, ladders and other tools it lends to the public.|irr",
      "The tool count already answers the prediction; this sentence adds that new visitors also began borrowing books.")
    I(5, "For decades, biologists believed that the wood frog survived freezing winters by burrowing deep below the frost line. "
         "Then researchers found frogs just under the leaf litter, frozen solid, with no heartbeat. When the ground thawed, the frogs revived within hours. "
         "The frogs, it turns out, protect their cells with sugar that their livers release as ice forms.",
      STRUCTURE,
      "It presents an old explanation, describes an observation that contradicts it, and then gives the explanation now accepted.",
      "It presents a theory, describes an experiment that confirmed it, and then suggests how the theory could be tested further.|rev",
      "It describes a frog's habitat, compares it with the habitats of other frogs, and then explains why it changes.|unsup",
      "It describes a problem that frogs face in winter and then lists several ways that different frogs solve it.|scope",
      "Old belief (burrowing), surprising find (frozen frogs that revive), current explanation (sugar).")
    I(4, "Some critics dismiss the novelist Amir Sabet's books as simple adventure stories. That reading misses a great deal. Beneath the chases and escapes, "
         "each novel asks what a person owes to a family that has treated him badly, a question Sabet returns to in every book.",
      PURPOSE,
      "To argue that Sabet's novels have a serious theme that some critics overlook.",
      "To summarize the plot of Sabet's most popular adventure novel.|det",
      "To agree with critics that Sabet's novels are simple adventure stories.|opp",
      "To explain why Sabet chose to write about families in his first novel and returned to them later.|unsup",
      "The author rejects the 'simple adventure stories' view and names a deeper question in every book.")
    I(7, "Economists have long noted that cities with more parks tend to have higher home prices. It is tempting to conclude that parks raise prices. "
         "But wealthier cities can afford both more parks and more expensive homes. A study that tracked prices on single streets before and after a new park opened "
         "found a rise of about 4 percent, far smaller than the gap between park-rich and park-poor cities.",
      STRUCTURE,
      "It notes a pattern, warns against a simple explanation of it, and then reports a more careful test that finds a smaller effect.",
      "It notes a pattern, explains it with a simple cause, and then reports a study that confirms the full size of that cause.|rev",
      "It describes a study of new parks and then argues that cities should spend more money on building parks.|unsup",
      "It compares park-rich and park-poor cities and then explains how parks are paid for in each kind of city.|det",
      "Pattern (parks and prices), caution (wealth explains both), then a street-level study showing a modest effect.")
    I(5, "The Inuit kayak was designed for hunting in cold, rough water. Its narrow frame let it slip quickly through waves, and its sealskin cover kept water out. "
         "Hunters were often fitted for their kayaks as people are fitted for clothing, with the boat's width matched to the paddler's hips. "
         "Modern sea kayaks, made of plastic and fiberglass, still follow many of these principles.",
      FUNCTION.format(start="Hunters were often fitted"),
      "It describes how closely each kayak was shaped to the person who used it.",
      "It explains why sealskin was the best material for covering a kayak.|det",
      "It shows that modern kayaks are built differently from the kayaks of the past.|opp",
      "It suggests that hunters often shared their kayaks with other members of the group.|unsup",
      "Matching the boat's width to the paddler 'as people are fitted for clothing' shows a close personal fit.")
    I(6, "In 1910, the town of Selby passed a rule requiring every new building on Main Street to have a covered sidewalk. "
         "The rule was meant to shelter shoppers from rain. A century later, the covered walkways are what visitors photograph most, "
         "and the town has made them the center of its efforts to attract tourists.",
      PURPOSE,
      "To show how a rule made for a practical reason later gave a town an unexpected attraction.",
      "To explain why it rains more often in Selby than in other towns in the region.|unsup",
      "To argue that every town should require covered sidewalks on its main street to help shoppers.|ovr",
      "To describe the shops that opened on Main Street after the rule was passed.|irr",
      "Built to keep shoppers dry, the walkways now draw tourists: a practical rule with a later, different value.")
    I(4, "Spider silk is stronger, weight for weight, than steel. Yet farming spiders for silk has never worked, because spiders kept together eat one another. "
         "Researchers have instead placed the genes for silk proteins into bacteria, which can be grown in large tanks. "
         "The silk the bacteria make is not yet as strong as a spider's, but it is improving.",
      STRUCTURE,
      "It describes a useful material, explains why it is hard to obtain, and then describes a different way of producing it.",
      "It describes a useful material, explains how it is used, and then lists its drawbacks compared with steel.|unsup",
      "It describes a failed experiment, explains why it failed, and then argues that the research should stop.|opp",
      "It compares two materials and then explains why steel remains the better choice for building.|rev",
      "Valuable silk, the cannibal-spider problem, then the bacteria approach.")
    I(7, "Historians once described the Lark Mill strike of 1902 as a sudden outburst over a cut in wages. Letters kept by the workers' families tell a fuller story. "
         "They show that the workers had met in secret for two years, collected money for a strike fund, and chosen the date of the strike months in advance. "
         "The wage cut, in this light, looks less like the cause of the strike than the moment the workers had been waiting for.",
      FUNCTION.format(start="The wage cut, in this light"),
      "It recasts the supposed cause of the strike in light of the evidence just described.",
      "It repeats the historians' view that the strike was a sudden outburst over wages.|opp",
      "It introduces the letters as a new source that historians had not yet examined.|det",
      "It suggests that the workers would not have gone on strike if wages had not been cut.|rev",
      "After the letters show years of planning, the wage cut is recast as the occasion, not the cause.")
    I(3, "Hummingbirds beat their wings up to 80 times a second. To power this, they must eat often, visiting hundreds of flowers a day. "
         "At night, when they cannot feed, many hummingbirds enter a deep, sleep-like state in which their body temperature drops sharply, saving energy until morning.",
      PURPOSE,
      "To explain how hummingbirds meet their high energy needs by day and by night.",
      "To compare the wing speed of hummingbirds with the wing speed of other small birds.|unsup",
      "To argue that hummingbirds are the most important pollinators of flowers.|ovr",
      "To describe the colors and shapes of the flowers that hummingbirds visit.|irr",
      "Frequent feeding by day and an energy-saving state at night are both ways of meeting energy needs.")
    I(5, "Architect Sven Aalto designs schools without long corridors. Instead, classrooms open onto a shared central hall where students eat, read and work in groups. "
         "Aalto argues that corridors exist only to move people and waste space that could be used for learning. "
         "Teachers in his schools report that students now linger in the hall between lessons rather than rushing through it.",
      FUNCTION.format(start="Aalto argues that"),
      "It gives the reasoning behind the design choice described in the previous sentences.",
      "It describes an objection that teachers raised to the design of Aalto's schools.|unsup",
      "It explains how Aalto's schools are heated during the winter months.|irr",
      "It reports evidence that Aalto's design has changed how students behave between lessons.|det",
      "The first sentences describe the design; this one explains why Aalto chose it. The teachers' report comes after.")
    I(6, "Many people believe that left-handedness is rare because schools once forced children to write with their right hands. "
         "Records support part of this view: the share of adults who write with the left hand rose from about 3 percent to about 11 percent in the twentieth century "
         "as the practice ended. But the share has stayed near 11 percent ever since, suggesting that some limit, perhaps biological, keeps it from rising further.",
      PURPOSE,
      "To accept part of a common explanation while suggesting that it does not account for everything.",
      "To reject completely the idea that schools once affected how many people wrote with the left hand.|opp",
      "To argue that schools should encourage more children to write with their left hands.|unsup",
      "To show that left-handed people were less common in the twentieth century than before.|rev",
      "'Records support part of this view' and then 'But' raises a limit that schools cannot explain.")
    I(4, "In the village of Tulla, a single baker supplied bread to every household for forty years. When she retired in 2019, no one replaced her. "
         "Within months, three residents had started baking at home and selling loaves from their front doors, and today Tulla has more kinds of bread than ever.",
      STRUCTURE,
      "It describes a long-standing situation, a change to it, and the unexpected result that followed.",
      "It describes a problem, explains several causes of it, and then argues for a solution.|unsup",
      "It compares two bakers and explains why residents preferred one of them.|unsup",
      "It describes a village's history and then predicts how the village will change in the coming decades.|rev",
      "One baker for forty years, her retirement, then more variety than before.")
    I(7, "A common view holds that early printers simply copied the look of handwritten books. Close study of the first printed Bibles supports this only in part. "
         "Printers did imitate scribes' letter shapes, but they also quietly dropped many of the abbreviations that scribes had used to save space, "
         "because cutting a separate metal letter for each abbreviation cost more than setting the full word.",
      FUNCTION.format(start="Printers did imitate"),
      "It identifies both what the common view gets right and what it misses.",
      "It provides further evidence that printers copied handwritten books in every respect.|ovr",
      "It explains why scribes used abbreviations when copying books by hand.|det",
      "It argues that printed Bibles were cheaper to make than handwritten ones.|unsup",
      "The sentence grants the imitation of letter shapes ('did imitate') and then names a departure (dropped abbreviations).")
    I(5, "Some scientists study rain forests from the ground; Teresa Vale studies them from above. Using a crane that lifts her 40 meters into the canopy, "
         "she has counted insects, measured leaves and watched birds that never come down to the forest floor. "
         "Her work has shown that many species once thought rare are simply living out of sight, high in the trees.",
      PURPOSE,
      "To describe a scientist's unusual method and what it has revealed.",
      "To explain how cranes are built and moved into rain forests.|det",
      "To argue that studying rain forests from the ground is no longer useful.|ovr",
      "To list the birds that never come down to the rain forest floor.|det",
      "The text explains Vale's canopy method and its finding about 'rare' species.")
    I(6, "The Dunmore Bridge, finished in 1888, was the longest of its kind in the world. Its designer, Ada Kiel, chose an iron lattice instead of solid beams, "
         "which made the bridge lighter and cheaper. Critics feared that the open lattice would be too weak in high winds. "
         "In 130 years, it has never closed because of wind, and it still carries trains every day.",
      FUNCTION.format(start="In 130 years"),
      "It answers the concern raised in the previous sentence with the bridge's record.",
      "It supports the critics' fear that the lattice would be too weak in high winds.|opp",
      "It explains why Kiel chose an iron lattice instead of solid beams.|det",
      "It suggests that the bridge will need to be rebuilt or closed in the near future.|unsup",
      "Critics feared wind; the bridge has never closed because of wind.")
    I(5, "Most maps put north at the top, but this is a habit, not a rule. Medieval European maps often placed east at the top, toward the rising sun, "
         "and some early Arab maps placed south at the top. The north-up habit spread with the compass and with printed maps from northern Europe.",
      PURPOSE,
      "To show that placing north at the top of maps is a custom with a history, not a necessity.",
      "To argue that maps would be easier to read if east were placed at the top.|unsup",
      "To explain how the compass was invented in northern Europe.|unsup",
      "To show that medieval mapmakers were less skilled than the printers and mapmakers who came after them.|ovr",
      "'A habit, not a rule', followed by other traditions and how north-up spread.")
    I(6, "When the city of Rova replaced its streetlights with brighter LED lamps, officials expected fewer accidents at night. "
         "Accidents did fall on main roads. On narrow side streets, however, they rose slightly, and researchers found that drivers on well-lit side streets drove faster. "
         "The city now dims the lamps on side streets after midnight.",
      STRUCTURE,
      "It states an expected result, reports that the result held in one setting but not another, and describes the city's response.",
      "It states an expected result, reports that the result held everywhere, and describes plans to expand the program.|rev",
      "It describes a problem with streetlights and then compares the cost of different kinds of lamps.|unsup",
      "It reports a rise in accidents and then argues that the city should remove the new lamps.|ovr",
      "Expectation, mixed result (main roads versus side streets), then the dimming response.")
    I(4, "Before refrigerators, many households in Ladrin kept food cool in a 'pot-in-pot': a clay pot set inside a larger one, with wet sand between them. "
         "As water evaporates from the outer pot, it carries heat away, keeping the inner pot several degrees cooler than the air. "
         "Aid groups now share the design in hot regions where electricity is scarce.",
      FUNCTION.format(start="As water evaporates"),
      "It explains how the device described in the previous sentence works.",
      "It describes where the clay for the pots was found and how it was shaped.|unsup",
      "It explains why refrigerators replaced the pot-in-pot in most households.|unsup",
      "It describes how aid groups share the design in hot regions today.|det",
      "The first sentence describes the device; this one explains the evaporative cooling.")
    I(7, "Biographers of the inventor Hugo Lenz often quote his remark that he 'never once followed a plan.' His notebooks complicate the picture. "
         "They are filled with schedules, lists of experiments to try in order, and dated checkmarks beside each completed step. "
         "Lenz's remark may say more about how he wished to be seen than about how he actually worked.",
      PURPOSE,
      "To use a source to question how far a famous remark about an inventor can be trusted.",
      "To praise Lenz for working without plans and trusting his instincts.|opp",
      "To describe the experiments that Lenz carried out in the order he listed them.|det",
      "To argue that biographers should never quote what their subjects said about themselves.|ovr",
      "The notebooks show careful planning, so the remark is treated as self-image rather than fact.")
    I(5, "Snow leopards are hard to count because they are pale, shy and active mostly at dawn and dusk. Researchers in the Altai Mountains now count them using droppings. "
         "DNA from each sample identifies a single animal, so a team can tell how many leopards live in an area without ever seeing one.",
      STRUCTURE,
      "It explains why a task is difficult and then describes a method that overcomes the difficulty.",
      "It describes a method and then explains why researchers have stopped using it.|opp",
      "It describes the habits of snow leopards and then compares them with those of other big cats of Asia.|unsup",
      "It argues that snow leopards are in danger and then proposes ways to protect them.|unsup",
      "Why counting is hard, then how DNA from droppings solves it.")
    I(6, "Critics often call the composer Nadia Ferro's early string quartets 'unfinished' because they end abruptly, without the usual return to the opening theme. "
         "Ferro's letters suggest otherwise. In them she describes the sudden endings as deliberate, meant to leave listeners 'standing at an open door.' "
         "Read this way, the endings are not a sign of haste but a choice that Ferro made again and again.",
      PURPOSE,
      "To challenge a common judgment of a composer's works by citing the composer's own account of them.",
      "To agree with critics that Ferro's early quartets were written in haste and left incomplete by mistake.|opp",
      "To describe the opening themes of Ferro's early quartets and how listeners have responded to them.|det",
      "To argue that all string quartets should end without returning to their opening themes.|ovr",
      "Critics call the quartets 'unfinished'; her letters show the endings were deliberate.")
    return e.items
