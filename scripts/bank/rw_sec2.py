"""SEC-02 Form, structure and sense (hand-written)."""
from rw_build import CONV, Entries


def build() -> list[dict]:
    e = Entries("RW-SEC-02", "RW-SEC2", 101)

    def A(d, text, ok, w1, w2, w3, expl):
        ws = [tuple(w.rsplit("|", 1)) for w in (w1, w2, w3)]
        e.add(d, CONV, ok, ws, expl, stimulus=text)

    # --- subject-verb agreement across intervening material
    A(3, "The set of ancient coins, found in a clay jar near the river, _______ now on display at the regional museum.", "is", "are|agr", "were|agr", "have been|agr", "The subject 'set' is singular, so the verb must be singular: 'is'.")
    A(3, "The noise from the construction sites along Marlowe Street _______ residents awake most nights.", "keeps", "keep|agr", "keeping|tense", "have kept|agr", "The singular subject 'noise' takes the singular verb 'keeps'.")
    A(4, "Each of the volunteers who trained over the summer _______ assigned to a different neighborhood.", "was", "were|agr", "have been|agr", "are|agr", "'Each' is singular, so 'was' agrees; 'volunteers' belongs to the modifying phrase.")
    A(3, "The collection of poems, many of them written during the author's travels abroad, _______ praised by critics.", "was", "were|agr", "have been|agr", "are|agr", "'Collection' is the singular subject; the interrupting phrases do not change it.")
    A(4, "Neither the director nor the actors _______ aware that the lights had gone out in the lobby.", "were", "was|agr", "has been|agr", "is|agr", "With 'neither...nor', the verb agrees with the nearer subject, 'actors', which is plural.")
    A(4, "The only thing that separates the two valleys _______ a narrow ridge covered in pine.", "is", "are|agr", "were|agr", "have been|agr", "The subject is 'thing' (singular); 'valleys' is part of a relative clause.")
    A(3, "A team of researchers from three universities _______ studying how coral responds to warming water.", "is", "are|agr", "were|agr", "have been|agr", "'Team' is a singular collective subject acting as a unit.")
    A(4, "Among the items listed in the museum's catalog _______ a rare map drawn by a sixteenth-century sailor.", "is", "are|agr", "were|agr", "have been|agr", "In an inverted sentence the subject follows the verb: the subject is 'map' (singular), so 'is'.")
    A(3, "The price of tickets to the summer festival _______ risen steadily over the past five years.", "has", "have|agr", "are|agr", "were|agr", "'Price' is singular and takes 'has'.")
    A(4, "Few of the manuscripts that Dr. Ibarra studied in the archive _______ been translated into English.", "have", "has|agr", "is|agr", "was|agr", "'Few' is plural, so it takes 'have'.")
    A(5, "The importance of the dozens of small tributaries that feed the larger river system often _______ overlooked.", "is", "are|agr", "have been|agr", "were|agr", "The subject is 'importance', which is singular; the many nouns after it are objects of prepositions.")
    A(3, "Every one of the paintings in the exhibit _______ on loan from private collectors.", "is", "are|agr", "have been|agr", "were|agr", "'Every one' is singular.")
    # --- verb tense and form
    A(3, "When the storm finally passed, the villagers returned to their homes and _______ the damage to the fishing boats.", "assessed", "assess|tense", "will assess|tense", "have assessed|tense", "The sentence is in the simple past ('passed', 'returned'), so the parallel verb is 'assessed'.")
    A(4, "By the time the committee announced its decision, the architect already _______ the second set of drawings.", "had submitted", "submits|tense", "will have submitted|tense", "has submitted|tense", "The past perfect 'had submitted' shows an action completed before another past event.")
    A(3, "Marguerite Ellis _______ her first novel in 1994 and went on to publish eleven more.", "published", "has published|tense", "publishes|tense", "had been publishing|tense", "A specific past year ('in 1994') calls for the simple past.")
    A(4, "If the council _______ the budget earlier, the library would have stayed open through the winter.", "had approved", "approved|tense", "would approve|tense", "approves|tense", "A past unreal condition ('would have stayed') takes the past perfect in the if-clause.")
    A(3, "Scientists have long known that honeybees _______ using the position of the sun.", "navigate", "navigated|tense", "navigating|tense", "will have navigated|tense", "'Have long known' sets a general present truth, so the present tense 'navigate' fits.")
    A(4, "The botanist walked along the trail, pausing frequently to photograph plants that she _______ before.", "had not seen", "has not seen|tense", "does not see|tense", "will not see|tense", "The past perfect shows that the plants were unfamiliar before the walk.")
    A(4, "Had the committee known about the delay, it _______ a different contractor.", "would have chosen", "will choose|tense", "chose|tense", "would choose|tense", "The inverted past perfect 'Had ... known' pairs with 'would have + past participle'.")
    A(3, "Every spring, the river _______ its banks, covering the low fields in silt.", "overflows", "overflowed|tense", "had overflowed|tense", "will have overflowed|tense", "'Every spring' signals a habitual present action.")
    # --- pronoun agreement
    A(3, "The orchestra performed _______ final concert of the season on Saturday evening.", "its", "their|agr", "it's|word", "theirs|agr", "'Orchestra' is a singular collective noun, so the possessive pronoun is 'its'.")
    A(3, "After the committee reviewed the proposals, _______ announced that the project would move forward.", "it", "they|agr", "them|agr", "their|agr", "'Committee' is singular here and acts as one body, so the subject pronoun is 'it'.")
    A(3, "Students who finish the exam early may leave the room as long as _______ do so quietly.", "they", "he or she|agr", "it|agr", "one|agr", "The antecedent 'Students' is plural, so 'they' agrees.")
    A(3, "The museum has changed _______ hours for the winter months and now closes at four.", "its", "their|agr", "it's|word", "theirs|agr", "'Museum' is singular, so 'its' is the possessive pronoun.")
    # --- possessives, plurals, its/it's
    A(3, "All eleven _______ cheers could be heard from three blocks away.", "players'", "player's|agr", "players|word", "players's|word", "'All eleven' makes the owners plural, so the plural possessive 'players'' is correct.")
    A(3, "The company announced that _______ moving its headquarters to a larger building downtown.", "it is", "its|word", "it|word", "their|agr", "'It is' is needed as a subject and verb; 'its' is a possessive and would leave the sentence without a verb.")
    A(4, "Of the sixty _______ projects entered in the state science fair, three won awards.", "students'", "student's|agr", "students|word", "students's|word", "'Sixty' makes the owners plural, so the plural possessive 'students'' is correct.")
    A(3, "The old library lost _______ roof during the storm last winter.", "its", "it's|word", "their|agr", "its'|word", "'Its' is the possessive of 'it'; 'it's' means 'it is' or 'it has'.")
    A(4, "My two _______ new apartment is closer to the harbor than either of our old ones.", "sisters'", "sister's|agr", "sisters|word", "sisters's|word", "The apartment belongs to two sisters, so the plural possessive 'sisters'' is correct.")
    # --- parallel structure
    A(3, "The new curriculum encourages students to ask questions, to gather evidence, and _______ their conclusions clearly.", "to communicate", "communicating|par", "they communicate|par", "communication of|par", "The list is parallel infinitives: 'to ask', 'to gather', 'to communicate'.")
    A(3, "Dr. Hahn's lectures are known for being clear, well organized, and _______.", "engaging", "they engage students|par", "to engage|par", "an engagement|par", "The adjectives 'clear', 'well organized' require a parallel adjective: 'engaging'.")
    A(4, "The mayor promised to lower fares, to extend service to the suburbs, and _______ the city's aging bus fleet.", "to replace", "replacing|par", "that the city would replace|par", "the replacement of|par", "The promises are parallel infinitives.")
    A(4, "Visitors to the observatory can tour the telescope room, watch a short film about the stars, or _______ a night of stargazing.", "reserve", "reserving|par", "a reservation for|par", "to be reserving|par", "The options are parallel base-form verbs after 'can': 'tour', 'watch', 'reserve'.")
    A(5, "The study found that early readers tend to score higher on vocabulary tests than _______ who began reading later.", "those", "ones that they|par", "children, they|par", "the ones|word", "'Those' parallels 'early readers' and begins the clause correctly.")
    # --- modifiers
    A(4, "Walking along the shoreline at dawn, _______ the first ferry of the morning leaving the harbor.", "Tomas noticed", "the first ferry was noticed by Tomas|mod", "a ferry was seen|mod", "it was noticed|mod", "The participial phrase 'Walking along the shoreline' must modify the person doing the walking: Tomas.")
    A(4, "Having studied the manuscript for years, _______ finally concluded that the signature was a later addition.", "the historian", "the conclusion of the historian|mod", "the manuscript's authenticity|mod", "a signature|mod", "The opening phrase describes someone who studied; the subject must be 'the historian'.")
    A(5, "Exhausted after the long hike, _______ made camp beside the lake.", "the climbers", "the tent was set up by the climbers|mod", "the lake was where|mod", "a campfire|mod", "The modifier 'Exhausted' must attach to the people, 'the climbers'.")
    A(4, "Designed in the 1920s by an unknown architect, _______ still draws visitors from around the world.", "the lighthouse", "the architect's name|mod", "the coastline|mod", "visitors|mod", "'Designed ... by an unknown architect' modifies the structure, the lighthouse.")
    A(4, "Covered in a thin layer of frost, _______ glittered in the early light.", "the meadow", "the sun's rays|mod", "walking across it|mod", "the farmer noticed it|mod", "The frost covers the meadow, so 'the meadow' must come directly after the comma.")
    # --- comparisons and misc form
    A(3, "Of the two trails, the northern route is the _______ and offers better views.", "shorter", "shortest|word", "more short|word", "most short|word", "Comparing two items takes the comparative form 'shorter'.")
    A(3, "The new printer is much _______ than the old one and uses less ink.", "faster", "more fast|word", "fastest|word", "most fast|word", "'Faster' is the correct comparative of 'fast'.")
    A(4, "Rarely _______ a species recover so quickly after such a sharp decline.", "does", "do|agr", "is|word", "has|tense", "After the negative adverb 'Rarely', the auxiliary comes before the subject; 'species' is singular, so 'does'.")
    A(4, "The committee has approved the plan, and _______ will begin next month.", "construction", "constructing it|par", "to construct|par", "they construct|par", "A noun subject is needed for 'will begin': 'construction'.")
    A(3, "Not only did the festival attract record crowds, but it also _______ more money than any previous year.", "raised", "raising|par", "will raise|tense", "raises|tense", "The second clause parallels the first in the simple past: 'did attract' / 'raised'.")
    A(4, "The more carefully the engineers tested the bridge design, the _______ concerns they found.", "fewer", "less|word", "least|word", "lesser|word", "'Concerns' is countable, so 'fewer' is correct, and 'the more ... the fewer' is a correct paired comparison.")
    A(4, "The author, along with her editors and publisher, _______ attending the launch in Lisbon.", "is", "are|agr", "were|agr", "have been|agr", "'Along with' phrases do not change the subject: 'The author' is singular.")
    return e.items
