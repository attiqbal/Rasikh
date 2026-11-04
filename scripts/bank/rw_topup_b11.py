"""Coverage top-up batch 11 (2026-11-04): the last Reading and Writing gaps against the Mastery counts.

Words in context (RW-CAS-01, +18), transitions (RW-EOI-01, +18), quantitative evidence (RW-IAI-03, +14, from the
code-checked templates in rw_topup_iai3.py), boundaries (RW-SEC-01, +13), central ideas (RW-IAI-01, +10),
inferences (RW-IAI-04, +10) and cross-text connections (RW-CAS-03, +4). Invented people, places and studies
throughout. All drafts that need an independent blind solve and human review.
"""
from __future__ import annotations

import rw_topup_iai3 as iai3
from rw_build import CONV, TRN, WIC, Entries

MAIN = "Which choice best states the main idea of the text?"
DETAIL = "According to the text, {q}"
INFER = "Which choice most logically completes the text?"
RESPOND = "Based on the texts, how would the author of Text 2 most likely respond to the claim made by the author of Text 1?"
RELATION = "Which choice best describes the relationship between the two texts?"
SHARED = "Based on the texts, which choice describes a view that both authors would most likely share?"


def _w(s: str) -> tuple[str, str]:
    text, code = s.rsplit("|", 1)
    return text, code


def words() -> list[dict]:
    e = Entries("RW-CAS-01", "RW-CAS1", 6713, start=420)

    def W(d: int, text: str, ok: str, w1: str, w2: str, w3: str, expl: str) -> None:
        assert "_______" in text
        e.add(d, WIC, ok, [_w(w) for w in (w1, w2, w3)], expl, stimulus=text)

    W(5, "The old map is _______ in places: rivers are drawn in the wrong valleys, and one town appears on the wrong side of a lake.",
      "inaccurate", "detailed|word", "colorful|irr", "faded|word",
      "Rivers in the wrong valleys and a misplaced town make the map inaccurate.")
    W(6, "The researcher's tone is _______ throughout the report; even when describing a surprising result, she simply states the numbers without excitement.",
      "measured", "exuberant|opp", "sarcastic|tone", "anxious|tone",
      "Stating surprising results calmly, without excitement, is a measured tone.")
    W(5, "The two cities have _______ histories: both were founded as river ports, both grew rich on cotton, and both declined when the railways arrived.",
      "parallel", "opposing|opp", "forgotten|irr", "brief|word",
      "Histories that match point for point are parallel.")
    W(6, "Because the treaty's language was _______, each country could claim that it had kept the agreement while doing exactly as it pleased.",
      "vague", "precise|opp", "formal|word", "lengthy|word",
      "Wording loose enough for any reading is vague.")
    W(7, "The senator's support for the bill was _______ at best: she voted for it but refused to speak in its favor or ask others to back it.",
      "lukewarm", "fervent|opp", "secret|unsup", "decisive|opp",
      "Voting for a bill but doing nothing more to help it is lukewarm support.")
    W(5, "Unlike its noisy neighbor, the forest's second waterfall is _______, falling so gently over the rocks that hikers often pass it without noticing.",
      "unobtrusive", "thunderous|opp", "dangerous|irr", "ancient|word",
      "Something hikers pass without noticing does not draw attention: unobtrusive.")
    W(6, "The editor asked the writer to _______ her article, cutting it from 3,000 words to 1,200 without losing any of its main points.",
      "condense", "expand|opp", "publish|word", "translate|word",
      "Cutting length while keeping the main points is condensing.")
    W(6, "The beetle's shell is so _______ that it can survive being stepped on by a person, a strength that has interested engineers who design protective gear.",
      "resilient", "brittle|opp", "colorful|irr", "smooth|word",
      "Surviving being stepped on shows a resilient shell.")
    W(7, "Far from being _______, the historian's conclusions rest on decades of work in archives across three continents.",
      "hasty", "thorough|opp", "popular|irr", "original|word",
      "'Far from' requires the opposite of decades of careful work: hasty.")
    W(5, "The festival has become so popular that its organizers now _______ the number of tickets sold each day to keep the grounds from becoming overcrowded.",
      "limit", "increase|opp", "advertise|word", "forget|irr",
      "Preventing overcrowding means capping, or limiting, ticket sales.")
    W(6, "Although the professor's lectures were _______, packed with dates and names, students praised her office hours, where she explained ideas patiently and clearly.",
      "dense", "sparse|opp", "brief|word", "amusing|tone",
      "Lectures packed with facts are dense, which contrasts with the clear, patient office hours.")
    W(7, "The company's annual report _______ its losses, mentioning them only in a short footnote near the end of a long document full of good news.",
      "downplayed", "exaggerated|opp", "explained|word", "corrected|unsup",
      "Burying losses in a footnote among good news is downplaying them.")
    W(5, "The coach's instructions were _______: run three laps, stretch for ten minutes, then meet at the north field.",
      "explicit", "confusing|opp", "optional|word", "unusual|irr",
      "Instructions that spell out each step are explicit.")
    W(6, "The new law is meant to _______ older apartment buildings, requiring owners to repair roofs and wiring that might otherwise be left to decay.",
      "safeguard", "demolish|opp", "describe|word", "advertise|irr",
      "Requiring repairs to stop decay protects, or safeguards, the buildings.")
    W(6, "The novelist's later books are more _______ than her early ones; where her first novels ended with weddings, her last ones end with funerals and lost fortunes.",
      "somber", "cheerful|opp", "popular|irr", "lengthy|word",
      "Funerals and loss replacing weddings mark a more somber tone.")
    W(7, "The two scientists' findings are not _______; one study measured adult fish, the other measured young fish, so the results cannot simply be set side by side.",
      "comparable", "accurate|word", "recent|irr", "surprising|tone",
      "Results from different groups that cannot be set side by side are not comparable.")
    W(5, "The mayor's speech was _______, lasting only three minutes but covering every point the audience had come to hear.",
      "concise", "rambling|opp", "angry|tone", "dull|word",
      "Covering everything in three minutes is being concise.")
    W(7, "Many readers found the poet's early work _______, full of references to obscure myths and private jokes that only her closest friends could understand.",
      "impenetrable", "accessible|opp", "cheerful|tone", "popular|irr",
      "Work full of obscure references that few can understand is impenetrable.")
    return e.items


