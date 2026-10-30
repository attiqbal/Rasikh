"""SEC-01 Boundaries (hand-written)."""
from rw_build import CONV, Entries


def build() -> list[dict]:
    e = Entries("RW-SEC-01", "RW-SEC1", 202)

    def A(d, text, ok, w1, w2, w3, expl):
        ws = [tuple(w.rsplit("|", 1)) for w in (w1, w2, w3)]
        e.add(d, CONV, ok, ws, expl, stimulus=text)

    P = "punct"
    # --- colon after an independent clause introducing a list or explanation
    A(3, "The museum's new wing houses three kinds of artifacts _______ pottery, tools, and woven textiles.", "artifacts:", f"artifacts,|{P}", f"artifacts;|{P}", f"artifacts which|{P}", "A colon follows a complete clause and introduces the list that explains it.")
    A(3, "The recipe calls for just four ingredients _______ flour, butter, sugar, and salt.", "ingredients:", f"ingredients;|{P}", f"ingredients, and|{P}", f"ingredients are|{P}", "A colon introduces the list after the complete clause 'The recipe calls for just four ingredients'.")
    A(4, "Dr. Singh identified the cause of the outage _______ a worn cable beneath the substation.", "outage:", f"outage;|{P}", f"outage,|{P}", f"outage was|{P}", "A colon can introduce an explanation after a complete clause; a semicolon would need a full clause after it.")
    A(4, "The expedition faced one overwhelming problem _______ the supplies were running out.", "problem:", f"problem,|{P}", f"problem which|{P}", f"problem and,|{P}", "The second clause explains the first, which a colon can introduce; a comma would create a splice.")
    A(3, "Visitors to the island can reach it in only two ways _______ by ferry or by seaplane.", "ways:", f"ways;|{P}", f"ways,|{P}", f"ways, which|{P}", "The colon introduces the two ways after a complete clause.")
    A(4, "Maya packed the essentials for the trek _______ a compass, a water filter, and a first-aid kit.", "trek:", f"trek, and|{P}", f"trek;|{P}", f"trek were|{P}", "The colon introduces the list of essentials after a complete clause.")
    # --- semicolon joining two independent clauses
    A(3, "The first train arrived at six _______ the second was delayed until nearly seven.", "six;", f"six,|{P}", f"six:|{P}", f"six the|{P}", "Two independent clauses with no conjunction need a semicolon; a comma alone is a splice and no punctuation is a run-on.")
    A(3, "The orchestra rehearsed for three hours _______ the choir arrived only for the final run-through.", "hours;", f"hours,|{P}", f"hours:|{P}", f"hours the|{P}", "A semicolon correctly joins two related independent clauses.")
    A(3, "Rain fell steadily across the valley on Tuesday _______ by Wednesday the river had overflowed.", "Tuesday;", f"Tuesday,|{P}", f"Tuesday:|{P}", f"Tuesday by|{P}", "A semicolon correctly separates two independent clauses.")
    A(4, "Many early maps were drawn from memory _______ others were copied from earlier maps without being checked.", "memory;", f"memory,|{P}", f"memory:|{P}", f"memory while,|{P}", "A semicolon joins the two parallel independent clauses.")
    A(4, "The council voted to approve the budget _______ the mayor, however, refused to sign it.", "budget;", f"budget,|{P}", f"budget:|{P}", f"budget however|{P}", "'however' is a conjunctive adverb and cannot join clauses with a comma; a semicolon is needed before it.")
    A(4, "The experiment produced no measurable effect _______ nevertheless, the team published its data.", "effect;", f"effect,|{P}", f"effect:|{P}", f"effect and,|{P}", "A semicolon precedes the conjunctive adverb 'nevertheless' that begins the second clause.")
    # --- comma + coordinating conjunction
    A(3, "The ferry was delayed by fog _______ the passengers waited patiently inside the terminal.", "fog, and", f"fog and,|{P}", f"fog, and,|{P}", f"fog and|{P}", "A comma before 'and' joins two independent clauses; without it the sentence runs together.")
    A(3, "Lena studied the map for several minutes _______ she still could not find the trailhead.", "minutes, but", f"minutes but,|{P}", f"minutes but|{P}", f"minutes; but,|{P}", "A comma goes before 'but' when it joins two independent clauses.")
    A(3, "The bakery opens at five in the morning _______ most of its bread is gone by nine.", "morning, and", f"morning and,|{P}", f"morning; and|{P}", f"morning and|{P}", "A comma precedes the coordinating conjunction joining two independent clauses.")
    A(4, "The committee reviewed twelve proposals _______ it selected only two for funding.", "proposals, but", f"proposals but,|{P}", f"proposals; but|{P}", f"proposals but|{P}", "Two independent clauses joined by 'but' need a comma before 'but'.")
    # --- introductory elements
    A(3, "After the final bell rang _______ students streamed into the crowded hallway.", "rang,", f"rang;|{P}", f"rang:|{P}", f"rang|{P}", "A comma sets off an introductory dependent clause.")
    A(3, "When the lights came back on _______ the audience applauded.", "on,", f"on;|{P}", f"on:|{P}", f"on|{P}", "A comma follows the introductory clause.")
    A(4, "Although the data were incomplete _______ the researchers were confident in their main finding.", "incomplete,", f"incomplete;|{P}", f"incomplete:|{P}", f"incomplete|{P}", "The comma separates the introductory 'Although' clause from the main clause.")
    A(4, "In the spring of 1901 _______ the family moved from Ohio to a farm in Oregon.", "1901,", f"1901;|{P}", f"1901:|{P}", f"1901|{P}", "A comma sets off a long introductory prepositional phrase.")
    A(3, "Before she began the experiment _______ Dr. Okafor checked every instrument twice.", "experiment,", f"experiment;|{P}", f"experiment:|{P}", f"experiment|{P}", "A comma follows the introductory subordinate clause.")
    # --- nonessential elements (proper nouns -> commas required on both sides)
    A(4, "The Ashby Bridge _______ opened in 1931 and still carries thousands of vehicles each day.", ", which spans the Tull River,", f"which spans the Tull River,|{P}", f", which spans the Tull River|{P}", f"which spans the Tull River|{P}", "A nonessential clause about a proper noun is set off by a pair of commas.")
    A(4, "Marguerite Ellis _______ wrote her first novel at the age of nineteen.", ", who later became a diplomat,", f"who later became a diplomat,|{P}", f", who later became a diplomat|{P}", f"who later became a diplomat|{P}", "The nonessential clause needs commas both before and after it.")
    A(4, "Lake Verrin _______ freezes completely only about once a decade.", ", the deepest lake in the region,", f"the deepest lake in the region,|{P}", f", the deepest lake in the region|{P}", f"the deepest lake in the region|{P}", "The appositive is nonessential and is set off with commas on both sides.")
    A(5, "The novelist's final book _______ was published after her death and became a bestseller.", ", which she had finished only weeks earlier,", f"which she had finished only weeks earlier,|{P}", f", which she had finished only weeks earlier|{P}", f"; which she had finished only weeks earlier,|{P}", "The nonessential clause needs a pair of commas.")
    A(4, "My cousin Rahul _______ lives in Toronto and works as a translator.", ", the youngest of five,", f"the youngest of five,|{P}", f", the youngest of five|{P}", f", the youngest of five;|{P}", "The appositive naming which cousin is extra information here and is set off by commas.")
    # --- unnecessary punctuation
    A(3, "The students in the back row of the auditorium _______ could not hear the speaker.", "auditorium", f"auditorium,|{P}", f"auditorium;|{P}", f"auditorium:|{P}", "No punctuation should separate the subject from its verb.")
    A(3, "The main reason for the delay was _______ the supplier shipped the wrong parts.", "that", f"that,|{P}", f"that;|{P}", f"that:|{P}", "No punctuation is needed between the linking verb and the clause that completes it.")
    A(4, "Archaeologists believe that the settlement _______ was abandoned after a severe drought.", "was", f", was|{P}", f"; was|{P}", f": was|{P}", "The subject and verb are not separated by punctuation.")
    A(4, "The committee asked the engineers to explain _______ the bridge's central support had cracked.", "why", f"why,|{P}", f"why;|{P}", f"why:|{P}", "No punctuation splits the verb 'explain' from its object clause.")
    A(3, "Many people think that the best way to learn a language _______ is to live where it is spoken.", "is", f", is|{P}", f"; is|{P}", f": is|{P}", "No comma separates the subject phrase from its verb.")
    # --- dashes and other joins
    A(4, "The oldest tree in the park _______ a giant sequoia planted in 1890 _______ was damaged in the storm.", "- a giant sequoia planted in 1890 -", f", a giant sequoia planted in 1890 -|{P}", f"- a giant sequoia planted in 1890;|{P}", f"; a giant sequoia planted in 1890,|{P}", "Dashes must be used in pairs, or commas in pairs; mixing marks is incorrect.")
    A(4, "The delegates arrived from every region of the country _______ some traveling more than two days to reach the capital.", ", with", f"; with|{P}", f": with|{P}", f"with|{P}", "A comma attaches the modifying phrase 'with some traveling...' to the complete clause.")
    A(4, "Kofi planned the trip carefully _______ he booked the flights, reserved the hotel, and arranged for a guide.", ":", f",|{P}", f";,|{P}", f"-,|{P}", "The second clause elaborates the first and is introduced by a colon.")
    # --- end punctuation and indirect questions
    A(3, "The guide asked us whether we had remembered to bring water _______", "water.", f"water?|{P}", f"water,|{P}", f"water;|{P}", "An indirect question is a statement and ends with a period.")
    A(3, "Do you know how the first telescopes were made _______", "made?", f"made.|{P}", f"made,|{P}", f"made:|{P}", "This is a direct question and ends with a question mark.")
    A(4, "The teacher wondered aloud why the experiment had taken so long _______", "long.", f"long?|{P}", f"long;|{P}", f"long,|{P}", "The sentence reports a thought rather than asking a question, so it ends with a period.")
    # --- items joining with semicolons in lists with commas
    A(5, "The tour includes stops in Lima, Peru _______ Quito, Ecuador _______ and Bogota, Colombia.", "; ... ;", f", ... ,|{P}", f": ... :|{P}", f", ... ;|{P}", "When list items contain commas, semicolons separate the items for clarity.")
    A(4, "Hana had two goals for the summer _______ to finish her thesis draft and to learn to sail.", "summer:", f"summer;|{P}", f"summer,|{P}", f"summer, to|{P}", "A colon introduces the two goals after a complete clause.")
    A(4, "The lecture covered the printing press _______ it also traced how literacy spread across Europe.", "press;", f"press,|{P}", f"press:|{P}", f"press it|{P}", "A semicolon joins the two related independent clauses.")
    A(3, "Thick clouds covered the summit _______ so the climbers decided to wait another day.", "summit,", f"summit;|{P}", f"summit:|{P}", f"summit|{P}", "A comma goes before the coordinating conjunction 'so' joining two independent clauses.")
    A(5, "The island's economy depends on two industries _______ fishing, which employs about a third of residents, and tourism, which has grown quickly since the airport opened.", "industries:", f"industries;|{P}", f"industries,|{P}", f"industries which|{P}", "The colon introduces the two industries; a semicolon is wrong because the rest of the sentence is not an independent clause.")
    return e.items
