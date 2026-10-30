"""Batch 4 passage-based items. IDs continue after batch 3."""
from rw_build import Entries
from rw_pass1 import FUNC, LOGIC, MAIN, PURP, _split

CROSS = "Based on the texts, how would the author of Text 2 most likely respond to the claim made by the author of Text 1?"
TBL = "Which choice most effectively uses data from the table to complete the statement?"
NOTES = "While researching a topic, a student has taken the following notes:\n"


def iai4() -> list[dict]:
    e = Entries("RW-IAI-04", "RW-IAI4", 626, start=21)

    def L(d, stim, ok, w1, w2, w3, expl):
        e.add(d, LOGIC, ok, [_split(w) for w in (w1, w2, w3)], expl, stimulus=stim)

    L(2, "Ben's plant has dropped several yellow leaves since he moved it to a dark corner of his room. A gardening guide says that most houseplants need bright light. Ben will probably help his plant by _______", "moving it closer to a window.", "moving it deeper into the corner.|opp", "removing all of its green leaves.|unsup", "keeping the room dark at all times.|opp", "More light addresses the problem the guide describes.")
    L(2, "The school's art room has twenty easels, but thirty students signed up for the class. To make sure every student has a place to work, the teacher will need to _______", "find ten more easels or divide the class into groups.", "send ten students home permanently.|unsup", "cancel the art room.|unsup", "buy twenty fewer easels.|opp", "Thirty students need thirty places to work.")
    L(3, "Honeybees can see ultraviolet light, which humans cannot. Many flowers have patterns that reflect ultraviolet light and are invisible to us but appear as bright guides to bees. These patterns probably help bees to _______", "find the parts of a flower that hold nectar.", "avoid flowers altogether.|opp", "see flowers in complete darkness.|ovr", "recognize each human gardener.|irr", "Patterns visible to bees function as guides to the nectar.")
    L(3, "Ocean water becomes denser as it gets colder and saltier. Near the poles, surface water cools and some freezes, leaving salt behind in the unfrozen water. That water is therefore very dense, and so it most likely _______", "sinks below the lighter water around it.", "floats on top of the lighter water.|opp", "evaporates immediately.|unsup", "stays at the surface forever.|opp", "Denser water sinks.")
    L(3, "The town's library hours were extended in September, and by December the number of visitors had risen by 30 percent. Over the same period, the town ran no new advertising about the library. The most reasonable inference is that the increase in visitors was probably due to _______", "the longer opening hours.", "a new advertising campaign.|opp", "a decrease in the town's population.|opp", "the library closing earlier.|opp", "The only change described is the extended hours.")
    L(4, "Lena's grandfather keeps a daily journal and rereads old entries each New Year's Day. Over the decades, he has noticed that he remembers events better when he wrote about them within a day than when he waited a week. His observation suggests that memories are likely to _______", "be recorded more accurately when written down soon after the events.", "fade faster when they are written down quickly.|opp", "be unaffected by when they are recorded.|opp", "last only as long as the journal.|ovr", "Better recall for prompt entries supports prompt writing.")
    L(4, "A new study of a mountain lake found that fish living near the shore carry far more of a certain pollutant than fish living in the deep center. The researchers learned that the pollutant enters the lake mainly from streams along the shore. This suggests that the concentration of the pollutant in fish most likely _______", "decreases with distance from where the pollutant enters.", "increases with distance from where the pollutant enters.|opp", "is unrelated to where the fish live.|opp", "is highest in the deepest water.|opp", "Shoreline fish near the source carry more.")
    L(4, "Medieval cathedrals took generations to build; a master mason who laid the first stone often died long before the roof was finished. Yet the builders followed a single plan across all those decades, which implies that the plans must have been _______", "recorded in a form that later builders could follow.", "changed by every new generation of builders.|opp", "kept secret from the workers.|unsup", "abandoned after the first stone was laid.|opp", "Continuity across generations requires durable records.")
    L(5, "Economist Rosa Delgado found that, in towns where a large factory closed, local small-business revenue fell by 12 percent within a year, even among businesses that never sold anything to the factory or its workers. This result suggests that the decline in small-business revenue was driven mainly by _______", "a reduction in overall spending in the local economy.", "the small businesses' own pricing mistakes.|unsup", "the factory's direct purchases from them.|rev", "an increase in spending at local stores.|opp", "Businesses with no factory ties still declined, indicating a general drop in local spending.")
    L(5, "The poet's earliest published verses are formal and rhymed, while her final collection abandons rhyme and meter entirely. Yet she said in an interview that her aim never changed: to render a moment's perception exactly as it was felt. Her stylistic shift most likely reflects a belief that _______", "rigid formal conventions had come to obstruct that aim.", "rhyme and meter are the only way to capture a perception.|opp", "readers prefer poems without rhyme.|unsup", "her earliest verses had captured perception best.|opp", "A constant aim with a changing form implies the earlier form had become a hindrance.")
    L(5, "In a pilot program, a city replaced a portion of its parking spaces with outdoor dining areas. Restaurant revenue rose in the pilot area, but nearby shops that depended on drive-up customers reported a decline. City officials concluded that the pilot's effect on the local economy was _______", "mixed, benefiting some businesses at the expense of others.", "uniformly positive for all businesses.|ovr", "uniformly negative for all businesses.|opp", "impossible to measure.|unsup", "Gains for restaurants and losses for shops make the effect mixed.")
    L(6, "Researchers monitoring a forest found that trees connected by underground fungal networks shared sugars: older trees in sunlight sent carbon to shaded seedlings. Seedlings with network access survived at a much higher rate than isolated seedlings. If this transfer is responsible, then cutting the fungal connections around a seedling would most likely _______", "reduce the seedling's chances of survival.", "improve the seedling's chances of survival.|opp", "have no effect on the seedling.|opp", "cause the older trees to die.|unsup", "Cutting off the support would remove the survival advantage.")
    L(6, "The architect argues that a building should reveal how it was made: exposed beams and visible joints, rather than concealed structure. By this reasoning, a design that hides its supports behind smooth walls would be, in the architect's view, _______", "less honest in expressing how the building works.", "an improvement on the exposed approach.|opp", "more structurally sound.|unsup", "equal in honesty to the exposed approach.|opp", "Concealment contradicts the principle of revealing construction.")
    return e.items