def transitions() -> list[dict]:
    e = Entries("RW-EOI-01", "RW-EOI1", 6728, start=300)

    def T(d: int, text: str, ok: str, w1: str, w2: str, w3: str, expl: str) -> None:
        assert "_______" in text
        e.add(d, TRN, ok, [(w1, "rel"), (w2, "rel"), (w3, "rel")], expl, stimulus=text)

    T(4, "The town's only bakery closed in March. _______ residents now drive twenty minutes to buy fresh bread.",
      "As a result,", "In contrast,", "For example,", "Similarly,", "The long drive is a consequence of the closing.")
    T(5, "Honeybees can see ultraviolet light, which humans cannot. _______ many flowers that look plain to us show bright ultraviolet patterns that guide bees to their nectar.",
      "Thus,", "However,", "Likewise,", "Previously,", "The hidden patterns matter because bees can see ultraviolet light.")
    T(5, "The city's newest library is built mostly of wood. _______ its frame, floors and even its elevator shafts are made from timber grown in nearby forests.",
      "In fact,", "However,", "Consequently,", "Meanwhile,", "The second sentence intensifies the first with striking detail.")
    T(6, "Most deserts are hot. _______ the Gobi Desert has some of the coldest winters on Earth, with temperatures that can fall below minus 40 degrees Celsius.",
      "However,", "Therefore,", "Similarly,", "For instance,", "The Gobi contrasts with the usual hot desert.")
    T(5, "Spiders are often feared as pests. _______ they eat large numbers of insects that damage crops and spread disease.",
      "Actually,", "Similarly,", "As a result,", "Next,", "The second sentence corrects the impression given by the first.")
    T(6, "The museum wanted to reach visitors who cannot travel. _______ it photographed every object in its collection and put the images online for free.",
      "To that end,", "In contrast,", "Likewise,", "Nevertheless,", "Photographing the collection is the step taken toward the stated goal.")
    T(6, "Some critics call the director's films slow. _______ her movies often linger on a single scene for minutes at a time. Yet audiences say these long scenes are what make the endings so powerful.",
      "Admittedly,", "Therefore,", "In contrast,", "Similarly,", "The writer concedes the critics' point before answering it with 'Yet'.")
    T(5, "Early cameras needed exposures of several minutes. _______ people in old photographs rarely smile, since holding a smile that long was difficult.",
      "Hence,", "Conversely,", "Meanwhile,", "Instead,", "The lack of smiles follows from the long exposures.")
    T(6, "The cheetah is the fastest land animal, able to reach about 110 kilometers per hour. _______ it can hold that speed for only about 30 seconds before it must rest.",
      "Even so,", "Thus,", "Similarly,", "In addition,", "The limit on how long it can run cuts against the impressive top speed.")
    T(7, "Engineers first tested the new bridge design with a small model in a wind tunnel. _______ they built a larger model outdoors to see how it handled real storms. Only then did construction begin.",
      "Next,", "Instead,", "Conversely,", "Nonetheless,", "The outdoor model is the second step in a sequence.")
    T(5, "Some plants protect themselves with thorns. _______ others produce bitter chemicals that make their leaves unpleasant to eat.",
      "Similarly,", "Therefore,", "Previously,", "In other words,", "Bitter chemicals are another, parallel form of defense.")
    T(6, "The festival used to take place in the town square. _______ it outgrew that space and moved to the larger fairground by the river.",
      "Eventually,", "For example,", "Conversely,", "In addition,", "Outgrowing the square happened later in time.")
    T(7, "Many people believe that goldfish have three-second memories. _______ experiments show that goldfish can learn to press a lever for food and remember the trick for months.",
      "On the contrary,", "Similarly,", "Accordingly,", "Next,", "The experiments directly reverse the common belief.")
    T(6, "The village has no high school. _______ teenagers take a bus each morning to a school in the next town.",
      "As a result,", "Similarly,", "Nevertheless,", "For example,", "Taking a bus to another town follows from having no local high school.")
    T(7, "The novel was rejected by eleven publishers. _______ it went on to sell more than two million copies after a small press finally printed it.",
      "Nevertheless,", "Consequently,", "Likewise,", "In other words,", "Great sales came despite the rejections.")
    T(5, "Bamboo is a grass, not a tree. _______ some species can grow taller than many trees, reaching heights of 30 meters.",
      "Still,", "Therefore,", "In other words,", "Likewise,", "Great height contrasts with its being a grass.")
    T(6, "The study found that students who slept more earned higher grades. _______ students who slept at least eight hours scored, on average, ten points higher on final exams.",
      "Specifically,", "However,", "Meanwhile,", "Instead,", "The second sentence gives the precise figures behind the general finding.")
    T(7, "In the 1800s, the town's economy depended on its silver mine. _______ when the mine closed in 1893, most residents left within a few years.",
      "Not surprisingly,", "Conversely,", "In other words,", "Likewise,", "Given the town's dependence on the mine, residents leaving after it closed is to be expected.")
    return e.items


