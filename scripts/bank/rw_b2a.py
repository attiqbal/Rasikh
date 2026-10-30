"""Batch 2 (conventions, transitions, words in context). IDs continue after batch 1."""
from rw_build import CONV, TRN, WIC, Entries

NP = "(no punctuation)"


def _w(ws):
    return [tuple(w.rsplit("|", 1)) for w in ws]


def sec1() -> list[dict]:
    e = Entries("RW-SEC-01", "RW-SEC1", 212, start=42)

    def A(d, text, ok, w1, w2, w3, expl):
        e.add(d, CONV, ok, _w([f"{w}|punct" for w in (w1, w2, w3)]), expl, stimulus=text)

    A(2, "The students asked the librarian where the new atlases _______", "were shelved.", "were shelved?", "were shelved,", "were shelved:", "An indirect question inside a statement ends with a period.")
    A(2, "Do you know whether the bus to the stadium leaves from this corner _______", "or the next one?", "or the next one.", "or, the next one.", "or; the next one.", "The sentence is a direct question, so it ends with a question mark.")
    A(3, "A sudden change in the weather _______ the hikers to turn back before reaching the summit.", "forced", ", forced", "; forced", ": forced", "No punctuation separates a subject from its verb.")
    A(3, "The most surprising feature of the old clock tower _______ the hidden staircase behind its face.", "was", ", was", "; was", ": was", "A comma, semicolon or colon between the subject and its verb is unnecessary.")
    A(4, "The painting _______ was sold at auction for nearly two million dollars.", ", which hung unnoticed in a hallway for decades,", ", which hung unnoticed in a hallway for decades", "which hung unnoticed in a hallway for decades,", "; which hung unnoticed in a hallway for decades;", "A nonessential clause is set off by commas on both sides.")
    A(3, "The conductor raised her baton _______ the orchestra fell silent.", ";", ",", ", then", NP, "Two independent clauses with no conjunction require a semicolon.")
    A(4, "She had only one goal that season _______ to qualify for the national championships.", ":", ";", ",", NP, "A colon introduces the explanation after a complete clause.")
    A(4, "The bridge had been closed for repairs _______ however, drivers could still cross it on foot.", ";", ",", ":", NP, "A semicolon precedes the conjunctive adverb 'however' that starts a second independent clause.")
    A(4, "My cousin, who lives in Lisbon _______ is visiting us next month.", ",", ";", ":", NP, "The nonessential clause needs a closing comma to match its opening comma.")
    A(5, "The committee's final report, which ran to nearly four hundred pages _______ was released on a Friday afternoon.", ",", ";", ":", NP, "The nonessential clause needs a closing comma.")
    A(5, "The tallest of the three towers _______ a spire made of copper, which has turned green with age.", "has", ", has", ": has", "; has", "No punctuation separates the subject from its verb.")
    A(4, "The village is known for one thing _______ its annual lantern festival.", ":", ";", ", and", NP, "A colon introduces the explanation after a complete clause.")
    A(5, "Researchers examined three factors that might explain the decline _______ habitat loss, pollution, and disease.", ":", ";", ", which are", NP, "A colon introduces the list after a complete clause.")
    A(5, "The experiment's results were surprising _______ the control group improved more than the group given the treatment.", ":", ",", ", and", NP, "A colon introduces the explanation of why the results were surprising.")
    A(3, "Because the road was icy _______ we drove slowly.", ",", ";", ":", NP, "A comma follows an introductory dependent clause.")
    A(4, "The sculptor worked mostly in bronze _______ her partner preferred marble.", ", but", ", or", "; but,", "but", "A comma precedes 'but' when it joins two independent clauses.")
    A(4, "Eager to see the results _______ the researchers stayed late in the lab.", ",", ";", ":", NP, "A comma follows the introductory participial phrase.")
    A(5, "The report, however _______ did not address the cost of the repairs.", ",", ";", ":", NP, "'However' is set off by commas when it interrupts a clause.")
    A(6, "The study's authors cautioned that the sample was small, and that their findings, though intriguing _______ should be confirmed in larger trials.", ",", ";", ":", NP, "The nonessential phrase 'though intriguing' needs a closing comma.")
    return e.items


