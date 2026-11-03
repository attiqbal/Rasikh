"""Top-up batch 2 for Cross-text connections (RW-CAS-03), written 2026-11-02 after the bank coverage audit.

Paired texts of about 60 to 90 words each, closer to the official length than the earliest items. Invented people,
places and studies. Stems: how Text 2's author would respond, relationship between the texts, a view both would
share, and how Text 2's information bears on Text 1's claim. All drafts; they need an independent blind solve and
human review.
"""
from rw_build import Entries

RESPOND = "Based on the texts, how would the author of Text 2 most likely respond to the claim made by the author of Text 1?"
RESPOND_TO = "Based on the texts, how would the author of Text 2 most likely respond to {what} in Text 1?"
RELATION = "Which choice best describes the relationship between the two texts?"
SHARED = "Based on the texts, which choice describes a view that both authors would most likely share?"
BEARS = "Based on the texts, which choice best describes how the information in Text 2 relates to the claim in Text 1?"


def _w(s: str) -> tuple[str, str]:
    text, code = s.rsplit("|", 1)
    return text, code


def build() -> list[dict]:
    e = Entries("RW-CAS-03", "RW-CAS3", 5501, start=200)

    def X(d, t1, t2, stem, ok, w1, w2, w3, expl):
        e.add(d, stem, ok, [_w(w) for w in (w1, w2, w3)], expl, stimulus=f"Text 1\n{t1}\n\nText 2\n{t2}")

    X(4, "Many people assume that the four-day school week, adopted by some rural districts, harms learning. But a study of districts in the state of Orrin found "
         "that test scores in four-day districts were no lower than in five-day districts. The shorter week, it seems, does no academic harm and saves districts money on buses and heating.",
      "Researcher Ana Pires examined the same Orrin districts more closely. She found that scores held steady for students from families who could pay for programs on the fifth day, "
         "but fell for students whose families could not. An average that stays flat, she warns, can hide a loss for the students with the fewest options.",
      RESPOND,
      "By arguing that the overall average conceals harm to some students, so the claim that the shorter week does no harm is too broad.",
      "By agreeing that the four-day week does no academic harm, since the average scores in the two kinds of districts were the same.|opp",
      "By arguing that the four-day week does not actually save districts money, because many families pay for programs on the fifth day.|unsup",
      "By suggesting that the Orrin study measured test scores incorrectly, since it looked at districts rather than at single schools.|unsup",
      "Pires accepts the flat average but shows it hides a drop for poorer students, so 'no academic harm' overstates the case.")
    X(5, "For years, scholars believed that the medieval town of Vellan was abandoned suddenly after a flood in 1342. Flood deposits cover the lower town, "
         "and no coins dated after 1342 have been found there. The flood, in this account, ended life in Vellan almost overnight.",
      "Excavations in Vellan's upper town, above the flood line, tell a slower story. Houses there were rebuilt and repaired until about 1400, and pottery shows that trade with "
         "nearby villages continued for decades. The flood clearly damaged the lower town, but residents seem to have moved uphill rather than leaving.",
      RESPOND_TO.format(what="the account of Vellan's abandonment"),
      "By granting the flood damage but arguing that people kept living in Vellan for decades afterward.",
      "By arguing that no flood ever reached Vellan, since the upper town shows no sign of flood damage at all.|opp",
      "By agreeing that Vellan was abandoned almost overnight, since trade with nearby villages ended in 1342.|rev",
      "By suggesting that the coins found in the lower town were dated incorrectly by the scholars who studied them.|unsup",
      "Text 2 accepts the flood damage but uses the upper town to show residents stayed until about 1400.")
    X(5, "Hiring managers often say that a candidate's grades are the best sign of how well that person will do on the job. Grades, the argument goes, measure both "
         "ability and effort, and they are easy to compare across schools.",
      "A study of 4,000 workers at the Calder Group found that college grades predicted job ratings in a worker's first year, but not after the third year. "
         "By then, ratings were better predicted by how often workers asked colleagues for feedback. Grades, the authors conclude, tell an employer less over time.",
      BEARS,
      "It qualifies the claim by showing that grades predict performance at first but lose their value after a few years.",
      "It supports the claim by showing that grades predict how well workers are rated throughout their careers at the company.|opp",
      "It contradicts the claim by showing that grades never predicted how well workers were rated, even in their first year.|ovr",
      "It is unrelated to the claim, since it describes how often workers ask colleagues for feedback rather than their grades.|irr",
      "Grades predict first-year ratings (partial support) but not later ones (a limit).")
    X(4, "The painter Ilse Brandt is usually described as a loner who worked in isolation in her mountain studio. Her landscapes, with their empty valleys and single trees, "
         "seem to confirm this picture of an artist who wanted nothing to do with other people.",
      "Brandt's letters, published last year, show a different side. She wrote weekly to a circle of six painters, sent them sketches for comment, and changed several paintings "
         "after their advice. The empty landscapes, it turns out, were shaped by a lively conversation.",
      RELATION,
      "Text 2 uses new evidence to challenge the picture of Brandt presented in Text 1.",
      "Text 2 gives further examples that support the picture of Brandt presented in Text 1.|opp",
      "Text 2 describes the subjects of Brandt's paintings in more detail than Text 1 does.|det",
      "Text 2 explains why Brandt moved to her mountain studio, which Text 1 does not mention.|unsup",
      "Letters showing a circle of painters and their advice challenge the 'loner' picture.")
    X(6, "Supporters of rooftop solar panels argue that every home that installs them reduces a city's carbon emissions. Each panel, after all, produces electricity "
         "that would otherwise come from the city's coal and gas plants.",
      "In the city of Marrow, most electricity at midday already comes from a large solar farm, and on sunny afternoons the grid has more solar power than it can use. "
         "Engineers there found that new rooftop panels mostly displaced power from the solar farm, not from fossil fuel plants. Where and when panels produce power, they note, decides what they replace.",
      RESPOND,
      "By arguing that rooftop panels do not always reduce emissions, because in some places they replace power that is already clean.",
      "By agreeing that each rooftop panel reduces emissions, since every panel produces electricity during the sunny middle of the day.|opp",
      "By arguing that rooftop panels increase emissions, since engineers in Marrow had to burn more gas to balance the grid.|unsup",
      "By suggesting that large solar farms are less efficient than rooftop panels at producing electricity on sunny afternoons.|unsup",
      "In Marrow, new rooftop power displaced solar-farm power, so 'every home reduces emissions' does not hold everywhere.")
    X(5, "Some linguists argue that children learn new words mainly through direct teaching: a parent points at a dog and says 'dog.' On this view, "
         "children who hear more labeled objects will learn words fastest.",
      "Psychologist Kemi Adeyemi recorded families at home for six months. Most new words that toddlers learned were never pointed out to them; they appeared in "
         "ordinary conversation between adults. Children who simply overheard more talk learned words fastest, Adeyemi found, whether or not anyone labeled objects for them.",
      RESPOND_TO.format(what="the view of word learning described"),
      "By arguing that overheard conversation, not direct labeling, explains most of the words that toddlers learn.",
      "By agreeing that direct labeling explains most word learning, since children who heard more labels learned fastest.|opp",
      "By arguing that toddlers learn very few words before the age of two, whatever their parents do.|unsup",
      "By suggesting that the linguists studied too few families to reach any conclusion about word learning.|unsup",
      "Adeyemi found most new words came from overheard talk, contradicting the 'direct teaching' view.")
    X(3, "City parks need more benches. Older residents often avoid parks without places to rest, and benches make paths more welcoming to everyone. "
         "Adding a bench every 100 meters along main paths would cost little and bring more people outdoors.",
      "When the town of Ellery added benches along its river path, visits by residents over 65 doubled within a year. Park staff also reported that families stayed longer. "
         "Small changes in seating, the town's report concludes, can have a large effect on who uses a park.",
      RELATION,
      "Text 2 describes a result that supports the proposal made in Text 1.",
      "Text 2 describes a result that argues against the proposal made in Text 1.|opp",
      "Text 2 explains how much the benches in Text 1's proposal would cost.|unsup",
      "Text 2 suggests a different way to bring older residents into parks.|unsup",
      "Ellery's results (doubled visits by older residents) support adding benches.")
    X(6, "The historian Lena Varga argues that the 1888 railway strike in Corran failed because the workers were poorly organized. Without a clear leader, "
         "she writes, the strikers could not agree on demands, and the company exploited their divisions.",
      "Company records tell another story. They show that the railway hired 600 replacement workers from three nearby cities within a week of the strike's start, "
         "paying them double wages. Even a perfectly united union, historian Paul Okafor notes, would have struggled against an employer willing to spend so much to break it.",
      RESPOND_TO.format(what="Varga's explanation"),
      "By suggesting that the company's actions might have defeated even a well-organized strike.",
      "By agreeing that the strike failed mainly because the workers were divided and could not agree on their demands.|opp",
      "By arguing that the strike succeeded, since the company had to pay its replacement workers double wages.|rev",
      "By suggesting that the company records were written after the strike to make the workers look disorganized.|unsup",
      "Okafor points to the company's mass hiring at double pay, implying organization may not have mattered.")
    X(4, "Coral reefs worldwide are declining as oceans warm, and many scientists fear that reefs cannot adapt quickly enough. Most corals grow slowly, "
         "and a single severe heat wave can kill large parts of a reef.",
      "On the reefs around the island of Tavu, marine biologist Rosa Lin found corals that survived three heat waves in ten years. These corals carry algae that tolerate heat, "
         "and young corals nearby are picking up the same algae. Lin cautions that Tavu is one site, but it shows that some reefs may adapt faster than expected.",
      SHARED,
      "Warming oceans pose a serious threat to coral reefs.",
      "Most coral reefs will adapt quickly to warming oceans.|ovr",
      "Heat-tolerant algae have no effect on the survival of corals.|opp",
      "The reefs around Tavu are the healthiest reefs in the world.|ovr",
      "Text 1 states the threat; Text 2 studies survival of heat waves and calls Tavu one hopeful site, so both treat warming as a threat.")
    X(5, "Architect Ivo Brandt argues that tall glass towers waste energy. Glass lets in heat in summer and loses it in winter, so glass buildings need large heating and "
         "cooling systems. Cities that care about energy, he says, should limit glass in new buildings.",
      "Engineer Sela Moreno studied glass towers built after 2015. Those with double-layered glass and outside shades used about as much energy as buildings with ordinary walls. "
         "The problem, Moreno argues, is not glass itself but cheap glass used without shading.",
      RESPOND_TO.format(what="Brandt's proposal"),
      "By arguing that limiting glass is unnecessary if buildings use better glass and shading.",
      "By agreeing that cities should limit glass, since all glass towers use more energy than other buildings.|opp",
      "By arguing that glass towers lose less heat in winter than buildings with ordinary walls.|ovr",
      "By suggesting that cities should build fewer tall buildings of any kind to save energy.|unsup",
      "Moreno locates the problem in cheap, unshaded glass, which undercuts a blanket limit.")
    X(7, "Many economists hold that raising a city's minimum wage reduces the number of jobs for young workers, since employers respond to higher costs by hiring fewer people. "
         "This effect, they argue, falls hardest on teenagers looking for their first job.",
      "When the city of Pellam raised its minimum wage by 15 percent, economists compared teen employment there with a neighboring city that did not. "
         "Teen employment in Pellam fell by about 1 percent, a change smaller than the usual year-to-year variation. Hours per worker, however, fell by nearly 6 percent.",
      BEARS,
      "It complicates the claim by suggesting the effect appears in fewer hours rather than fewer jobs.",
      "It strongly supports the claim, since teen employment in Pellam fell sharply after the minimum wage rose.|ovr",
      "It disproves the claim, since teen workers in Pellam ended up working more hours than before the raise.|opp",
      "It is unrelated to the claim, since it compares two cities rather than studying the workers in one city.|irr",
      "Jobs barely changed, but hours fell: the cost shows up differently than Text 1 predicts.")
    X(4, "Dictionaries should record how people actually use words, not tell them how they ought to use them. When most speakers use 'literally' to add emphasis, "
         "a dictionary that ignores this use fails its readers.",
      "A dictionary is consulted by students, translators and writers who need guidance, not just a record. If a dictionary lists every popular use without comment, "
         "readers lose the information that some uses are still widely considered errors in formal writing. Good dictionaries record usage and mark it.",
      RESPOND,
      "By agreeing that dictionaries should record common uses but adding that they should mark disputed ones.",
      "By arguing that dictionaries should never include popular uses of words such as 'literally' that differ from the original meaning.|ovr",
      "By agreeing completely that a dictionary's only job is to record how people actually use words, without any comment at all.|opp",
      "By suggesting that students and translators should rely less on dictionaries and more on the advice of their teachers.|unsup",
      "Text 2 accepts recording ('record usage') but adds marking ('and mark it').")
    X(6, "Many birdwatchers believe that feeding garden birds in winter helps them survive cold weather. Feeders provide energy when natural food is scarce, "
         "and studies show that fed birds are more likely to live until spring.",
      "Ecologist Hugo Lenz studied blue tits in Darnholm. Fed birds did survive the winter at higher rates. But in spring, the chicks of fed birds were smaller and fewer survived, "
         "perhaps because the parents had grown used to feeder food that was poor for raising young. Feeding, Lenz suggests, has costs that appear only later.",
      RESPOND,
      "By granting that feeding aids winter survival but arguing it may harm the birds' young.",
      "By arguing that fed birds are less likely than unfed birds to survive the winter months in Darnholm.|opp",
      "By agreeing that feeding garden birds in winter benefits them, with no costs appearing at any time of year.|opp",
      "By suggesting that birdwatchers should feed birds only in spring, when chicks need the most energy.|unsup",
      "Lenz confirms better winter survival but reports smaller chicks with lower survival in spring.")
    X(5, "Critics often praise the novelist Dara Quell for her realistic dialogue, which seems copied from everyday speech. Her characters interrupt, repeat themselves "
         "and trail off, just as real people do.",
      "Quell's manuscripts reveal how hard she worked to sound unplanned. Drafts show her rewriting single exchanges a dozen times, adding pauses and false starts that were "
         "not in the first version. The everyday sound of her dialogue, it seems, is carefully built.",
      RELATION,
      "Text 2 shows that the quality praised in Text 1 comes from careful revision.",
      "Text 2 argues that the dialogue praised in Text 1 is not realistic and should not be admired.|opp",
      "Text 2 lists the novels in which Quell's dialogue is most realistic, as described in Text 1.|unsup",
      "Text 2 suggests that Quell based her characters on real people she overheard speaking.|rev",
      "The manuscripts show the 'copied' sound was built through many revisions.")
    X(3, "Cities should paint bike lanes bright green. Colored lanes are easier for drivers to see, and studies in several cities found fewer crashes between cars and bikes "
         "after lanes were painted.",
      "In Ostra, green paint reduced crashes on most streets. At busy intersections, however, crashes stayed the same until the city added raised curbs between cars and bikes. "
         "Paint helps, the city's traffic office concluded, but at the most dangerous spots it is not enough.",
      RESPOND,
      "By agreeing that green paint helps but noting that some places need stronger protection.",
      "By arguing that green paint increases crashes between cars and bikes at intersections.|opp",
      "By agreeing that green paint alone makes every street safe for people riding bikes.|ovr",
      "By suggesting that cities should stop building bike lanes on busy streets.|unsup",
      "Paint reduced crashes on most streets but not at busy intersections.")
    X(6, "Archaeologist Tomas Reyes argues that the large stone platforms at Kula were built for religious ceremonies. Their careful construction and their alignment with the "
         "rising sun, he says, show that they were sacred places, not everyday spaces.",
      "Excavations at Kula have uncovered grinding stones, cooking hearths and thousands of animal bones on the platforms. Archaeologist Mei Sato notes that sacred sites "
         "elsewhere in the region rarely show such signs of daily food preparation. The platforms, she suggests, may have served many purposes, ceremonial among them.",
      RESPOND_TO.format(what="Reyes's conclusion"),
      "By suggesting that the platforms were probably used for daily activities as well as for ceremonies.",
      "By agreeing that the platforms were used only for religious ceremonies and never for ordinary activities.|opp",
      "By arguing that the platforms were not aligned with the rising sun, as Reyes had claimed in his work.|unsup",
      "By suggesting that the grinding stones and hearths were brought to the platforms long after they were built.|unsup",
      "Sato cites food-preparation evidence and proposes multiple uses, 'ceremonial among them'.")
    X(4, "Reading on screens, many teachers believe, hurts comprehension. Students skim digital texts and remember less than when they read the same text on paper.",
      "In a study of 900 students, researchers found that students who read on screens did remember less, but only for texts longer than about 1,000 words and only "
         "when they had little time. For short texts, or when students were not rushed, scores on screen and on paper were the same.",
      BEARS,
      "It shows that the claim holds only under certain conditions, such as long texts read in a hurry.",
      "It shows that the claim is false, since students remembered just as much from every text read on screen.|opp",
      "It shows that the claim is true in all cases, since students remembered less whenever they read on screens.|ovr",
      "It shows that teachers misjudge how much time students spend reading texts that are longer than 1,000 words.|unsup",
      "The screen gap appears only for long texts under time pressure.")
    X(7, "Some philosophers argue that we cannot truly know what another animal experiences. Because a bat's senses are so unlike ours, they say, any description of what "
         "it is like to be a bat is guesswork, and science cannot close the gap.",
      "Neuroscientist Asha Patel agrees that we may never feel what a bat feels. But she argues that science can still learn a great deal about a bat's experience: which "
         "sounds it notices, which it ignores, how quickly it reacts. Knowing the structure of an experience, she writes, is real knowledge, even if the feeling itself stays out of reach.",
      RESPOND,
      "By conceding that a bat's feelings may be unknowable while arguing that science can still learn much.",
      "By arguing that science will one day allow people to feel exactly what a bat feels when it hunts in the dark.|opp",
      "By agreeing that any description of a bat's experience is only guesswork that science cannot improve upon.|opp",
      "By suggesting that bats' senses are in fact very similar to human senses, so the problem is easily solved.|unsup",
      "Patel concedes the feeling may stay out of reach but claims science can know its structure.")
    X(5, "The village of Harn should build a new road to the coast. The current road is narrow and winding, and a faster route would bring tourists, "
         "who would spend money in the village's shops and cafés.",
      "When the town of Belmora built a fast road to the coast in 2010, the number of tourists passing through tripled. But spending in town fell: visitors now drove straight "
         "past to the beaches. A road that brings people closer, Belmora's council found, can also take them away faster.",
      RESPOND_TO.format(what="the argument for a new road"),
      "By warning that a faster road may lead visitors to pass through without stopping.",
      "By agreeing that a faster road will raise spending in the village's shops and cafés.|opp",
      "By arguing that the current road to the coast is safer than any new road would be.|unsup",
      "By suggesting that Harn should build hotels before it builds any new road.|unsup",
      "Belmora got more tourists but less spending because they drove past.")
    X(6, "Music teachers have long believed that children should learn to read notes before they learn to play by ear. Reading, they argue, gives students a firm foundation "
         "and keeps them from developing bad habits.",
      "Teacher Mika Sato tried the reverse with 40 beginners: a year of playing by ear first, then reading. After two years, her students read music as well as students taught "
         "the usual way, and they were better at playing with others and at improvising. Order, Sato suggests, may matter less than teachers assume.",
      RESPOND_TO.format(what="the belief about teaching order"),
      "By suggesting that learning by ear first does not prevent good reading skills and may bring other benefits.",
      "By agreeing that students who learn by ear first develop bad habits that later make reading music harder.|opp",
      "By arguing that children should never be taught to read music, since playing by ear is always more useful.|ovr",
      "By suggesting that music teachers should give beginners fewer lessons in their first year of study.|unsup",
      "Her ear-first students read as well and improvised better.")
    X(4, "Fast fashion, with its cheap clothes made to be worn a few times, creates huge amounts of waste. Buying fewer, better-made clothes is the simplest way to reduce it.",
      "Researchers who tracked 500 households found that people who bought more expensive clothes did keep each item longer. But they did not buy fewer items overall; "
         "many simply added the expensive clothes to their usual purchases. Price alone, the researchers conclude, does not reduce how much people buy.",
      RESPOND,
      "By suggesting that better-made clothes alone do not reduce how many clothes people buy.",
      "By agreeing that buying better-made clothes is the simplest way to reduce clothing waste.|opp",
      "By arguing that fast fashion does not create a large amount of waste.|opp",
      "By suggesting that expensive clothes wear out faster than cheap clothes.|rev",
      "Buyers kept expensive items longer but did not buy fewer items overall.")
    X(5, "Historians have often called the inventor Rosa Callan a lone genius who designed the first steam-powered loom by herself in 1821.",
      "Callan's workshop records list eleven assistants, two of whom are credited in her own notes with solving the problem of the loom's thread tension. "
         "Historian Eli Moss argues that Callan was a gifted leader of a team, and that the loom was a shared achievement.",
      RELATION,
      "Text 2 offers evidence that challenges the description of Callan given in Text 1.",
      "Text 2 offers evidence that supports the description of Callan given in Text 1.|opp",
      "Text 2 explains how the loom described in Text 1 was used in factories.|unsup",
      "Text 2 questions whether the loom described in Text 1 was invented in 1821.|unsup",
      "Eleven assistants and credited solutions challenge the 'lone genius' picture.")
    X(6, "Researchers who study sleep often recommend that adults get eight hours a night. Adults who sleep less, studies show, have higher rates of heart disease.",
      "A study of 20,000 adults found that heart disease rates were lowest among those who slept about seven hours, and slightly higher among those who slept eight or more. "
         "The researchers caution that illness can cause people to sleep longer, so long sleep may be a sign of poor health rather than its cause.",
      BEARS,
      "It suggests that eight hours may not be best and that the link to health is not simple.",
      "It confirms that adults who sleep eight hours or more have the lowest rates of heart disease of any group.|opp",
      "It shows that the amount of sleep adults get has no connection to their rates of heart disease.|ovr",
      "It shows that adults who sleep less than seven hours are healthier than adults who sleep more.|unsup",
      "Lowest rates were at seven hours, and long sleep may reflect illness.")
    X(3, "Every school should have a garden. Students who grow vegetables learn science outdoors, eat more healthily and enjoy coming to school.",
      "At Linden School, the new garden was popular at first. But no one was paid to look after it in summer, and by September the beds were full of weeds. "
         "A garden, the principal now says, needs a plan and a caretaker, not just enthusiasm.",
      RESPOND,
      "By agreeing that gardens can help but warning that they need ongoing care.",
      "By arguing that students learn nothing about science from working in a school garden.|opp",
      "By agreeing that every school should build a garden without any further planning.|opp",
      "By suggesting that school gardens should grow flowers instead of vegetables.|unsup",
      "The principal does not reject gardens but says they need 'a plan and a caretaker'.")
    X(7, "Biologists long assumed that the bright colors of poison dart frogs evolved to warn predators. A frog that is easy to see and dangerous to eat, the reasoning goes, "
         "will be avoided by predators that learn to connect its color with a bad experience.",
      "Biologist Clara Ruiz found that in one population of dart frogs, the brightest males were also chosen most often by females, whatever their toxicity. "
         "Bright color, she suggests, may have been shaped by mate choice as well as by predators. The two explanations, Ruiz notes, are not exclusive.",
      RESPOND_TO.format(what="the explanation of the frogs' colors"),
      "By suggesting that the explanation is incomplete, since mate choice may also have played a part.",
      "By arguing that the frogs' colors have nothing to do with predators and are explained only by mate choice.|ovr",
      "By agreeing that predators alone explain the frogs' colors, as the earlier biologists assumed.|opp",
      "By suggesting that poison dart frogs are not actually dangerous for predators to eat.|unsup",
      "Ruiz adds mate choice and says the explanations are 'not exclusive', so she supplements rather than rejects.")
    X(4, "Public libraries are becoming less important. As more books and information move online, fewer people need a building full of printed books.",
      "Visits to the Halden Public Library rose by 20 percent over the past five years. Most visitors came not for books but for free internet access, job-search help, "
         "children's programs and a quiet place to study. Libraries, the head librarian says, are changing what they offer, not disappearing.",
      RESPOND,
      "By arguing that libraries remain important because they offer services beyond printed books.",
      "By agreeing that libraries are less important now that most people find information online.|opp",
      "By arguing that most visitors to libraries still come mainly to borrow printed books.|rev",
      "By suggesting that libraries should stop offering free internet access to visitors.|unsup",
      "Rising visits for non-book services show libraries changing, not fading.")
    X(5, "Critics of homework argue that it does little for young students. In the early grades, they say, homework adds stress for families without improving learning.",
      "A review of 60 studies found that homework had almost no effect on test scores for students under 11, but a clear positive effect for students aged 14 to 18. "
         "The value of homework, the authors conclude, depends a great deal on age.",
      SHARED,
      "Homework is of little benefit to young students.",
      "Homework should be banned for students of all ages.|ovr",
      "Homework improves test scores for students under 11.|opp",
      "Homework causes stress mainly for older students.|unsup",
      "Both texts agree homework does little for young students; Text 2 adds a benefit for older ones.")
    X(6, "Many art historians treat the miniature painter Kian Rostami's late works as signs of declining skill. The figures are looser and the lines less exact than in "
         "his earlier paintings.",
      "Scholar Nadia Karimi points out that Rostami's late works also introduce new subjects, such as laborers and old men, and that his loose lines appear only in figures, "
         "never in the borders, which remain exact. The change, she argues, looks like a deliberate new style, not a loss of control.",
      RESPOND_TO.format(what="the view of Rostami's late works"),
      "By arguing that the looser lines were deliberate, since Rostami stayed precise where he chose.",
      "By agreeing that Rostami's skill declined late in his life, since his borders became looser and less exact.|rev",
      "By arguing that Rostami's late works are less important because they show ordinary subjects such as laborers.|unsup",
      "By suggesting that Rostami's late works were painted by his students rather than by Rostami himself.|unsup",
      "Exact borders alongside loose figures suggest choice, not lost skill.")
    X(4, "Electric scooters, many city officials argue, take cars off the road. Each scooter trip is one less short car trip, and that means less traffic and pollution.",
      "Surveys of scooter riders in three cities found that most scooter trips replaced walking or bus rides. Only about 10 percent replaced a car or taxi trip. "
         "Scooters, the survey's authors conclude, do less to cut car traffic than their supporters say.",
      BEARS,
      "It undermines the claim by showing that few scooter trips replace car trips.",
      "It strengthens the claim by showing that most scooter trips replace car trips.|opp",
      "It is unrelated to the claim, since it describes walking and bus rides.|irr",
      "It shows that scooters cause more pollution than buses.|unsup",
      "Only about 10 percent of trips replaced car trips.")
    X(7, "Economist Lars Holm argues that tourism always benefits a region's economy. Visitors spend money in hotels, restaurants and shops, and that money supports local jobs.",
      "In the mountain region of Tarvo, tourism spending rose sharply over a decade. But most hotels belonged to companies based elsewhere, and many jobs went to seasonal "
         "workers from outside the region. Local incomes barely changed, and housing costs rose. Tourism, economist Ana Vidal writes, benefits a region only if its money stays there.",
      RESPOND_TO.format(what="Holm's argument"),
      "By arguing that tourism helps a region only when the money visitors spend stays in the region.",
      "By agreeing that tourism always benefits a region, since tourism spending in Tarvo rose sharply over the decade she studied.|opp",
      "By arguing that tourism always harms a region, since housing costs in Tarvo rose as the number of visitors went up.|ovr",
      "By suggesting that Tarvo should stop welcoming tourists until it has built enough housing for its seasonal workers.|unsup",
      "Vidal's condition ('only if its money stays there') rejects 'always'.")
    X(5, "Some physicians argue that patients should always be told the full statistics about their illness, including survival rates. Patients, they say, have a right to "
         "complete information.",
      "Physician Hiro Tanaka agrees that patients have a right to information, but he notes that many patients misread statistics, taking an average as a personal prediction. "
         "Doctors, he argues, should share the numbers along with an explanation of what they do and do not mean for one person.",
      RESPOND,
      "By agreeing that patients should have the numbers but adding that doctors should explain them.",
      "By arguing that patients should not be told survival rates because the numbers are often misread.|opp",
      "By agreeing that patients should receive the full statistics with no further explanation from their doctors.|opp",
      "By suggesting that survival rates for most illnesses are not accurate enough to be shared with patients.|unsup",
      "Tanaka shares the right to information but adds interpretation.")
    X(6, "Many people think the honeybee is the most important pollinator of food crops. Farmers rent hives each spring, and honeybees visit a wide range of flowers.",
      "A study of 40 farms on five continents found that wild insects, such as solitary bees, flies and beetles, improved fruit set on crops even where honeybees were abundant. "
         "Adding more honeybee hives did not make up for a lack of wild insects. Wild pollinators, the authors conclude, play a role honeybees cannot fill.",
      BEARS,
      "It challenges the claim by showing that wild insects do work honeybees cannot replace.",
      "It supports the claim by showing that adding honeybee hives makes up for any lack of wild insects.|opp",
      "It is unrelated to the claim, since it discusses flies and beetles rather than bees.|irr",
      "It shows that honeybees visit a narrower range of flowers than wild insects do.|unsup",
      "Wild insects improved fruit set even where honeybees were abundant.")
    X(4, "Learning a second language, many people believe, is much easier for children than for adults. Children seem to pick up new languages effortlessly.",
      "In a study of adults and children taking the same six-month language course, adults learned grammar and vocabulary faster. Children, however, developed more "
         "native-like pronunciation over several years. The question, the researchers suggest, is not who learns faster but which skills develop best at which age.",
      RESPOND,
      "By arguing that children are not better at everything, since adults learned grammar and vocabulary faster.",
      "By agreeing that children learn all parts of a new language faster and more easily than adults do.|opp",
      "By arguing that adults develop more native-like pronunciation than children when learning a new language.|rev",
      "By suggesting that six months is not enough time for anyone to learn the grammar of a new language.|unsup",
      "Adults were faster on grammar and vocabulary; children were better only at pronunciation.")
    X(5, "Urban planner Oda Lind argues that cities should replace parking lots with housing. Parking takes up valuable land near jobs and transit, and new housing there "
         "would let more people live without cars.",
      "In the city of Fenwick, three downtown lots were replaced by apartments in 2018. Residents of the new buildings owned half as many cars as the city average, "
         "and nearby shops reported no loss of customers. Planner Jun Park calls the results encouraging but notes that Fenwick has an unusually good bus network.",
      RELATION,
      "Text 2 gives an example supporting Text 1's proposal and notes a condition that helped.",
      "Text 2 reports an example that shows Text 1's proposal harmed local shops.|opp",
      "Text 2 explains why Text 1's proposal cannot work in cities with good bus networks.|rev",
      "Text 2 rejects Text 1's proposal in favor of building more parking lots downtown.|opp",
      "Fenwick's results support Lind, with the bus network as a caution.")
    X(6, "The poet Tomas Varga is often read as a nature poet. His poems describe rivers, forests and birds in loving detail.",
      "Critic Maya Brooks notes that almost every one of Varga's nature poems was written in the years after his country's civil war, and that the rivers in them often "
         "carry wreckage or cross borders. The poems, she argues, use nature to write about a history that could not be described directly.",
      RESPOND_TO.format(what="the usual reading of Varga's poems"),
      "By suggesting that the nature in Varga's poems is also a way of writing about his country's war.",
      "By agreeing that Varga's poems are only about nature and have no connection to history.|opp",
      "By arguing that Varga's poems describe rivers and forests carelessly and with little detail.|opp",
      "By suggesting that Varga wrote his poems before the civil war began in his country.|rev",
      "Brooks reads the nature imagery as a way of writing about the war.")
    X(3, "Schools should start later in the morning. Teenagers' bodies naturally fall asleep later, and early start times leave many students tired in class.",
      "When the Marlow district moved its high school start from 7:30 to 8:30, students slept about 40 minutes more on school nights, and fewer fell asleep in class. "
         "Bus schedules had to change, but the district says the benefits were worth it.",
      RELATION,
      "Text 2 describes a change that produced the benefits Text 1 predicts.",
      "Text 2 describes a change that failed to produce the benefits Text 1 predicts.|opp",
      "Text 2 argues that bus schedules matter more than student sleep.|unsup",
      "Text 2 explains why teenagers fall asleep later than adults.|det",
      "Marlow's later start gave more sleep and fewer students asleep in class.")
    X(7, "Some historians argue that the printing press caused the rapid spread of literacy in Europe. Cheaper books, they say, gave ordinary people a reason and a means "
         "to learn to read.",
      "Historian Ines Moreau notes that literacy rose most quickly in regions where towns founded new schools, and slowly in regions with many presses but few schools. "
         "Printed books, she argues, made literacy more useful, but schools made it possible.",
      RESPOND,
      "By arguing that the press alone does not explain the spread, since schools were also needed.",
      "By agreeing that the printing press alone explains the spread of literacy, whether or not schools were founded.|opp",
      "By arguing that printed books had no effect on literacy, since regions with many presses had low literacy.|ovr",
      "By suggesting that towns founded schools mainly to train workers to operate the printing presses in each region.|unsup",
      "Moreau grants books made reading useful but credits schools for making it possible.")
    X(5, "Zoos, critics say, cannot help wild animals. Animals in zoos live far from their habitats, and few are ever released into the wild.",
      "The Varna Zoo bred 300 amber reed frogs and released them into a protected forest, where the wild population had fallen to under 100. Five years later, "
         "the forest held more than 1,000 of the frogs. Zoo director Ana Pell says breeding programs can help species, though only some zoos run them.",
      RESPOND,
      "By arguing that some zoos do help, citing a program that restored a wild population.",
      "By agreeing that zoos cannot help wild animals because they are located far from the animals' habitats.|opp",
      "By arguing that all zoos release most of their animals into the wild after a few years in captivity.|ovr",
      "By suggesting that the amber reed frog was never in danger in the protected forest.|unsup",
      "The Varna program raised a wild population above 1,000; Pell limits the claim to some zoos.")
    X(5, "Many nutrition guides advise people to avoid eating late at night, claiming that food eaten in the evening is more likely to cause weight gain than the same food eaten earlier.",
      "In a twelve-week trial, researchers gave two groups the same meals and the same number of calories, with one group eating its largest meal at 8 p.m. and the other at noon. "
         "Both groups lost about the same amount of weight. The late eaters did report feeling hungrier the next morning, which the authors say may matter outside a controlled trial.",
      RESPOND,
      "By suggesting that late eating does not itself cause weight gain, though it might affect hunger in daily life.",
      "By agreeing that food eaten late at night causes more weight gain than the same food eaten earlier in the day.|opp",
      "By arguing that people who eat their largest meal at noon always lose more weight than people who eat late.|ovr",
      "By suggesting that nutrition guides should advise people to skip breakfast so that they eat less during the day.|unsup",
      "Same calories, same weight loss; the hunger note is a possible indirect effect, not a direct one.")
    X(6, "The philosopher Jonas Weil argues that people should judge an action only by its results. If two actions lead to the same outcome, he writes, they are equally good or equally bad, "
         "whatever the person intended.",
      "Philosopher Amara Diallo asks readers to imagine two drivers who each run a red light at night. One hits no one; the other, through bad luck, hits a pedestrian. "
         "Most people judge the second driver more harshly, Diallo notes, yet both made the same choice. If results alone decided, she argues, luck would decide how good a person is.",
      RESPOND_TO.format(what="Weil's view"),
      "By pointing to a case in which judging only by results seems to let chance determine how a person is judged.",
      "By agreeing that the second driver acted worse than the first, since only the second driver hit a pedestrian.|opp",
      "By arguing that drivers who run red lights at night should be judged less harshly than drivers who do so by day.|unsup",
      "By suggesting that people's intentions can never be known, so actions must always be judged by their results.|opp",
      "Diallo's drivers made the same choice but had different results; judging by results makes luck decisive, which she treats as a problem for Weil.")
    return e.items