def quantitative() -> list[dict]:
    e = Entries("RW-IAI-03", "RW-IAI3", 6712, start=300)
    for maker, n in ((iai3.rise, 4), (iai3.every, 4), (iai3.share, 3), (iai3.exception, 3)):
        made, k = 0, 7
        while made < n:
            made += maker(e, k)
            k += 1
            if k > 300:
                raise RuntimeError(maker.__name__)
    return e.items


def boundaries() -> list[dict]:
    e = Entries("RW-SEC-01", "RW-SEC1", 6744, start=420)

    def B(d: int, text: str, ok: str, w1: str, w2: str, w3: str, expl: str) -> None:
        assert "_______" in text
        e.add(d, CONV, ok, [(w, "punct") for w in (w1, w2, w3)], expl, stimulus=text)

    B(5, "The bridge was finished in _______ it opened to traffic the following spring.",
      "1932;", "1932,", "1932", "1932, and,", "Two independent clauses need a semicolon; a comma alone is a splice.")
    B(6, "The garden grows three kinds of _______ basil, mint and thyme.",
      "herbs:", "herbs;", "herbs,", "herbs, such as:", "A colon after a complete clause introduces the list.")
    B(5, "The student who won the science _______ plans to study chemistry.",
      "prize", "prize,", "prize;", "prize:", "'Who won the science prize' identifies the student, so no mark separates it from the verb.")
    B(6, "Mount Kessa, the tallest peak in the _______ is covered in snow for eight months a year.",
      "range,", "range", "range;", "range:", "The appositive opened with a comma, so it closes with one.")
    B(7, "The band toured for two _______ a schedule that took its members to forty cities.",
      "years,", "years;", "years.", "years, and", "'A schedule that...' is a phrase, so a comma attaches it; a semicolon or period would leave a fragment, and 'and' needs a clause after it.")
    B(5, "The river is wide and _______ crossing it requires a boat.",
      "deep, so", "deep so,", "deep; so,", "deep, so,", "A comma before 'so' joins two independent clauses; no comma follows 'so'.")
    B(6, "The festival draws visitors from Oslo, Norway; Lund, _______ and Aarhus, Denmark.",
      "Sweden;", "Sweden,", "Sweden:", "Sweden", "List items that contain commas are separated by semicolons.")
    B(6, "The chef's advice to new cooks was _______ taste everything before you serve it.",
      "simple:", "simple, and", "simple,", "simple, it was", "A colon after a complete clause introduces the advice; 'and' or a comma alone cannot join the imperative clause.")
    B(5, "Before the storm _______ the farmers moved their cattle to higher ground.",
      "arrived,", "arrived;", "arrived:", "arrived.", "A comma follows an introductory dependent clause.")
    B(7, "The museum's newest painting, a portrait of the city's first _______ was donated by her great-granddaughter.",
      "mayor,", "mayor", "mayor;", "mayor—", "The appositive opened with a comma, so it must close with a comma.")
    B(6, "The trail is steep in _______ hikers should allow at least four hours to reach the top.",
      "places;", "places,", "places", "places, and,", "Two independent clauses need a semicolon.")
    B(5, "The scientists measured the lake's temperature every _______ for ten years.",
      "morning", "morning,", "morning;", "morning:", "Nothing separates the verb phrase from 'for ten years'.")
    B(7, "Many early films have been _______ the reels were made of a material that crumbles with age.",
      "lost because", "lost, because,", "lost; because", "lost. Because", "'Because' begins a dependent clause that completes the sentence; no punctuation is needed before it.")
    return e.items


