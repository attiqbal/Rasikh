"""Batch 3 (conventions). IDs continue after batch 2."""
from rw_build import CONV, Entries

NP = "(no punctuation)"


def _w(ws):
    return [tuple(w.rsplit("|", 1)) for w in ws]


def sec1() -> list[dict]:
    e = Entries("RW-SEC-01", "RW-SEC1", 222, start=61)

    def A(d, text, ok, w1, w2, w3, expl):
        e.add(d, CONV, ok, _w([f"{w}|punct" for w in (w1, w2, w3)]), expl, stimulus=text)

    A(3, "The tide had come in during the night _______ and the rowboat was floating against the dock.", ",", ".", ":", NP, "A comma goes before 'and' when it joins two independent clauses.")
    A(3, "Dr. Amani tested the soil in three locations _______ and found high levels of salt in each.", NP, ",", ";", ":", "The subject is shared by both verbs, so no comma is used before 'and'.")
    A(4, "The settlers' journey took nearly six months _______ they crossed two mountain ranges and one desert.", ":", ",", ", and", NP, "A colon introduces an elaboration of the preceding clause.")
    A(4, "The ship's crew, tired from the long voyage _______ welcomed the sight of land.", ",", ";", ":", NP, "A nonessential phrase must be closed with a comma.")
    A(4, "The city's oldest bookstore _______ closed last month.", ", which opened in 1892,", ", which opened in 1892", "which opened in 1892,", "; which opened in 1892;", "A nonessential clause takes commas on both sides.")
    A(5, "The only student in the class who had read the entire novel _______ Min-jun.", "was", ", was", "; was", ": was", "Nothing separates the subject from the verb.")
    A(5, "Her research focuses on a single question _______ why do some languages change faster than others?", ":", ";", ",", NP, "A colon introduces a question that elaborates the preceding clause.")
    A(3, "Although the soup was delicious _______ the portion was too small to satisfy him.", ",", ";", ":", NP, "A comma follows the introductory dependent clause.")
    A(3, "Scientists have identified more than 8,000 species of ants _______ and new species are discovered every year.", ",", ";", ":", NP, "A comma precedes 'and' joining two independent clauses.")
    A(5, "The ruling was widely praised _______ some legal scholars, however, argued that it left key questions unanswered.", ";", ",", ":", NP, "A semicolon separates two independent clauses; the 'however' sits inside the second clause.")
    A(5, "Wanting to cut costs _______ the company moved its headquarters to a smaller city.", ",", ";", ":", NP, "A comma follows the introductory participial phrase.")
    A(3, "The trail was steep _______ rocky, and poorly marked.", ",", ";", ":", NP, "Coordinate adjectives in a series are separated by commas.")
    A(2, "The class will visit the science museum _______ the planetarium, and the botanical garden.", ",", ";", ":", NP, "Items in a series are separated by commas.")
    A(4, "The lecture was brief _______ the discussion that followed lasted nearly two hours.", ";", ",", ":", NP, "A semicolon joins two related independent clauses.")
    A(5, "Many scientists were skeptical of the theory _______ nevertheless, they agreed that its predictions deserved testing.", ";", ",", ":", NP, "A semicolon precedes the conjunctive adverb 'nevertheless' that starts the second clause.")
    A(4, "The aquarium's newest exhibit features three species of jellyfish _______ moon jellies, sea nettles, and box jellies.", ":", ";", ",", NP, "A colon introduces the list of species after a complete clause.")
    A(3, "After the storm passed _______ the neighbors gathered to clear the fallen branches.", ",", ";", ":", NP, "A comma follows the introductory subordinate clause.")
    A(5, "The treaty, signed in 1648 _______ ended thirty years of war in central Europe.", ",", ";", ":", NP, "The nonessential phrase needs a closing comma.")
    return e.items



