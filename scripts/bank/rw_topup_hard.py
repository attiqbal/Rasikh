"""Top-up batch 4: harder Words in context (RW-CAS-01) and Standard English Conventions (RW-SEC-01, RW-SEC-02).

Written 2026-11-03 after the bank coverage audit found no hard Words in context items and one hard Boundaries item.
Words in context: precise academic vocabulary where the wrong options are near-synonyms or fit only part of the
context. Conventions: the patterns that separate strong students (long subjects, interrupted clauses, colons after
complete clauses, supplements, modifiers far from their noun, plural possessives). Invented content throughout.
All drafts; they need an independent blind solve and human review.
"""
from rw_build import CONV, WIC, Entries


def _w(s: str) -> tuple[str, str]:
    text, code = s.rsplit("|", 1)
    return text, code


def words() -> list[dict]:
    e = Entries("RW-CAS-01", "RW-CAS1", 5801, start=200)

    def W(d, text, ok, w1, w2, w3, expl):
        e.add(d, WIC, ok, [_w(w) for w in (w1, w2, w3)], expl, stimulus=text)

    W(6, "Critics expected the composer's late quartets to be austere, but the works proved _______: each movement shifts mood so often that listeners struggle to settle into any one feeling.",
      "mercurial", "monotonous|opp", "solemn|tone", "derivative|word",
      "'Shifts mood so often' describes something mercurial, changing quickly and unpredictably.")
    W(6, "The historian's account is careful not to _______ the evidence: where the letters are silent, she says so, rather than filling the gap with guesses.",
      "embellish", "examine|word", "dismiss|word", "preserve|word",
      "Filling gaps with guesses would add to, or embellish, the evidence; she refuses to.")
    W(5, "Although the senator's speech was meant to calm the crowd, its _______ tone, full of accusations and threats, only made the protesters angrier.",
      "belligerent", "conciliatory|opp", "hesitant|tone", "whimsical|tone",
      "Accusations and threats make the tone belligerent; 'conciliatory' is what the speech was meant to be.")
    W(7, "Far from being _______, the botanist's notebooks are models of order: each specimen is numbered, dated and cross-referenced to the map on which it was found.",
      "haphazard", "meticulous|opp", "voluminous|word", "obscure|word",
      "'Far from' requires the opposite of 'models of order'.")
    W(6, "The new evidence does not overturn the theory, but it does _______ it, showing that the effect holds only in cold climates.",
      "qualify", "confirm|ovr", "refute|ovr", "obscure|word",
      "Limiting a theory to certain conditions is qualifying it, short of confirming or refuting it.")
    W(5, "Rather than offering a single explanation, the report remains _______ about the cause of the decline, presenting three possibilities without favoring any.",
      "agnostic", "adamant|opp", "indifferent|tone", "misleading|unsup",
      "Presenting possibilities without favoring one is being agnostic about the cause.")
    W(6, "The architect's design is _______ in the best sense: it borrows freely from Japanese, Moroccan and Scandinavian traditions and combines them into something new.",
      "eclectic", "provincial|opp", "austere|word", "conventional|opp",
      "Drawing from many traditions is eclectic.")
    W(7, "The committee's report was so _______ that readers on both sides of the debate claimed it supported their position.",
      "equivocal", "partisan|opp", "exhaustive|word", "succinct|word",
      "A report both sides can claim is open to more than one reading: equivocal.")
    W(5, "Researchers found that the drug's benefits were _______: patients improved quickly, but within a month most had returned to their earlier condition.",
      "transient", "cumulative|opp", "negligible|opp", "inherent|word",
      "Benefits that disappear within a month are transient.")
    W(6, "Although she had little formal training, the self-taught engineer displayed a(n) _______ grasp of mechanics that impressed even university professors.",
      "intuitive", "rudimentary|opp", "theoretical|word", "tenuous|opp",
      "'Although little training' contrasts with an impressive natural understanding: intuitive.")
    W(7, "The novelist's prose is deliberately _______, its long sentences winding through clause after clause before reaching their point.",
      "circuitous", "terse|opp", "lucid|word", "colloquial|word",
      "Sentences that wind before reaching their point are circuitous.")
    W(5, "The mayor's plan to close the library was met with such widespread _______ that she withdrew it within a week.",
      "opposition", "approval|opp", "confusion|word", "curiosity|word",
      "Withdrawing the plan fits strong opposition.")
    W(6, "Early reviewers _______ the film as a minor comedy, but later critics recognized it as one of the decade's most inventive works.",
      "dismissed", "celebrated|opp", "analyzed|word", "promoted|opp",
      "'But later critics recognized' contrasts with an early low opinion: dismissed.")
    W(6, "Unlike her predecessors, who changed policies frequently, the new director favored _______, keeping existing programs largely intact.",
      "continuity", "innovation|opp", "austerity|word", "secrecy|word",
      "Keeping programs intact, unlike frequent change, is continuity.")
    W(7, "The study's sample was small and drawn from a single school, so its authors were right to treat their conclusions as _______ rather than definitive.",
      "provisional", "conclusive|opp", "arbitrary|word", "redundant|word",
      "A small sample calls for conclusions held provisionally, set against 'definitive'.")
    W(5, "The two species look nearly identical, but their songs are so _______ that birdwatchers can tell them apart at once by ear.",
      "distinct", "similar|opp", "melodic|word", "faint|word",
      "Telling them apart at once by ear requires clearly different songs.")
    W(6, "The diplomat was known for her _______: she could deliver unwelcome news in a way that rarely gave offense.",
      "tact", "bluntness|opp", "ambition|word", "stamina|word",
      "Delivering bad news without offense is tact.")
    W(7, "Some scholars argue that the poet's apparent simplicity is _______, a carefully built surface that conceals intricate patterns of sound and allusion.",
      "deceptive", "genuine|opp", "accidental|opp", "excessive|word",
      "A simplicity that conceals intricacy is deceptive.")
    W(5, "The bridge's designers had to _______ two competing demands: the structure needed to be strong enough for heavy trucks yet light enough not to overload the old foundations.",
      "reconcile", "ignore|opp", "exaggerate|word", "postpone|word",
      "Meeting two competing demands at once is reconciling them.")
    W(6, "Because the archive's records are _______, with whole decades missing, historians must piece together the town's past from letters and newspapers.",
      "fragmentary", "comprehensive|opp", "illegible|word", "recent|word",
      "Records with whole decades missing are fragmentary.")
    W(4, "The new bus route has been a clear success: ridership has more than doubled since it _______ last spring.",
      "launched", "ended|opp", "stalled|opp", "shrank|opp",
      "A route that has existed since last spring was launched then.")
    W(5, "The chef's menu changes with the seasons, so dishes are _______ by whatever local farms are harvesting that month.",
      "dictated", "prevented|opp", "concealed|word", "imitated|word",
      "The farms' harvest determines, or dictates, the dishes.")
    W(6, "Though the treaty was signed with great ceremony, it proved _______: within two years, both nations had broken several of its terms.",
      "fragile", "durable|opp", "popular|word", "elaborate|word",
      "A treaty broken within two years proved fragile.")
    W(7, "The economist's model is _______, relying on just three variables, yet it predicts prices about as well as models with dozens.",
      "parsimonious", "convoluted|opp", "speculative|word", "outdated|word",
      "Using few variables is parsimonious; the 'yet' contrasts simplicity with strong results.")
    W(5, "The documentary does not take sides; instead, it gives an _______ account of the dispute, letting each group explain its position in its own words.",
      "evenhanded", "impassioned|tone", "abbreviated|word", "imaginative|word",
      "Not taking sides is evenhanded.")
    W(6, "The scientist's early findings were met with _______, since they contradicted decades of established research.",
      "skepticism", "acclaim|opp", "indifference|tone", "nostalgia|word",
      "Findings that contradict established research would be doubted.")
    W(4, "To protect the fragile manuscript, the library allows readers to _______ it only while wearing cotton gloves.",
      "handle", "copy|word", "discard|opp", "describe|word",
      "Gloves concern touching, so 'handle'.")
    W(6, "The team's success was not the result of a single brilliant player but of a _______ effort in which every member played a part.",
      "collective", "solitary|opp", "hesitant|word", "sporadic|word",
      "'Every member played a part' describes a collective effort.")
    W(7, "Far from being a recent invention, the practice of recycling paper is _______, with records of it dating back more than a thousand years.",
      "venerable", "novel|opp", "controversial|word", "efficient|word",
      "A practice over a thousand years old is venerable; 'novel' is what 'far from' rules out.")
    W(5, "The witness's account was _______ by security footage, which showed exactly the events she had described.",
      "corroborated", "contradicted|opp", "dramatized|word", "anticipated|word",
      "Footage showing the same events confirms, or corroborates, the account.")
    W(6, "Although the island is _______ today, archaeologists have found remains of a busy trading town that thrived there for centuries.",
      "uninhabited", "crowded|opp", "prosperous|opp", "accessible|word",
      "'Although' contrasts today's island with a once-busy town, so it is now empty.")
    W(6, "The playwright's dialogue is admired for its _______: characters say a great deal in very few words.",
      "economy", "verbosity|opp", "formality|word", "obscurity|word",
      "Saying much in few words is economy.")
    W(7, "Rather than resolving the debate, the new fossil has _______ it, since scientists on each side read the bones as support for their own view.",
      "intensified", "settled|opp", "ignored|word", "simplified|opp",
      "Both sides claiming support makes the debate sharper, not settled.")
    W(5, "The manager's instructions were so _______ that new employees could follow them without asking a single question.",
      "explicit", "vague|opp", "lengthy|word", "informal|word",
      "Instructions needing no questions are explicit.")
    W(6, "The company's profits looked healthy, but auditors found that they _______ a growing debt that the annual report did not mention.",
      "masked", "revealed|opp", "reduced|unsup", "caused|unsup",
      "Healthy profits hiding an unmentioned debt masked it.")
    W(4, "Volunteers at the shelter _______ donated food into boxes so that each family receives the same items.",
      "sort", "waste|opp", "advertise|word", "imagine|word",
      "Putting food into matching boxes is sorting it.")
    W(6, "The essayist's tone is _______ rather than angry; she points out the city's failures with gentle humor instead of outrage.",
      "wry", "furious|opp", "mournful|tone", "reverent|tone",
      "Gentle humor about failures is wry.")
    W(7, "Some linguists consider the dialect _______: its speakers are mostly elderly, and few children are learning it.",
      "endangered", "flourishing|opp", "ancient|word", "standardized|word",
      "Few young speakers put a dialect at risk of disappearing.")
    W(5, "To make the exhibit _______ to young visitors, the museum added hands-on activities and labels written in simple language.",
      "accessible", "forbidden|opp", "expensive|word", "obscure|opp",
      "Simple labels and activities make the exhibit easy to reach and understand.")
    W(6, "The general's memoir is _______ about his own mistakes, admitting errors that his critics had never even noticed.",
      "forthright", "evasive|opp", "boastful|tone", "indifferent|tone",
      "Openly admitting unnoticed errors is forthright.")
    return e.items


