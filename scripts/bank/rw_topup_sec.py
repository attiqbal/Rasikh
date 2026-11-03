"""Coverage top-up batch 7 (2026-11-03): second pass on Standard English Conventions (RW-SEC-01, RW-SEC-02).

Original sentences on invented or general-knowledge topics. Each item has one blank, and the three wrong options make
the errors students most often make for that pattern. Bands 4 to 7.
"""
from __future__ import annotations

from rw_build import CONV, Entries


def _w(s: str) -> tuple[str, str]:
    text, code = s.rsplit("|", 1)
    return text, code


def boundaries() -> list[dict]:
    e = Entries("RW-SEC-01", "RW-SEC1", 6201, start=300)

    def B(d: int, text: str, ok: str, w1: str, w2: str, w3: str, expl: str) -> None:
        e.add(d, CONV, ok, [(w, "punct") for w in (w1, w2, w3)], expl, stimulus=text)

    B(4, "The ferry crosses the bay four times a _______ in winter, it runs only twice.",
      "day;", "day,", "day", "day, and,", "Two independent clauses: a semicolon joins them; a comma alone is a splice.")
    B(5, "The museum's new wing will house three _______ a gallery of textiles, a reading room and a workshop for restoring paintings.",
      "spaces:", "spaces;", "spaces,", "spaces, which are:", "A colon after a complete clause introduces the list that names the spaces.")
    B(6, "The festival's organizers invited bands from Accra, Ghana; Lagos, _______ and Dakar, Senegal.",
      "Nigeria;", "Nigeria,", "Nigeria:", "Nigeria", "Items that contain commas are separated by semicolons, so 'Nigeria' must be followed by one, matching the others.")
    B(5, "The engineer who designed the subway _______ also planned the city's first bicycle lanes.",
      "map", "map,", "map;", "map—", "'Who designed the subway map' is essential to identify the engineer, so no punctuation separates it from the verb 'planned'.")
    B(6, "Saltwater crocodiles, the largest living _______ can grow to more than six meters long.",
      "reptiles,", "reptiles", "reptiles;", "reptiles—", "The appositive opened with a comma, so it must close with a comma before the verb.")
    B(5, "Many desert plants store water in thick _______ others send roots dozens of meters down to reach groundwater.",
      "leaves, while", "leaves while,", "leaves; while", "leaves, while,", "A comma before 'while' joins the dependent clause; no comma follows 'while'.")
    B(6, "The coach gave the team one piece of advice before the _______ stay calm and trust your training.",
      "final:", "final;", "final,", "final, it was", "A colon after a complete clause introduces the advice it promises.")
    B(7, "The archive holds letters from the city's first _______ most of them written by hand on paper that has yellowed with age.",
      "mayors,", "mayors;", "mayors.", "mayors:", "'Most of them written...' is a phrase, not a clause, so a comma attaches it; a semicolon or period would leave it as a fragment.")
    B(4, "The bakery sells bread, rolls and _______ it does not sell cakes.",
      "pastries, but", "pastries but,", "pastries; but,", "pastries but", "A comma before 'but' joins two independent clauses.")
    B(6, "Researchers found that the bees could recognize human _______ a skill once thought to be limited to mammals and birds.",
      "faces,", "faces;", "faces.", "faces", "A comma introduces the phrase that renames the skill; a semicolon or period would leave a fragment.")
    B(5, "The novel's title comes from a line in an old sea _______ \"The tide will wait for no one.\"",
      "song:", "song;", "song, it is", "song, and", "A colon after a complete clause introduces the quoted line it promises.")
    B(7, "The study had two surprising _______ older trees grew faster than younger ones, and trees near the river grew slowest.",
      "results:", "results;", "results,", "results that", "A colon after a complete clause introduces the two results.")
    B(6, "Some critics, _______ including the reviewer for the city's largest newspaper, praised the play's set design.",
      "however,", "however;", "however", "however:", "'However' interrupts the clause, so it is set off by a pair of commas; the second comma also opens the 'including' phrase.")
    B(5, "The team tested the drone in high winds, heavy rain and freezing _______ it performed well in all three.",
      "temperatures;", "temperatures,", "temperatures", "temperatures, and,", "Two independent clauses need a semicolon (or a period); a comma alone is a splice.")
    B(7, "The river, which once carried timber from the northern _______ now carries mostly tourists in small boats.",
      "forests,", "forests", "forests;", "forests—", "The nonessential clause opened with a comma, so it closes with a comma before the verb 'carries'.")
    B(6, "Before the bridge opened in _______ the only way across the river was a slow cable ferry.",
      "1932,", "1932;", "1932:", "1932.", "An introductory clause is followed by a comma before the main clause.")
    B(4, "My grandmother grew up on a small _______ she still remembers the names of every cow.",
      "farm, and", "farm and,", "farm,", "farm, and,", "Two independent clauses joined by 'and' take a comma before it.")
    B(6, "The architect designed one building in the _______ the city library, which opened in 1971.",
      "city—", "city;", "city", "city, it was", "A dash can introduce the building that is named after the complete clause.")
    B(5, "Octopuses have three _______ two pump blood through the gills, and one pumps it through the rest of the body.",
      "hearts:", "hearts,", "hearts", "hearts, which:", "A colon after a complete clause introduces the explanation of the three hearts.")
    B(7, "The study's lead author, marine biologist Ines _______ spent two winters on the research ship.",
      "Farah,", "Farah", "Farah;", "Farah—", "The appositive that names the author opened with a comma and must close with one before the verb.")
    B(6, "The festival was canceled because of the _______ the organizers have promised to hold it next spring instead.",
      "storm; however,", "storm, however,", "storm however;", "storm; however", "A semicolon joins the clauses, and the transition 'however' takes a comma after it.")
    B(5, "The film was shot in only nineteen _______ the director had to finish before the actors' contracts ran out.",
      "days;", "days,", "days", "days, so,", "Two independent clauses: a semicolon joins them.")
    B(6, "The words \"algebra\" and _______ both come from Arabic.",
      "\"algorithm\"", "\"algorithm,\"", "\"algorithm\";", "\"algorithm\":", "No punctuation belongs between the compound subject and its verb 'come'.")
    B(7, "The researchers asked a simple _______ why do some lakes freeze from the bottom up?",
      "question:", "question;", "question,", "question.", "A colon after a complete clause introduces the question it promises.")
    B(5, "Most of the island's power comes from wind _______ the rest comes from a small solar farm near the airport.",
      "turbines;", "turbines,", "turbines", "turbines, and,", "Two independent clauses: a semicolon joins them.")
    B(6, "The team's newest member, a chemist from _______ joined after the first round of testing.",
      "Lima,", "Lima", "Lima;", "Lima:", "The appositive opened with a comma, so it closes with one before the verb 'joined'.")
    B(4, "The library will be closed on _______ it will reopen on Tuesday morning.",
      "Monday;", "Monday,", "Monday", "Monday, and,", "Two independent clauses: a semicolon joins them.")
    B(6, "The painter mixed her own colors from crushed _______ clay and plant dyes.",
      "minerals,", "minerals;", "minerals:", "minerals and,", "Items in a simple series are separated by commas.")
    B(7, "Only one of the expedition's three _______ the one carrying the cameras, reached the summit.",
      "teams,", "teams", "teams;", "teams:", "The phrase 'the one carrying the cameras' renames 'one' and is set off by a pair of commas.")
    B(5, "The garden's oldest rose dates from _______ when the house was built.",
      "1890,", "1890;", "1890:", "1890.", "A comma sets off the nonessential 'when' clause; a semicolon, colon or period would leave a fragment.")
    return e.items