def sec2() -> list[dict]:
    e = Entries("RW-SEC-02", "RW-SEC2", 121, start=46)

    def A(d, text, ok, w1, w2, w3, expl):
        e.add(d, CONV, ok, _w([w1, w2, w3]), expl, stimulus=text)

    A(3, "Neither of the two proposals _______ enough support to pass the council vote.", "has", "have|agr", "are|agr", "were|agr", "'Neither' is singular, so it takes 'has'.")
    A(4, "The scientists' discovery, along with several related findings, _______ the textbook account of the process.", "challenges", "challenge|agr", "have challenged|agr", "are challenging|agr", "'Along with' does not make the subject plural; 'discovery' is singular.")
    A(4, "Rarely _______ a single storm cause so much damage to such a small region.", "does", "do|agr", "have|agr", "are|agr", "After the inverted 'Rarely', the subject 'storm' is singular and requires 'does'.")
    A(3, "By the time the rescue team arrived, the climbers _______ for nearly two days.", "had been waiting", "were waiting|tense", "have been waiting|tense", "waited|tense", "The past perfect progressive shows an action that began before a past moment.")
    A(3, "Yesterday the engineer _______ the damaged valve and ordered a replacement.", "inspected", "inspects|tense", "has inspected|tense", "would inspect|tense", "'Yesterday' calls for the simple past.")
    A(4, "If the committee had known about the error sooner, it _______ the report before publication.", "would have revised", "will revise|tense", "would revise|tense", "had revised|tense", "A past unreal condition ('had known') takes 'would have' plus a past participle.")
    A(4, "The mayor promised to lower taxes, to improve schools, and _______ the downtown park.", "to restore", "restoring|par", "restores|par", "the restoration of|par", "The series needs parallel infinitives: to lower, to improve, to restore.")
    A(3, "The researchers published _______ results in a peer-reviewed journal last spring.", "their", "there|word", "they're|word", "its|word", "'Researchers' is plural, so the plural possessive 'their' is required.")
    A(3, "The children's _______ were left in a pile by the door.", "boots", "boot's|word", "boots'|word", "boot|word", "A simple plural is needed; 'children's' already supplies the possessive.")
    A(4, "The museum acquired two rare manuscripts, and each _______ now displayed in a climate-controlled case.", "is", "are|agr", "were being|agr", "have been|agr", "'Each' is singular and takes 'is'.")
    A(5, "The more carefully the engineers tested the bridge, the _______ confident they became in its design.", "more", "most|word", "much|word", "mostly|word", "The correlative comparative form 'the more... the more' is required.")
    A(3, "Of the two routes to the coast, the northern one is the _______", "shorter.", "shortest.|word", "most short.|word", "more short.|word", "Comparing two items requires the comparative form 'shorter'.")
    A(4, "The author, along with her two editors, _______ attending the conference in Boston.", "is", "are|agr", "were|agr", "have been|agr", "'Along with her two editors' is parenthetical; the subject 'author' is singular.")
    A(5, "The collection of letters, diaries, and photographs _______ donated to the archive by the family.", "was", "were|agr", "have been|agr", "are|agr", "The subject is the singular 'collection'.")
    return e.items