def boundaries() -> list[dict]:
    e = Entries("RW-SEC-01", "RW-SEC1", 5803, start=200)

    def B(d, text, ok, w1, w2, w3, expl):
        e.add(d, CONV, ok, [(w, "punct") for w in (w1, w2, w3)], expl, stimulus=text)

    B(6, "The museum's newest exhibit features a rare _______ a fourteenth-century map that shows trade routes across the Sahara.",
      "object:", "object;", "object, and", "object—and",
      "A colon after a complete clause introduces the object it names.")
    B(6, "Marine biologist Ana Ruiz has studied coral reefs for twenty _______ her work has shown that some corals recover from bleaching faster than expected.",
      "years, and", "years,", "years and,", "years",
      "Two independent clauses need a comma plus 'and' (or a period or semicolon); a comma alone is a comma splice.")
    B(7, "The bridge's original designer, engineer Lotte _______ never saw it finished; she died two years before it opened.",
      "Brand,", "Brand", "Brand;", "Brand—",
      "The appositive opened with a comma after 'designer', so it must close with one before the verb.")
    B(5, "Most of the island's residents work in one of two _______ fishing or tourism.",
      "industries:", "industries;", "industries, which:", "industries that",
      "A colon after a complete clause introduces the two industries.")
    B(6, "Researchers expected the drought to harm the meadow's flowers. _______ the flowers bloomed earlier and more heavily than usual.",
      "Instead,", "Instead", "Instead;", "Instead:",
      "An introductory transition is followed by a comma.")
    B(7, "Many of the letters, written in a private code that took historians decades to _______ describe the daily life of a merchant family.",
      "break,", "break", "break;", "break—",
      "The interrupting phrase opened with a comma must close with one; then the subject 'letters' meets its verb 'describe'.")
    B(5, "The violinist practiced the difficult passage for _______ by the night of the concert, she could play it without a single error.",
      "months;", "months,", "months", "months, and,",
      "Two independent clauses can be joined by a semicolon.")
    B(6, "The festival offers something for every _______ concerts, film screenings, cooking classes and a children's parade.",
      "visitor:", "visitor,", "visitor;", "visitor, such as:",
      "A colon follows the complete clause to introduce the list.")
    B(7, "The novel's narrator never names the city where the story takes _______ readers have long guessed that it is Lisbon.",
      "place, though", "place though,", "place, though,", "place; though",
      "A comma before the subordinating word 'though' joins the clauses; no comma after it.")
    B(5, "Engineers tested the new material in three _______ extreme heat, extreme cold and constant moisture.",
      "conditions:", "conditions;", "conditions, and", "conditions. These were",
      "A colon introduces the list after a complete clause; the period choice leaves a fragment.")
    B(6, "In 1911, the explorer Roald _______ led the first expedition to reach the South Pole.",
      "Amundsen", "Amundsen,", "Amundsen;", "Amundsen:",
      "No punctuation belongs between a subject and its verb.")
    B(7, "The study's authors drew a cautious _______ while the new program seemed to help, they could not rule out other explanations.",
      "conclusion:", "conclusion,", "conclusion", "conclusion, that",
      "A colon after a complete clause introduces the conclusion it names.")
    B(6, "Some of the oldest surviving maps, like those carved on clay tablets in ancient _______ show the world as a flat disk surrounded by water.",
      "Babylon,", "Babylon", "Babylon;", "Babylon:",
      "The 'like' phrase opened with a comma, so it closes with one before the verb 'show'.")
    B(5, "The garden's oldest tree, a cedar planted in _______ still produces cones every autumn.",
      "1850,", "1850", "1850;", "1850:",
      "The appositive 'a cedar planted in 1850' opened with a comma and must close with one.")
    B(7, "The two scientists disagreed about almost _______ the age of the fossils, the climate in which the animals lived and even the meaning of the word 'species.'",
      "everything—", "everything;", "everything, and", "everything, which",
      "A dash can introduce the list that explains 'everything' after a complete clause.")
    B(6, "Wind turbines generate no emissions while _______ however, building them requires steel and concrete, which do.",
      "running;", "running,", "running", "running:",
      "'However' starts a new independent clause, so a semicolon is needed before it.")
    B(5, "The tour guide pointed out the castle's most famous _______ a staircase that winds upward without a central support.",
      "feature:", "feature;", "feature, it is", "feature. Which is",
      "A colon introduces the feature after a complete clause.")
    B(7, "The chemist's notebook, which was rediscovered in a university basement in _______ contains the earliest known description of the reaction.",
      "2019,", "2019", "2019;", "2019—",
      "The nonessential clause begun with a comma must end with one.")
    B(6, "Bamboo is a grass, not a _______ some species can grow almost a meter in a single day.",
      "tree, and", "tree,", "tree and,", "tree",
      "Two independent clauses joined by a comma need a conjunction.")
    B(6, "The poet wrote in three _______ Spanish, Catalan and English, often switching between them in a single poem.",
      "languages:", "languages;", "languages, they were", "languages that were:",
      "A colon follows the complete clause to introduce the list.")
    return e.items