def iai1() -> list[dict]:
    e = Entries("RW-IAI-01", "RW-IAI1", 525, start=24)

    def M(d, stim, ok, w1, w2, w3, expl, stem=MAIN):
        e.add(d, stem, ok, [_split(w) for w in (w1, w2, w3)], expl, stimulus=stim)

    M(2, "The school's recycling club collects paper, plastic, and cans from every classroom each Friday. Last year, the club's efforts kept more than two tons of waste out of the local landfill.",
      "The recycling club keeps a significant amount of waste out of the landfill.", "The school plans to close the landfill.|unsup", "Classrooms produce only paper waste.|rev", "The club meets every day of the week.|rev", "The passage reports the club's weekly collection and its impact.")
    M(3, "Octopuses can change both the color and the texture of their skin in a fraction of a second. This lets them blend into rocks, coral, or sand to avoid predators, and it also allows them to creep up on prey unnoticed.",
      "An octopus's ability to change its skin helps it both defend itself and hunt.", "Octopuses are able to change their skin only when they are asleep.|rev", "Octopuses live exclusively among coral.|ovr", "Predators are rarely a danger to octopuses.|rev", "The passage names two uses of the skin change: hiding from predators and approaching prey.")
    M(3, "When Aaliyah Brooks started her bakery, she baked every loaf herself before dawn. Today the bakery employs twelve people and ships bread to three states, but Brooks still bakes the first batch each morning, saying that the ritual keeps her connected to the craft.",
      "Although her business has grown, Brooks maintains a hands-on connection to baking.", "Brooks has stopped baking since her business expanded.|rev", "Brooks plans to sell her bakery.|unsup", "Brooks's bakery ships bread to all fifty states.|ovr", "The passage contrasts growth with her continued daily baking.")
    M(4, "Researchers have long wondered why some migratory birds navigate thousands of miles without visible landmarks. A leading hypothesis is that they sense Earth's magnetic field using specialized proteins in their eyes. Experiments in which birds' magnetic perception was disrupted showed that the birds became disoriented, providing support for this hypothesis.",
      "Evidence suggests that migratory birds may navigate by sensing Earth's magnetic field.", "Birds are unable to navigate without visible landmarks.|rev", "Scientists have shown conclusively that birds have no sense of direction.|opp", "Specialized proteins are found only in the eyes of birds.|ovr", "Disrupted perception causing disorientation supports the magnetic hypothesis.")
    M(4, "Many people think that a good leader must be outgoing and talkative. Yet a study of company managers found that those who described themselves as introverted often outperformed their extroverted peers, in part because they listened carefully and gave their teams more room to contribute.",
      "Introverted managers may lead as effectively as extroverted ones, or more so, because of how they interact with their teams.", "Extroverted managers are never effective.|ovr", "Managers should avoid listening to their teams.|rev", "A study found that no managers described themselves as introverted.|rev", "The passage challenges the assumption and explains a reason for the finding.")
    M(5, "For years, the prevailing view held that the Maya abandoned their great cities because of overpopulation and warfare. But sediment cores from nearby lakes reveal a series of severe droughts coinciding with the abandonment of the cities. While war and population pressure may have contributed, the evidence suggests that prolonged drought was a major factor that earlier accounts underestimated.",
      "New evidence suggests drought played a larger role in the Maya cities' abandonment than earlier accounts recognized.", "Warfare was entirely irrelevant to the abandonment of the cities.|ovr", "The Maya lived in places without lakes.|rev", "Sediment cores have been used only to study the Maya.|unsup", "The passage revises the prevailing view by adding drought evidence.")
    M(5, "The novelist's reputation rests largely on her sweeping historical epics, yet it is her short stories, many written for small magazines, that show her most precise craft. In a few pages she can build a character through a single gesture or a line of overheard dialogue, an economy her longer works rarely match.",
      "The novelist's short stories show a precision of craft that her better-known epics do not always achieve.", "The novelist wrote only for small magazines.|part", "The novelist's epics are unknown to readers.|rev", "The novelist prefers writing dialogue to describing characters.|unsup", "The passage sets her reputation against the quality of her short stories.")
    M(6, "In his analysis of trade routes, the historian argues that goods rarely moved along a single path from origin to destination. Instead, a bolt of silk might pass through dozens of hands, each taking a share of profit and shaping the route according to local demand and politics. The 'Silk Road,' he concludes, is therefore better understood as a changing web of exchanges than as a road.",
      "The historian contends that long-distance trade operated as a shifting network, not as one fixed route.", "The historian claims that silk was never traded over long distances.|rev", "The historian argues that every trader earned the same profit.|unsup", "The historian maintains that trade routes were fixed by governments.|rev", "The passage's conclusion reframes the Silk Road as a web.")
    M(6, "Neuroscientists studying skill acquisition have found that the brain regions activated during early practice of a task, such as juggling, are broader than those activated once the skill is mastered. This narrowing, they propose, reflects increasing efficiency: with practice, the brain recruits only the circuits it needs, freeing resources for other tasks.",
      "As a skill is mastered, the brain activates a narrower set of regions, which may reflect greater efficiency.", "The brain stops being active after a skill is mastered.|ovr", "Juggling is more difficult for the brain than other skills.|unsup", "Early practice uses fewer brain regions than mastery does.|rev", "The passage reports narrowing of activation and its interpretation.")
    return e.items