def sec2() -> list[dict]:
    e = Entries("RW-SEC-02", "RW-SEC2", 141, start=66)

    def A(d, text, ok, w1, w2, w3, expl):
        e.add(d, CONV, ok, _w([w1, w2, w3]), expl, stimulus=text)

    A(2, "Last summer, my family _______ a week at a lake in Michigan.", "spent", "spend|tense", "spends|tense", "will spend|tense", "'Last summer' calls for the simple past.")
    A(2, "The bakery on Elm Street _______ fresh bread every morning at six.", "bakes", "bake|agr", "baking|tense", "have baked|agr", "The singular subject 'bakery' takes 'bakes'.")
    A(3, "Every student in the three advanced classes _______ required to submit a final project.", "is", "are|agr", "were|agr", "have been|agr", "'Every student' is singular.")
    A(3, "The photographs that hung in the hallway _______ taken by the school's first principal.", "were", "was|agr", "is|agr", "has been|agr", "The subject 'photographs' is plural.")
    A(3, "Between you and _______, the plan is unlikely to succeed without more funding.", "me", "I|word", "myself|word", "mine|word", "'Me' is the object of the preposition 'between'.")
    A(3, "The professor asked Priya and _______ to help organize the conference.", "me", "I|word", "myself|word", "my|word", "'Me' is the object of the verb 'asked'.")
    A(3, "Three of the five judges _______ the proposal; the other two abstained.", "supported", "supports|agr", "has supported|agr", "support|tense", "The plural subject 'Three' takes a plural past-tense verb; 'supported' fits the past action.")
    A(4, "The engineers who designed the bridge _______ that it could withstand winds of up to ninety miles per hour.", "believed", "believes|agr", "believing|tense", "has believed|agr", "The plural subject 'engineers' with past context takes 'believed'.")
    A(4, "Maria's collection of antique clocks, many of which are more than two hundred years old, _______ displayed in her living room.", "is", "are|agr", "were|agr", "have been|agr", "The subject is 'collection' (singular).")
    A(3, "The company's profits, which fell last year, _______ this year.", "have risen", "has risen|agr", "rises|tense", "rising|tense", "'Profits' is plural, and the present perfect fits 'this year'.")
    A(4, "Neither the coach nor the players _______ expecting the sudden schedule change.", "were", "was|agr", "has been|agr", "is|agr", "The verb agrees with the nearer subject 'players'.")
    A(3, "The library's _______ are open to anyone with a student ID.", "archives", "archive's|word", "archives'|word", "archive|word", "A plain plural noun is needed.")
    A(3, "The two _______ coats were left on the same hook.", "sisters'", "sister's|word", "sisters|word", "sister|word", "The plural possessive 'sisters'' shows that both sisters own coats.")
    A(4, "The ancient manuscript, _______ pages were brittle with age, had to be scanned rather than handled.", "whose", "who's|word", "which|word", "that|word", "'Whose' is the possessive relative pronoun.")
    A(4, "The dancers rehearsed all morning; _______ were exhausted by noon.", "they", "it|word", "he|word", "one|word", "'They' refers to the plural 'dancers'.")
    A(4, "If I _______ you, I would take the earlier train.", "were", "was|tense", "am|tense", "will be|tense", "The subjunctive 'were' is used in a hypothetical condition.")
    A(5, "The theory has been tested repeatedly, and each time the results _______ its central prediction.", "have supported", "has supported|agr", "supports|agr", "supporting|tense", "'Results' is plural; the present perfect fits the repeated tests.")
    A(5, "Not only the mayor but also the council members _______ the proposal to expand the park.", "oppose", "opposes|agr", "has opposed|agr", "is opposing|agr", "With 'not only... but also', the verb agrees with the nearer subject 'members'.")
    A(5, "Having been warned about the storm, _______", "the hikers turned back before reaching the ridge.", "the ridge was not reached by the hikers.|mod", "turning back was the hikers' decision.|mod", "the storm made the hikers turn back before the ridge.|mod", "The introductory phrase must modify the hikers, who were warned.")
    A(5, "Unlike last year's model, _______", "this year's model has a longer-lasting battery.", "this year's battery lasts longer.|mod", "the battery in this year's model is longer-lasting.|mod", "longer battery life is found in this year's model.|mod", "A model must be compared with a model, so 'this year's model' must follow the comma.")
    A(6, "A series of reports published over the past decade _______ that early intervention improves outcomes for children with reading difficulties.", "suggests", "suggest|agr", "have suggested|agr", "are suggesting|agr", "The subject is the singular 'series'; the plural 'reports' is inside a modifier.")
    A(6, "The discovery of several previously unknown species in the remote cloud forest _______ biologists to rethink the region's conservation priorities.", "has led", "have led|agr", "are leading|agr", "lead|agr", "The singular subject 'discovery' takes 'has led'.")
    return e.items