def central() -> list[dict]:
    e = Entries("RW-IAI-01", "RW-IAI1", 6711, start=400)

    def C(d: int, stim: str, stem: str, ok: str, w1: str, w2: str, w3: str, expl: str) -> None:
        e.add(d, stem, ok, [_w(w) for w in (w1, w2, w3)], expl, stimulus=stim)

    C(5, "In the town of Arlo, an old railway line was turned into a walking path in 2015. Since then, cafés and bike shops have opened along the path, "
         "and the number of people walking to work has doubled. Residents who once saw the empty tracks as an eyesore now call the path the heart of the town.",
      MAIN, "Arlo's new path on an old railway line has improved the town.",
      "Arlo's residents want the railway line to be rebuilt for trains.|opp",
      "Most people in Arlo drive to work rather than walking or cycling.|opp",
      "Cafés and bike shops in Arlo were struggling before 2015.|unsup",
      "Businesses, more walking and a changed attitude all show the path's good effects.")
    C(6, "Biologist Hana Sato studies hummingbirds that live high in the Andes. At night, when temperatures drop sharply, the birds enter a state called torpor: "
         "their body temperature falls by as much as 30 degrees Celsius and their heart rate slows. Sato found that this lets them save up to 95 percent of the energy "
         "they would otherwise spend staying warm.",
      MAIN, "Mountain hummingbirds save energy at night by entering a cold, slowed state.",
      "Hummingbirds in the Andes cannot survive cold nights without help from humans.|unsup",
      "Sato is the first scientist to have studied birds that live in the Andes.|unsup",
      "Hummingbirds spend more energy at night than during the day.|opp",
      "The text describes torpor and the energy it saves.")
    C(6, "When the composer Lia Vos wrote her first symphony, critics called it too simple. Vos replied that she wanted music anyone could hum on the way home. "
         "Decades later, the symphony is among the most performed works of its time, and its main theme is used in films and advertisements.",
      DETAIL.format(q="why did Vos write music that critics called simple?"),
      "She wanted music that ordinary listeners could remember.",
      "She wanted her music to be used in films and advertisements.|unsup",
      "She had not yet learned how to write more complicated music.|unsup",
      "She wanted to show that critics did not understand symphonies.|unsup",
      "Vos says she wanted music anyone could hum on the way home.")
    C(7, "Historians once thought that ancient farmers in the Seren Valley simply cleared forests to plant crops. New studies of pollen in lake mud suggest a more careful "
         "practice. The farmers seem to have kept groves of nut trees standing between their fields and burned small patches in rotation, so that the forest and farms "
         "existed side by side for centuries.",
      MAIN, "Seren Valley farmers seem to have managed, not just cleared, the forests.",
      "Seren Valley farmers burned down all of the valley's forests to make room for crops.|opp",
      "Pollen in lake mud is the only reliable evidence of how ancient people farmed.|ovr",
      "The nut trees in the Seren Valley were planted by farmers who arrived later.|unsup",
      "The new evidence replaces 'simply cleared' with careful management.")
    C(5, "The Dunmore Free Clinic opens every Saturday in a church hall. Volunteer doctors and nurses see about 60 patients each week, most of whom have no health insurance. "
         "The clinic also gives out medicine at no cost.",
      DETAIL.format(q="who are most of the clinic's patients?"),
      "People who do not have health insurance.",
      "Doctors and nurses who volunteer at the clinic.|misread",
      "Members of the church that hosts the clinic.|unsup",
      "People who work on Saturdays.|unsup",
      "The text says most patients have no health insurance.")
    C(6, "For years, the island of Tora imported almost all its food. In 2016, the government began paying farmers to grow vegetables on unused land. "
         "Today, about 40 percent of the vegetables eaten on Tora are grown there, and food prices on the island have fallen.",
      MAIN, "Paying local farmers has made Tora rely less on imported food.",
      "Tora now grows all of the food that its people eat.|ovr",
      "Food prices on Tora rose sharply after 2016.|opp",
      "Most farmers on Tora stopped growing vegetables in 2016.|opp",
      "Local vegetables now make up 40 percent, and prices fell.")
    C(7, "The poet Ren Alder wrote almost every poem in the same small room, which looked out on a brick wall. Visitors were often surprised that a poet so famous "
         "for describing landscapes had such a view. Alder explained that the wall freed her to imagine places rather than copy them.",
      DETAIL.format(q="why did Alder value her view of a brick wall?"),
      "It let her imagine places instead of copying what she saw.",
      "It reminded her of the city where she had grown up as a young child.|unsup",
      "It was the only view she could afford during most of her career.|unsup",
      "It inspired the many poems she wrote about walls and buildings.|opp",
      "Alder says the wall freed her to imagine places rather than copy them.")
    C(5, "The giant kelp that grows off the coast of Port Ena can grow up to 60 centimeters a day. Its tall stalks form underwater forests that shelter fish, "
         "seals and sea otters. Divers come from around the world to swim among them.",
      MAIN, "Port Ena's fast-growing kelp shelters sea life and draws divers.",
      "Divers from around the world have damaged the kelp forests near Port Ena.|unsup",
      "Giant kelp is the fastest-growing plant on land or in the sea.|ovr",
      "Sea otters near Port Ena eat most of the kelp that grows there.|unsup",
      "The text covers the kelp's growth, the life it shelters and the divers.")
    C(6, "Psychologist Omar Haddad asked volunteers to solve puzzles either alone or while a stranger watched silently. Volunteers solved easy puzzles faster when watched, "
         "but solved hard puzzles more slowly. Haddad suggests that being watched helps with tasks people already do well and hurts with tasks they find difficult.",
      MAIN, "Being watched helps on easy tasks but hurts on hard ones.",
      "Being watched always makes people solve puzzles more slowly.|ovr",
      "Most volunteers preferred to solve puzzles while being watched.|unsup",
      "Hard puzzles are solved faster than easy puzzles by most people.|irr",
      "The result splits by difficulty, as Haddad's conclusion states.")
    C(7, "The town of Wen once had a factory that made pianos. When the factory closed in 1975, many of its workers stayed and opened small repair shops. "
         "Today, Wen is known across the country as the place to send an old piano that needs fixing, and young people train there to learn the craft.",
      MAIN, "A closed factory's skilled workers made Wen a piano-repair center.",
      "Wen's piano factory reopened after its workers opened small repair shops.|unsup",
      "Young people leave Wen because it offers few chances to learn a trade.|opp",
      "Most pianos made in Wen's factory were sold to customers in other countries.|unsup",
      "The workers' skills became a repair industry that now trains others.")
    return e.items