def cas2() -> list[dict]:
    e = Entries("RW-CAS-02", "RW-CAS2", 727, start=18)

    def P(d, stim, ok, w1, w2, w3, expl, stem=PURP):
        e.add(d, stem, ok, [_split(w) for w in (w1, w2, w3)], expl, stimulus=stim)

    P(1, "Welcome to Maple Grove Park! The park is open daily from sunrise to sunset. Visitors may enjoy the walking trails, the picnic shelters, and the playground. Please keep dogs on a leash and help us keep the park clean.",
      "To inform visitors about the park and its rules.", "To advertise a new restaurant.|irr", "To describe the history of the park.|irr", "To argue that dogs should be banned.|unsup", "The notice describes features and requests.")
    P(3, "Many people regard the common housefly as nothing more than a pest. But flies pollinate crops such as mangoes and cacao, and fly larvae break down waste that would otherwise accumulate. The housefly, the author concludes, is more useful than its reputation suggests.",
      "To argue that a disliked insect has overlooked benefits.", "To explain how to keep flies out of a house.|irr", "To compare flies with bees.|irr", "To report the discovery of a new fly species.|unsup", "The passage corrects a negative view by listing benefits.")
    P(4, "At first glance, the town's decision to close its only movie theater seemed to signal decline. But the building was reopened a year later as a community arts center that hosts films, concerts, and classes, and attendance there now exceeds the theater's final year by half. What looked like an ending was, in fact, a transformation.",
      "To recount how a setback turned into a success.", "To criticize the town for closing its theater.|rev", "To argue that movie theaters will disappear.|unsup", "To describe the classes at the arts center.|det", "The passage moves from apparent decline to a better outcome.")
    P(4, "Sentence 1 reads: 'Many farmers adopted the new irrigation system.' Sentence 2 reads: 'Yields, however, did not improve until the farmers also changed when they planted.' Together, the text suggests that technology alone is not enough.",
      "Sentence 2 qualifies the apparent success described in sentence 1.", "Sentence 2 repeats sentence 1.|rev", "Sentence 2 introduces a new farming crop.|irr", "Sentence 2 disputes that farmers adopted the system.|rev", "'However' marks sentence 2 as a qualification.", stem="Which choice best describes the relationship between sentences 1 and 2?")
    P(5, "The speaker opens by recalling a childhood memory of watching her mother repair neighbors' radios at the kitchen table. She then describes her own career designing communications satellites, noting that she learned to fix things before she learned to read a manual. The speaker uses the memory to suggest that her professional curiosity began at home.",
      "It connects a personal memory to a professional path.", "It contrasts radios with satellites to show that technology has declined.|rev", "It lists the neighbors who needed repairs.|det", "It argues that manuals are not useful.|ovr", "The structure links the memory to the career.", stem="Which choice best describes the overall structure of the text?")
    P(5, "Reviewers frequently compare the new memoir with an older, better-known one by the same author. (1) The earlier book is a sweeping chronicle of a public life. (2) The new one, by contrast, concentrates on a single summer and the private decisions that shaped it. The difference, critics note, is one of scale, not of candor.",
      "Sentence 2 contrasts the focus of the new book with that of the earlier one.", "Sentence 2 argues the new book is less honest than the earlier one.|rev", "Sentence 2 repeats the description in sentence 1.|rev", "Sentence 2 introduces a third book by the author.|unsup", "'By contrast' marks a difference in scope.", stem="Which choice best describes the function of sentence 2 in the text as a whole?")
    P(6, "Rather than presenting the discovery of penicillin as a single triumphant moment, the author traces it through years of overlooked observations, failed attempts at purification, and wartime urgency. By doing so, she suggests that scientific breakthroughs are less often sudden flashes of insight than long, collaborative accumulations of effort.",
      "It examines a historical episode to support a broader claim about science.", "It praises one scientist above all others.|rev", "It explains how penicillin works in the body.|det", "It argues that wartime funding harms science.|unsup", "The passage uses a case to argue a general point.")
    return e.items