def form() -> list[dict]:
    e = Entries("RW-SEC-02", "RW-SEC2", 6203, start=300)

    def F(d: int, text: str, ok: str, w1: str, w2: str, w3: str, expl: str) -> None:
        e.add(d, CONV, ok, [_w(w) for w in (w1, w2, w3)], expl, stimulus=text)

    F(5, "The list of approved projects, which the board published on Friday, _______ several plans for new parks.",
      "includes", "include|agr", "are including|agr", "have included|agr", "The subject is the singular 'list'.")
    F(6, "Neither the mayor nor her advisers _______ willing to comment on the report.",
      "were", "was|agr", "is|agr", "has been|agr", "With 'neither... nor', the verb agrees with the nearer subject, the plural 'advisers'.")
    F(4, "Last summer, the twins _______ a lemonade stand and donated the profits to the animal shelter.",
      "ran", "run|tense", "will run|tense", "are running|tense", "'Last summer' sets the action in the past, matching 'donated'.")
    F(6, "The scientist and her students published _______ findings in a journal last spring.",
      "their", "her|agr", "its|agr", "they're|word", "The compound antecedent 'the scientist and her students' is plural.")
    F(5, "Each of the paintings in the exhibit _______ a small card describing its history.",
      "has", "have|agr", "are having|agr", "were having|agr", "'Each' is singular.")
    F(6, "Rowing across the lake at sunrise, _______",
      "the campers saw a heron lift off the water.", "a heron lifted off the water near the campers.|mod",
      "the water was crossed by a heron near the campers.|mod", "there was a heron that the campers saw.|mod",
      "The campers are the ones rowing, so 'the campers' must follow the comma.")
    F(7, "The committee recommended that the city _______ the old fire station into a community center.",
      "convert", "converts|tense", "converted|tense", "will convert|tense", "After 'recommended that', the subjunctive base form is used.")
    F(5, "Unlike most snakes, which lay eggs, _______",
      "boa constrictors give birth to live young.", "the young of boa constrictors are born live.|mod",
      "live young are born to boa constrictors.|mod", "a boa constrictor's young are born live.|mod",
      "The comparison is between kinds of snakes, so 'boa constrictors' must follow the comma.")
    F(6, "The guide told the hikers to fill their water bottles, to check the weather and _______ before leaving.",
      "to tell someone their route", "telling someone their route|par", "they should tell someone their route|par",
      "someone should be told their route|par", "The list keeps the 'to' form: to fill, to check and to tell.")
    F(6, "By the time the concert began, the audience _______ in the rain for almost an hour.",
      "had waited", "waits|tense", "will have waited|tense", "is waiting|tense", "An action finished before another past action takes the past perfect.")
    F(5, "The two _______ notebooks were found in a trunk in the attic.",
      "sisters'", "sister's|agr", "sisters|word", "sisters's|word", "Two sisters own the notebooks: plural possessive 'sisters''.")
    F(7, "There _______, in the back of the cave, a set of handprints and a small carved horse.",
      "were", "was|agr", "is|agr", "has been|agr", "The subject comes after the verb: 'a set of handprints and a small carved horse' is plural.")
    F(6, "The new phone is lighter than _______ and has a longer battery life.",
      "the old one", "the old one's|word", "the old ones|agr", "it's old one|word", "The phone is compared with the old phone ('the old one').")
    F(5, "The orchestra, along with its two guest soloists, _______ on tour next month.",
      "goes", "go|agr", "are going|agr", "have gone|agr", "'Along with' does not change the subject; 'orchestra' is singular.")
    F(6, "If I _______ the train schedule earlier, I would not have missed the last train.",
      "had checked", "checked|tense", "have checked|tense", "would check|tense", "A past unreal condition uses 'had' plus the past participle.")
    F(6, "The coach praised Malik and _______ for their teamwork during the final game.",
      "me", "I|word", "myself|word", "mine|word", "'Malik and me' is the object of 'praised', so the object pronoun is needed.")
    F(7, "The data set, collected over twelve years by volunteers in four countries, _______ the most detailed record of the species' migration.",
      "provides", "provide|agr", "are providing|agr", "have provided|agr", "The subject is the singular 'data set'.")
    F(5, "Every student in the two classes _______ to bring a lab notebook.",
      "needs", "need|agr", "are needing|agr", "have needed|agr", "'Every student' is singular.")
    F(6, "The recipe calls for flour, sugar and _______",
      "two eggs.", "two eggs'.|word", "two egg's.|word", "too eggs.|word", "A plain plural, 'eggs', is needed; there is no possession.")
    F(7, "The documentary not only explains how glaciers form but also _______",
      "shows how they shape the land.", "showing how they shape the land.|par", "it shows how they shape the land.|par",
      "how they shape the land is shown.|par", "'Not only explains... but also shows' keeps the verbs parallel.")
    F(5, "The museum's collection of fossils _______ grown every year since it opened.",
      "has", "have|agr", "are|agr", "were|agr", "'Collection' is singular, and 'since' calls for the present perfect.")
    F(6, "Having finished the final chapter, _______",
      "the author sent the manuscript to her editor.", "the manuscript was sent by the author to her editor.|mod",
      "the editor received the manuscript from the author.|mod", "it was time for the author to send the manuscript.|mod",
      "The author finished the chapter, so 'the author' must follow the comma.")
    F(6, "The company's profits rose sharply this year, but _______ costs rose even faster.",
      "its", "it's|word", "their|agr", "its'|word", "'The company' is singular, and the possessive is 'its' with no apostrophe.")
    F(4, "Every morning, the baker _______ the ovens before sunrise.",
      "lights", "light|agr", "lighting|tense", "have lit|agr", "The singular subject 'the baker' takes 'lights'.")
    F(7, "Of the two proposals for the new park, the one with the larger playground is _______",
      "the more popular.", "the most popular.|word", "more popularer.|word", "the popularest.|word",
      "Comparing two things uses the comparative 'more popular'.")
    F(6, "The scientists who studied the coral reef _______ that warmer water had slowed its growth.",
      "concluded", "concludes|agr", "has concluded|agr", "is concluding|agr", "The subject 'scientists' is plural and the action is past.")
    F(5, "The teacher gave the prize to _______ wrote the most creative story.",
      "whoever", "whomever|word", "whoever's|word", "whom|word", "'Whoever' is the subject of 'wrote'.")
    F(6, "The bridge's designers wanted it to be strong, light and _______",
      "inexpensive to build.", "it should cost little to build.|par", "building it inexpensively.|par", "to have a low cost of building.|par",
      "The list keeps the same form: three adjectives, strong, light and inexpensive.")
    F(7, "Each of the three dancers who _______ in the opening scene trained for more than ten years.",
      "perform", "performs|agr", "has performed|agr", "is performing|agr", "'Who' refers to the plural 'dancers', so the verb in the clause is plural.")
    F(5, "The volunteers cleaned the beach, sorted the trash and _______ it to the recycling center.",
      "drove", "driving|par", "drive|tense", "had driven|tense", "Parallel past-tense verbs: cleaned, sorted and drove.")
    return e.items