def inferences() -> list[dict]:
    e = Entries("RW-IAI-04", "RW-IAI4", 6722, start=320)

    def N(d: int, stim: str, ok: str, w1: str, w2: str, w3: str, expl: str) -> None:
        assert stim.endswith("_______"), stim[-30:]
        e.add(d, INFER, ok, [_w(w) for w in (w1, w2, w3)], expl, stimulus=stim)

    N(5, "Researchers placed bird feeders in two parks. In Park A, the feeders hung near thick bushes; in Park B, they hung in open lawn. Birds visited the Park A "
         "feeders three times as often. Since hawks hunt over open ground, the researchers concluded that the birds _______",
      "preferred feeders near cover from hawks.",
      "preferred the type of seed that was offered in Park A.|unsup",
      "were not affected by the presence of hawks in either park.|opp",
      "visited open lawns more often than areas with bushes.|opp",
      "Cover from hawks explains the preference for feeders near bushes.")
    N(6, "In the city of Holm, schools that started at 8:30 a.m. instead of 7:30 a.m. saw student absences fall by a fifth. Students at the later-starting schools also "
         "reported sleeping about 40 minutes more each night. These results suggest that _______",
      "extra sleep may explain the drop in absences.",
      "students at the earlier schools went to bed later each night.|unsup",
      "starting school later causes students to earn lower grades.|unsup",
      "the time school starts has no effect on student attendance.|opp",
      "Later starts brought more sleep and fewer absences, linking the two.")
    N(7, "Pottery shards found at the ancient port of Sela come from at least nine regions around the sea. But nearly all the shards from before 500 BCE come from "
         "just two nearby regions. This pattern suggests that around 500 BCE, Sela _______",
      "began trading with many more regions.",
      "stopped trading with the two regions closest to it.|unsup",
      "began making most of its own pottery from local clay.|unsup",
      "lost most of its trade with places around the sea.|opp",
      "Shards from many regions appear only after 500 BCE, showing wider trade.")
    N(5, "A grocery store moved its fruit from the back of the store to the entrance. Fruit sales rose by 30 percent, though prices did not change. "
         "The store's managers concluded that _______",
      "placement can affect how much fruit people buy.",
      "shoppers bought more fruit because its price had dropped.|opp",
      "shoppers at the store do not like fruit very much.|unsup",
      "the store sold less fruit than any other store nearby.|unsup",
      "Only the location changed, so placement drove the rise.")
    N(6, "Linguists noticed that older residents of the island of Ferro use many words borrowed from Portuguese, while younger residents use far fewer. "
         "Ferro's Portuguese trading post closed in 1960. This suggests that the borrowed words _______",
      "faded after contact with Portuguese traders ended.",
      "were first brought to Ferro by younger residents after 1960.|opp",
      "are now used more often by young people than by old people.|opp",
      "came from English rather than from Portuguese traders.|unsup",
      "Use fades in younger speakers after contact ended in 1960.")
    N(7, "Wildlife cameras in the Tamsin Forest recorded deer avoiding a clearing for weeks after a wolf was seen there, even though the wolf did not return. "
         "Grass in the clearing grew noticeably taller during those weeks. These observations suggest that wolves can affect plants _______",
      "even without hunting, simply by changing where deer feed.",
      "only by killing large numbers of the deer that eat them.|opp",
      "by eating grass themselves when deer are hard to find.|unsup",
      "less than they affect any other animals in the forest.|unsup",
      "The wolf never returned, yet fear moved the deer and the grass grew.")
    N(5, "Two groups of runners trained for a race. One group ran on soft forest trails; the other ran on city pavement. Both groups ran the same distances each week, "
         "but the trail runners had half as many injuries. This suggests that _______",
      "running surface may affect how often runners are injured.",
      "trail runners trained for many more hours each week.|opp",
      "city runners finished the race faster than trail runners.|irr",
      "running on pavement prevents injuries in most runners.|opp",
      "Distance was the same, so the surface likely made the difference.")
    N(6, "The Orin Theater sold out every show for its first season. In its second season, after ticket prices doubled, about half the seats went unsold. "
         "The theater's other costs and its shows stayed about the same. The drop in attendance was therefore most likely due to _______",
      "the higher price of tickets.",
      "a decline in the quality of the shows.|opp",
      "a rise in the theater's other costs.|opp",
      "a new theater opening in the town.|unsup",
      "The shows and costs stayed the same; only prices changed.")
    N(7, "Historians studying the letters of 18th-century sailors found that letters written at sea mention scurvy often until about 1795, then almost never. "
         "Ship records show that from 1795, sailors were given a daily ration of lemon juice. Since lemon juice contains vitamin C, the records suggest that _______",
      "the lemon juice ration likely helped prevent scurvy.",
      "sailors stopped writing letters while they were at sea after 1795.|unsup",
      "scurvy became more common among sailors who drank lemon juice.|opp",
      "ships after 1795 made much shorter voyages than earlier ships.|unsup",
      "Scurvy mentions vanish when the vitamin C ration begins.")
    N(4, "Bats that hunt insects use echoes to find their prey. Some moths can hear bats' calls, and when they do, they suddenly drop toward the ground. "
         "This behavior most likely helps the moths _______",
      "escape from hunting bats.",
      "find food that is lying on the ground.|unsup",
      "signal to other moths nearby.|unsup",
      "attract bats to the area.|opp",
      "Dropping when a bat calls is an escape response.")
    return e.items