def iai2() -> list[dict]:
    e = Entries("RW-IAI-02", "RW-IAI2", 1212, start=12)

    def V(d, stim, stem, ok, w1, w2, w3, expl):
        e.add(d, stem, ok, [_split(w) for w in (w1, w2, w3)], expl, stimulus=stim)

    H = "Which finding, if true, would most directly support the researcher's hypothesis?"
    V(3, "A researcher hypothesizes that elementary-school students concentrate better in the morning than in the afternoon.",
      H, "Students' scores on attention tasks were higher at 9 a.m. than at 2 p.m.", "Students' scores on attention tasks were higher at 2 p.m. than at 9 a.m.|rev", "Students preferred the cafeteria's lunch menu to its breakfast menu.|irr", "Students' scores on attention tasks were the same at both times.|opp", "Higher morning scores support the hypothesis.")
    V(4, "A botanist hypothesizes that a particular desert shrub grows more flowers after years of heavy rainfall than after dry years.",
      "Which finding, if true, would most directly support the botanist's hypothesis?", "Plants counted after a wet year had roughly twice as many flowers as plants counted after a dry year.", "Plants counted after a dry year had more flowers than plants after a wet year.|rev", "Plants counted after a wet year were taller than plants counted after a dry year.|det", "Plants in the desert are generally smaller than plants in forests.|irr", "More flowers after a wet year directly supports the hypothesis.")
    V(4, "In a literary essay, a critic argues that the character of Mr. Hale in the novel is shown to be secretly generous.",
      "Which quotation from the novel would most directly support the critic's claim?", "'Each winter, without a word to anyone, he left firewood at the widow's door.'", "'Mr. Hale was known in the village for his stern manner.'|det", "'He rose each morning at five and read the paper.'|det", "'Few knew where he had been born.'|irr", "Anonymous gifts show secret generosity.")
    V(5, "A psychologist proposes that people judge a decision more harshly when the outcome was bad, even if the decision was reasonable at the time it was made.",
      "Which finding, if true, would most directly support the psychologist's proposal?", "Participants rated an identical decision as poorer when told it led to a loss than when told it led to a gain.", "Participants rated an identical decision as better when told it led to a loss.|opp", "Participants rated decisions poorly regardless of the outcomes.|rev", "Participants predicted outcomes better than chance.|irr", "Differing ratings for an identical decision show outcome bias.")
    V(5, "An archaeologist suggests that a settlement was abandoned gradually rather than suddenly.",
      "Which finding, if true, would most directly support the archaeologist's suggestion?", "Excavated houses show tools and valuables removed over time, with the oldest layers more thoroughly emptied than the newest.", "Excavated houses were found with meals still on the tables.|opp", "Excavated houses were all built in the same decade.|irr", "Excavated houses were located near a river.|irr", "Evidence of staged departure suggests gradual abandonment.")
    V(6, "A sociologist argues that remote workers form weaker ties with colleagues in other departments, though not with their own teams.",
      "Which finding, if true, would most directly support the sociologist's argument?", "Remote workers reported as many contacts on their own teams as on-site workers did, but fewer contacts in other departments.", "Remote workers reported fewer contacts on their own teams but the same number elsewhere.|rev", "Remote workers reported more contacts everywhere than on-site workers did.|opp", "Remote workers and on-site workers reported equal numbers of contacts everywhere.|opp", "Equal on-team contacts and fewer cross-department contacts matches the claim.")
    V(6, "A critic claims that the playwright's use of long silences in the final act conveys the characters' inability to speak about their loss.",
      "Which quotation from the play would most directly illustrate the critic's claim?", "'(A long pause. Anna opens her mouth, then closes it. Tom looks at the floor.)'", "'ANNA: Shall we have tea? TOM: Yes, I'd like that.'|det", "'(The curtain rises on a kitchen.)'|irr", "'TOM: It rained all day yesterday.'|det", "A failed attempt to speak shows the inability the critic describes.")
    return e.items