def form() -> list[dict]:
    e = Entries("RW-SEC-02", "RW-SEC2", 5805, start=200)

    def F(d, text, ok, w1, w2, w3, expl):
        e.add(d, CONV, ok, [_w(w) for w in (w1, w2, w3)], expl, stimulus=text)

    F(6, "The collection of letters, diaries and photographs that the family donated to the archive _______ the daily life of a nineteenth-century farm.",
      "documents", "document|agr", "have documented|agr", "are documenting|agr",
      "The subject is the singular 'collection'.")
    F(6, "Neither the coach nor the players _______ expected the storm to delay the final match by three hours.",
      "had", "has|agr", "was|agr", "is|agr",
      "With 'neither... nor', the verb agrees with the nearer subject, 'players'; 'had' works for a plural.")
    F(7, "Each of the three bridges that cross the river _______ its own toll, which is collected by a different company.",
      "charges", "charge|agr", "are charging|agr", "have charged|agr",
      "'Each' is singular.")
    F(6, "Having studied the samples for months, _______",
      "the researchers finally identified the mineral.",
      "the mineral was finally identified by the researchers.|mod",
      "the identification of the mineral was finally made.|mod",
      "it was finally possible to identify the mineral.|mod",
      "The opening phrase must attach to who studied the samples: the researchers.")
    F(5, "The two artists' styles differ sharply: one paints with bold colors, while the other _______ only black ink.",
      "uses", "using|par", "to use|par", "have used|agr",
      "Parallel present-tense verbs: 'paints' and 'uses'.")
    F(7, "The board approved the plan to repair the old theater, to expand its lobby and _______ a café for visitors.",
      "to add", "adding|par", "the addition of|par", "added|par",
      "The list keeps the 'to' form: to repair, to expand and to add.")
    F(6, "By the time the rescue team arrived, the hikers _______ for nearly two days.",
      "had been waiting", "wait|tense", "will wait|tense", "are waiting|tense",
      "Action finished before another past action: past perfect progressive.")
    F(6, "The museum's two founders donated _______ private collections to the city when the museum opened.",
      "their", "its|agr", "his or her|agr", "they're|word",
      "Plural antecedent 'founders' takes 'their'.")
    F(7, "The town's three best-known _______ recipes have been collected in a book sold to raise money for the school.",
      "bakers'", "baker's|agr", "bakers|word", "bakers's|word",
      "Three bakers own the recipes: plural possessive 'bakers''.")
    F(5, "The readings from the sensors _______ that the bridge sways more in winter than in summer.",
      "suggest", "suggests|agr", "is suggesting|agr", "has suggested|agr",
      "The plural subject 'readings' takes the plural 'suggest'.")
    F(6, "Walking along the shore at dawn, _______",
      "Lena spotted a seal resting on the rocks.",
      "a seal was resting on the rocks near Lena.|mod",
      "the rocks held a seal that Lena spotted.|mod",
      "there was a seal that Lena spotted on the rocks.|mod",
      "Lena is the one walking, so she must follow the comma.")
    F(7, "The professor asked that every student _______ the reading before the seminar.",
      "complete", "completes|tense", "completed|tense", "will complete|tense",
      "After 'asked that', the subjunctive base form is used.")
    F(6, "The number of visitors to the national park _______ every year since the new road opened.",
      "has risen", "have risen|agr", "are rising|agr", "rise|agr",
      "'The number' is singular; 'since' calls for the present perfect.")
    F(5, "Unlike the first edition, which was printed on cheap paper, _______",
      "the second edition uses heavy, acid-free paper.",
      "the publisher used heavy, acid-free paper for the second.|mod",
      "heavy, acid-free paper was used for the second edition.|mod",
      "they printed the second edition on heavy paper.|mod",
      "The comparison must be between editions, so 'the second edition' follows.")
    F(7, "Among the items found in the shipwreck _______ a bronze compass and a box of glass beads.",
      "were", "was|agr", "is|agr", "has been|agr",
      "In this inverted sentence the subject is the plural 'a compass and a box'.")
    F(6, "The scientists, along with their assistant, _______ to publish the results next spring.",
      "plan", "plans|agr", "is planning|agr", "has planned|agr",
      "'Along with' does not change the subject; 'scientists' is plural.")
    F(6, "The author's goal is not to entertain readers but _______",
      "to inform them.", "informing them.|par", "she informs them.|par", "for informing them.|par",
      "'Not to entertain but to inform' keeps the parallel form.")
    F(7, "If the city _______ the bike lanes earlier, fewer accidents might have occurred.",
      "had built", "built|tense", "would build|tense", "has built|tense",
      "A past unreal condition uses 'had' plus the past participle.")
    F(5, "The orchestra performs in a hall whose _______ were designed by a famous acoustical engineer.",
      "walls", "wall's|word", "walls'|word", "wall|agr",
      "'Walls' is a plain plural subject of 'were designed'.")
    F(6, "The volunteers all received certificates thanking _______ for the hours they had given.",
      "them", "him|agr", "it|agr", "themselves|word",
      "The plural antecedent 'volunteers' takes the object pronoun 'them'; 'themselves' needs the volunteers as the subject.")
    return e.items