def eoi1() -> list[dict]:
    e = Entries("RW-EOI-01", "RW-EOI1", 313, start=60)

    def T(d, text, ok, w1, w2, w3, expl):
        e.add(d, TRN, ok, [(w1, "rel"), (w2, "rel"), (w3, "rel")], expl, stimulus=text)

    T(2, "Ilana loves hiking in the mountains. _______ she dislikes camping overnight.", "However,", "Therefore,", "For example,", "Moreover,", "Her dislike of camping contrasts with her love of hiking.")
    T(2, "The factory's new filters remove nearly all smoke from the exhaust. _______ nearby residents report cleaner air.", "As a result,", "In contrast,", "Meanwhile,", "Instead,", "Cleaner air is the consequence of the filters.")
    T(3, "Several island nations are threatened by rising seas. _______ the Maldives has an average elevation of only about one meter.", "For example,", "However,", "Therefore,", "Otherwise,", "The Maldives is an instance of the threatened nations.")
    T(3, "Elena finished the novel in two days. _______ her brother took nearly a month to read it.", "By contrast,", "Therefore,", "For example,", "Similarly,", "The siblings' reading speeds are contrasted.")
    T(3, "The mountain pass is closed from November through April because of heavy snow. _______ travelers must use the longer coastal road during those months.", "Consequently,", "However,", "For example,", "Likewise,", "Travelers' use of the coastal road results from the closure.")
    T(4, "Early telescopes distorted the colors of stars. _______ later designs used mirrors, which avoid this problem.", "Subsequently,", "Instead,", "Similarly,", "Otherwise,", "The later designs followed the earlier ones in time and solved the problem.")
    T(4, "Many people think of sharks as solitary hunters. _______ several species hunt in coordinated groups.", "In fact,", "Therefore,", "Likewise,", "Subsequently,", "'In fact' introduces a correction of the common assumption.")
    T(4, "The first draft of the speech ran forty minutes. _______ the speechwriter cut it to twelve, keeping only the strongest anecdotes.", "Eventually,", "Similarly,", "For instance,", "Nevertheless,", "The cut was a later stage in the writing process.")
    T(4, "The new vaccine reduced infections by 90 percent in the trial. _______ the researchers noted that the trial lasted only six months and that longer-term effects are unknown.", "Even so,", "Therefore,", "Likewise,", "For example,", "The caution tempers the strong result.")
    T(5, "Wind farms generate electricity without producing carbon emissions. _______ they require large areas of land and can affect bird migration routes.", "That said,", "Accordingly,", "In particular,", "Similarly,", "The drawbacks qualify the benefit.")
    T(5, "The treaty banned the use of chemical weapons in warfare. _______ it did not provide any mechanism for inspecting stockpiles.", "Even so,", "Thus,", "For example,", "Similarly,", "The lack of inspection limits the treaty's effect.")
    T(5, "The city's population has grown by 20 percent in a decade. _______ its housing stock has expanded by only 4 percent.", "Meanwhile,", "Therefore,", "For example,", "Likewise,", "'Meanwhile' contrasts two simultaneous trends that explain the housing pressure.")
    T(5, "Dr. Osei argues that the policy will help small farms. _______ she acknowledges that larger farms stand to gain far more.", "Still,", "Therefore,", "For instance,", "Similarly,", "The acknowledgement qualifies the argument.")
    T(6, "Researchers expected the drought to shrink the lake's fish population. _______ catches rose, as fish crowded into the shrinking waters and became easier to net.", "In reality,", "Accordingly,", "Likewise,", "For example,", "'In reality' contrasts the expectation with what actually happened.")
    return e.items