def iai3() -> list[dict]:
    e = Entries("RW-IAI-03", "RW-IAI3", 1313, start=15)

    def D(d, intro, table, ok, w1, w2, w3, expl, stem=TBL):
        rows = ["| " + " | ".join(r) + " |" for r in table]
        e.add(d, stem, ok, [_split(w) for w in (w1, w2, w3)], expl, stimulus=intro + "\n\n" + "\n".join(rows))

    D(2, "A park ranger counted the number of visitors on four days.",
      [["Day", "Visitors"], ["Thursday", "80"], ["Friday", "95"], ["Saturday", "210"], ["Sunday", "180"]],
      "Saturday had the most visitors, with 210.", "Thursday had the most visitors, with 80.|data", "Sunday had more visitors than Saturday.|data", "Friday had the fewest visitors.|data", "210 is the highest value; Thursday's 80 is the lowest.")
    D(3, "A school compared how long students spent on homework each night, by grade.",
      [["Grade", "Average homework time (minutes)"], ["7th", "45"], ["9th", "75"], ["11th", "110"]],
      "Average nightly homework time grew with grade level, from 45 minutes in 7th grade to 110 minutes in 11th grade.", "Average nightly homework time fell with grade level.|rev", "Ninth graders spent the most time on homework.|data", "Seventh graders and eleventh graders spent the same time on homework.|data", "The values increase with grade.")
    D(4, "A nutritionist recorded the average daily fiber intake of three groups of adults, in grams.",
      [["Group", "Average fiber (g)"], ["Vegetarian", "32"], ["Omnivore", "21"], ["Low-carbohydrate", "14"]],
      "Vegetarians averaged about 11 more grams of fiber a day than omnivores, and more than twice the intake of the low-carbohydrate group.", "Omnivores averaged more fiber than vegetarians.|rev", "Vegetarians averaged exactly twice the fiber of omnivores.|data", "The low-carbohydrate group averaged more than 20 grams of fiber.|data", "32 - 21 = 11; 14 x 2 = 28, and 32 exceeds 28.")
    D(5, "A company surveyed customers about how they prefer to receive support. Percentages are of respondents in each age group.",
      [["Age group", "Phone", "Chat", "Email"], ["18-34", "12%", "58%", "30%"], ["35-54", "34%", "37%", "29%"], ["55 and over", "61%", "11%", "28%"]],
      "Preference for chat support decreased with age, from 58 percent among 18-34 year-olds to 11 percent among those 55 and over, whereas preference for phone support rose.", "Preference for chat support increased with age.|rev", "Email was the most preferred method among every age group.|data", "Preference for phone support decreased with age.|rev", "Chat falls 58, 37, 11; phone rises 12, 34, 61.")
    D(5, "A researcher compared the growth of seedlings under two fertilizers over four weeks, measured as height in centimeters.",
      [["Week", "Fertilizer X", "Fertilizer Y"], ["1", "2.0", "2.1"], ["2", "4.5", "4.0"], ["3", "7.8", "6.1"], ["4", "11.2", "8.3"]],
      "Although the seedlings began at nearly the same height, those grown with fertilizer X pulled ahead from week 2 on, reaching 11.2 centimeters by week 4 compared with 8.3.", "Seedlings grown with fertilizer Y were taller at every week.|rev", "The seedlings under both fertilizers had identical heights in week 3.|data", "Seedlings under fertilizer X grew faster in week 1 than in week 4.|data", "Y led narrowly in week 1; X led afterward.")
    D(6, "A study followed the number of sea turtle nests on a beach before and after a lighting ordinance that limited artificial light near the shore.",
      [["Year", "Nests", "Nests disoriented by light"], ["2019", "140", "56"], ["2021", "165", "30"], ["2023", "190", "12"]],
      "After the ordinance, nests increased and the share disoriented by artificial light fell, from 40 percent in 2019 to about 6 percent in 2023.", "Nests increased and the share disoriented by light also increased.|rev", "The number of nests decreased while the share disoriented fell.|rev", "In 2023, about 12 percent of nests were disoriented.|data", "56/140 = 40%; 12/190 is about 6.3%.")
    return e.items