def cross() -> list[dict]:
    e = Entries("RW-CAS-03", "RW-CAS3", 6702, start=300)

    def X(d: int, t1: str, t2: str, stem: str, ok: str, w1: str, w2: str, w3: str, expl: str) -> None:
        e.add(d, stem, ok, [_w(w) for w in (w1, w2, w3)], expl, stimulus=f"Text 1\n{t1}\n\nText 2\n{t2}")

    X(6, "Many city planners believe that adding bike lanes hurts the shops along a street, because drivers who can no longer park there will shop elsewhere. "
         "For this reason, the town of Ellis rejected a plan for bike lanes on its main shopping street in 2019.",
      "When the city of Varo added bike lanes to Kent Street and removed half its parking spaces, shop owners expected sales to fall. A year later, sales had risen "
         "by 12 percent. Surveys found that people arriving by bike visited the street more often than drivers did, though they spent a little less on each trip.",
      RESPOND, "By pointing to a case where shops did better, not worse, after bike lanes were added.",
      "By agreeing that bike lanes hurt shops, since cyclists spend less on each trip than drivers.|opp",
      "By arguing that Ellis should have removed all of its parking spaces in 2019.|ovr",
      "By suggesting that drivers in Varo shopped at Kent Street more often than before.|unsup",
      "Varo's sales rose, contradicting the belief that bike lanes hurt shops.")
    X(7, "Scholars have long described the medieval poet Aldis as a lonely genius who worked in isolation. Her poems, they note, seldom mention other writers, "
         "and few letters to or from her survive.",
      "A recently found account book from Aldis's town lists payments she made to a copyist, a bookbinder and two other poets for 'reading and advice.' "
         "Such records suggest that, whatever her poems say, Aldis worked within a circle of people who helped shape her writing.",
      RESPOND, "By arguing that new evidence shows Aldis was not as isolated as scholars have claimed.",
      "By agreeing that Aldis worked alone, since her poems seldom mention any other writers.|opp",
      "By arguing that Aldis's poems were actually written by the two other poets she paid.|ovr",
      "By suggesting that Aldis's letters were lost when the account book was found.|unsup",
      "The payments for reading and advice show a circle around her.")
    X(5, "Coral reefs that have been bleached by warm water can recover, but only if temperatures return to normal within a few weeks. Longer heat waves "
         "usually kill most of the coral.",
      "Marine biologist Teo Lund found that some corals on the Ferra Reef survived a heat wave that lasted three months. These corals contained a type of algae "
         "that tolerates heat better than the algae found in most corals.",
      RELATION, "Text 2 describes an exception to the general pattern described in Text 1.",
      "Text 2 gives the cause of the heat waves that Text 1 describes.|unsup",
      "Text 2 argues that Text 1's description of coral bleaching is entirely wrong.|ovr",
      "Text 2 repeats Text 1's claim using a different reef as an example.|rev",
      "The Ferra corals survived a long heat wave, unlike most coral.")
    X(6, "Studies of school gardens show that students who grow vegetables are more willing to eat them. Children who have planted and cared for carrots, "
         "for instance, are far more likely to try carrots at lunch.",
      "Teacher Rosa Mendez started a garden at her school in 2020. She found that students who worked in it ate more vegetables, and they also asked more questions in science class "
         "and talked more about where food comes from.",
      SHARED, "Working in a school garden can change how students think about vegetables.",
      "School gardens are too expensive for most schools to build and maintain.|unsup",
      "Students should spend more time in gardens than in science classes.|ovr",
      "Children rarely try new vegetables, even after growing them.|opp",
      "Both texts show gardening making students more open to vegetables.")
    return e.items