def cas1() -> list[dict]:
    e = Entries("RW-CAS-01", "RW-CAS1", 414, start=42)

    def W(d, text, ok, w1, w2, w3, expl):
        e.add(d, WIC, ok, _w([w1, w2, w3]), expl, stimulus=text)

    W(1, "The kitten was so _______ that it chased every shadow and string in the room.", "playful", "sleepy|opp", "fearful|opp", "heavy|irr", "Chasing shadows and strings shows playfulness.")
    W(1, "After hours of rain, the path was too _______ to walk on without slipping.", "slippery", "dusty|irr", "narrow|det", "bright|irr", "Slipping after rain points to a slippery surface.")
    W(2, "The teacher _______ the students for their hard work by giving them extra time at recess.", "rewarded", "punished|opp", "ignored|opp", "warned|opp", "Extra recess is a reward for hard work.")
    W(2, "Although the film was criticized for its slow start, many viewers found the later scenes _______.", "gripping", "tedious|opp", "forgettable|opp", "confusing|tone", "'Although' signals a positive contrast to the slow start.")
    W(2, "The athlete's _______ training schedule left her little time for anything but running, eating, and sleeping.", "demanding", "relaxed|opp", "irregular|opp", "optional|opp", "Little time for anything else suggests a demanding schedule.")
    W(3, "The novelist's style is _______: she says in ten words what other writers would take thirty to express.", "economical", "ornate|opp", "rambling|opp", "tentative|irr", "Saying much in few words is economical.")
    W(3, "Though the proposal had its critics, even they conceded that its central idea was _______.", "sound", "flawed|opp", "obscure|irr", "reckless|opp", "Critics conceding a point means they admitted the idea was sound.")
    W(3, "The botanist's _______ care for the rare seedlings paid off when nearly all of them survived the winter.", "painstaking", "casual|opp", "occasional|opp", "reluctant|opp", "Survival of nearly all seedlings implies careful, painstaking care.")
    W(3, "Maya's usually _______ manner changed when she was asked to speak in public; she stammered and avoided eye contact.", "confident", "nervous|opp", "forgetful|irr", "generous|irr", "The change to stammering implies she is usually confident.")
    W(4, "The senator's remarks were deliberately _______, giving reporters no clear sense of whether she would support the bill.", "ambiguous", "explicit|opp", "hostile|irr", "lengthy|irr", "Giving no clear sense signals ambiguity.")
    W(4, "The archaeologist treated the fragile scroll with _______, handling it only with gloves and for a few minutes at a time.", "caution", "indifference|opp", "haste|opp", "curiosity|word", "Gloves and short sessions show caution.")
    W(4, "Because the lake had been polluted for decades, scientists were surprised by how quickly it _______ once the factory closed.", "recovered", "deteriorated|opp", "evaporated|word", "expanded|irr", "Surprise at quick improvement after the pollution source closed implies recovery.")
    W(4, "The explorer's account was widely _______ at the time, but later expeditions confirmed nearly every detail she described.", "doubted", "confirmed|opp", "imitated|irr", "published|det", "'But' signals the contrast with later confirmation: at first it was doubted.")
    W(5, "The two senators' views are not merely different but _______: no compromise could satisfy both.", "irreconcilable", "similar|opp", "outdated|irr", "unusual|irr", "No compromise possible means irreconcilable.")
    W(5, "In the memoir, the author describes her childhood home as a place of _______ calm, where even the clocks seemed to tick more softly.", "profound", "fleeting|opp", "forced|word", "uneasy|opp", "The description of softly ticking clocks suggests deep, profound calm.")
    W(5, "The editor praised the essay's _______ argument, which anticipated every objection and answered each with evidence.", "comprehensive", "narrow|opp", "tentative|opp", "disorganized|opp", "Anticipating every objection is comprehensive.")
    W(5, "Few scholars _______ the importance of the discovery; even its harshest critics agree it changed the field.", "dispute", "exaggerate|word", "announce|irr", "reproduce|irr", "'Even its harshest critics agree' shows few dispute its importance.")
    W(6, "The playwright's dialogue is often _______: characters say one thing while plainly meaning another, leaving the audience to read between the lines.", "oblique", "literal|opp", "repetitive|irr", "stilted|word", "Saying one thing while meaning another is oblique.")
    W(6, "The company's rapid expansion proved _______; within two years it had overextended itself and been forced to close half its stores.", "unsustainable", "profitable|opp", "inevitable|word", "gradual|opp", "Overextension and closures show the expansion could not be sustained.")
    W(6, "The critic's praise was so _______ that it read less like a review than like an advertisement.", "effusive", "grudging|opp", "analytical|opp", "brief|irr", "Reading like an advertisement implies excessive, effusive praise.")
    return e.items