def cas3() -> list[dict]:
    e = Entries("RW-CAS-03", "RW-CAS3", 828, start=13)

    def X(d, t1, t2, ok, w1, w2, w3, expl, stem=CROSS):
        e.add(d, stem, ok, [_split(w) for w in (w1, w2, w3)], expl, stimulus=f"Text 1\n{t1}\n\nText 2\n{t2}")

    X(4, "A columnist argues that handwriting should remain a core subject because writing by hand helps children learn to form letters and spell.",
      "While handwriting has benefits, keyboarding is equally essential now, since students will use keyboards far more than pens throughout their working lives.",
      "It would agree that handwriting has value but argue that keyboarding deserves equal emphasis.", "It would argue that handwriting has no benefits.|ovr", "It would claim that students no longer use keyboards.|rev", "It would insist that handwriting be removed from schools.|ovr", "Text 2 accepts the benefit but adds a competing priority.")
    X(5, "Text 1 holds that a city's historic downtown should be preserved unchanged, since altering old buildings erases the community's memory.",
      "Preserving every old building can freeze a downtown in place. Some adaptation, like converting old warehouses into housing, keeps the buildings in use and the community connected to them.",
      "It would argue that carefully adapting old buildings can serve the same goal of keeping the community connected to its past.", "It would agree that old buildings should never be altered.|rev", "It would claim that old buildings have no value.|ovr", "It would propose demolishing the warehouses.|opp", "Text 2 offers adaptation as another way to preserve memory.")
    X(5, "In Text 1, a historian credits a single charismatic leader for the success of a civil-rights campaign.",
      "In Text 2, another historian emphasizes the thousands of local organizers whose daily work made the campaign possible and notes that no single leader could have succeeded without them.",
      "It would stress that the campaign's success depended on many people, not only its best-known leader.", "It would deny that the campaign succeeded.|opp", "It would agree that one leader deserves all the credit.|rev", "It would argue that organizers were opposed to the leader.|unsup", "Text 2 broadens the credit beyond one leader.")
    X(6, "Text 1 argues that because certain animals use simple tools, tool use can no longer be considered a distinctly human trait.",
      "Text 2 grants that other animals use tools but argues that what distinguishes humans is the cumulative improvement of tools across generations, which no other species has shown.",
      "Text 2 accepts the premise of Text 1 but locates the distinction elsewhere.", "Text 2 denies that any animals use tools.|rev", "Text 2 agrees fully that humans are not distinct.|rev", "Text 2 claims that humans use no tools.|irr", "Text 2 shifts the criterion from tool use to cumulative improvement.", stem="Which choice best describes the relationship between the two texts?")
    X(6, "The author of Text 1 predicts that automation will eliminate most routine office jobs within a decade, leaving little work for the employees who hold them.",
      "The author of Text 2 notes that earlier waves of automation eliminated some tasks but created new roles, and expects that the same will happen again, though with disruption for the workers affected.",
      "It would expect that some jobs will be lost while new ones emerge, rather than a general loss of work.", "It would agree that no new jobs will be created.|rev", "It would argue that automation has never changed office work.|opp", "It would deny that any workers will be affected.|opp", "Text 2 predicts a transition, not a net loss.")
    return e.items


def eoi2() -> list[dict]:
    e = Entries("RW-EOI-02", "RW-EOI2", 929, start=20)

    def S(d, notes, goal, ok, w1, w2, w3, expl):
        stim = NOTES + "\n".join(f"- {n}" for n in notes)
        stem = f"The student wants {goal} Which choice most effectively uses relevant information from the notes to accomplish this goal?"
        e.add(d, stem, ok, [(w[: w.rfind("|")], w[w.rfind("|") + 1 :]) for w in (w1, w2, w3)], expl, stimulus=stim)

    S(3, ["Ada Lovelace was born in 1815.", "She wrote notes on Charles Babbage's Analytical Engine.", "Her notes included what is considered the first computer program."],
      "to introduce Lovelace to readers who know nothing about her.",
      "Born in 1815, Ada Lovelace wrote notes on Charles Babbage's Analytical Engine that included what is considered the first computer program.", "Ada Lovelace was born in 1815.|goal", "Ada Lovelace wrote notes about a machine.|goal", "A computer program was included in some notes.|goal", "The correct choice identifies who she was and why she matters.")
    S(3, ["The red-eyed tree frog lives in Central American rainforests.", "It is bright green with red eyes.", "It sleeps during the day with its eyes closed and its colors hidden."],
      "to explain how the frog avoids predators.",
      "By sleeping during the day with its eyes closed and its colors hidden, the red-eyed tree frog avoids drawing the attention of predators.", "The red-eyed tree frog lives in Central American rainforests.|goal", "The red-eyed tree frog is bright green with red eyes.|goal", "The red-eyed tree frog sleeps during the day.|goal", "Only the correct choice links the behavior to avoiding predators.")
    S(4, ["The city planted 500 trees along Main Street in 2019.", "In 2022, summer temperatures on the street averaged 3 degrees Celsius lower than in 2018.", "Nearby streets without new trees showed no change."],
      "to suggest that the trees helped lower temperatures.",
      "After the city planted 500 trees along Main Street in 2019, summer temperatures there fell by about 3 degrees Celsius by 2022, while nearby streets without new trees showed no change.", "The city planted 500 trees along Main Street in 2019.|goal", "Summer temperatures on Main Street averaged 3 degrees lower in 2022.|goal", "Nearby streets without new trees showed no change in temperature.|goal", "The correct choice combines the intervention, the change and the comparison.")
    S(4, ["The Library of Alexandria was founded in the third century BCE.", "It aimed to collect all the world's knowledge.", "Scholars there studied mathematics, astronomy, and medicine."],
      "to describe the library's purpose and activities.",
      "Founded in the third century BCE to collect all the world's knowledge, the Library of Alexandria was a place where scholars studied mathematics, astronomy, and medicine.", "The Library of Alexandria was founded in the third century BCE.|goal", "Scholars studied different subjects in Alexandria.|goal", "The world's knowledge was collected in a library.|goal", "The correct choice covers purpose and activities.")
    S(5, ["A 2021 study surveyed 3,000 commuters.", "Commuters who walked or biked part of the way reported higher job satisfaction.", "Commuters who drove alone reported the lowest satisfaction.", "Satisfaction was measured on a scale of 1 to 10."],
      "to emphasize a contrast between two groups in the study.",
      "In a 2021 survey of 3,000 commuters, those who walked or biked part of the way reported higher job satisfaction than those who drove alone, who reported the lowest.", "A 2021 study surveyed 3,000 commuters on a scale of 1 to 10.|goal", "Commuters who walked or biked reported higher satisfaction.|goal", "Commuters who drove alone reported the lowest satisfaction.|goal", "The correct choice sets the two groups against each other.")
    S(5, ["Sourdough bread uses a fermented starter instead of commercial yeast.", "The starter contains wild yeast and bacteria.", "The bacteria give the bread a tangy flavor."],
      "to explain what gives sourdough its flavor.",
      "Sourdough gets its tangy flavor from the bacteria in the fermented starter, which also contains the wild yeast that replaces commercial yeast.", "Sourdough uses a fermented starter instead of commercial yeast.|goal", "The starter contains wild yeast and bacteria.|goal", "Commercial yeast is not used in sourdough.|goal", "Only the correct choice connects the bacteria to the flavor.")
    S(6, ["Researchers tested whether background noise affects learning.", "Students learned vocabulary lists in quiet or with café-like noise.", "The noisy group scored 8 percent lower on average.", "The difference was smaller for students who reported liking noise."],
      "to state the main result while acknowledging a qualification.",
      "Students who learned vocabulary amid café-like noise scored 8 percent lower on average than those who studied in quiet, although the gap was smaller for students who reported liking noise.", "Researchers tested whether noise affects learning.|goal", "The noisy group scored 8 percent lower on average.|goal", "Students who like noise showed a smaller difference.|goal", "The correct choice gives the result and the qualification.")
    return e.items
