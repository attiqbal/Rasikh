"""Reading and Writing lesson drafts (one per skill that had none)."""
from __future__ import annotations

from common import C, C2, K, T, W, lesson


def build() -> list[dict]:
    return [
        lesson("RW-IAI-01", "Central ideas and details",
               "Find what a short text is mostly about, and tell the main point apart from the details that support it.",
               8, [
                   T("Main idea versus detail",
                     "Every short text has one job: to make a point. The main idea is that point in a sentence. Details are the facts, examples and descriptions the writer uses to support it.\n\n"
                     "A quick test: if a sentence could be removed and the text would still make its point, it is a detail. If removing it leaves the reader asking 'so what?', it is the main idea."),
                   W("Worked example: sum it up in your own words",
                     "A text describes how a town council planted trees along a busy road. It notes that summer temperatures on the road dropped by a few degrees, that more people began walking there, and that local shops reported more customers. Which choice best states the main idea?",
                     ["Before looking at the choices, say the point in one line: the trees made the road cooler and busier with walkers and shoppers.",
                      "A choice about temperature alone is only one detail, so it is too narrow.",
                      "A choice about all city planning is too broad: the text is about one road.",
                      "Pick the choice that covers all the details without adding new claims."],
                     "Planting trees improved the road in several ways: cooler, more walkable and better for shops"),
                   C(),
                   T("The three wrong-answer shapes",
                     "Wrong choices on main-idea questions usually fall into three shapes.\n\n"
                     "Too narrow: true, but only one detail. Too broad: sounds important but goes beyond what the text covers. Off target: uses words from the text but says something it never says.\n\n"
                     "When two choices both look right, prefer the one that a reader of the whole text would agree with, not one that needs an extra step of guessing."),
                   K("Remember", [
                       "Say the main idea in your own words before reading the choices.",
                       "The right answer covers the whole text, not one sentence of it.",
                       "Cross out choices that are too narrow, too broad or off target.",
                       "For a detail question, find the exact sentence that answers it and match it.",
                   ]),
                   C2,
               ]),
        lesson("RW-IAI-02", "Command of evidence: textual",
               "Pick the quotation or finding that most directly supports, weakens or illustrates a claim.",
               8, [
                   T("What these questions test",
                     "You get a claim and four pieces of evidence. Your job is not to decide whether the claim is true. It is to find the one piece of evidence that would most directly support it (or weaken it, if the question says so).\n\n"
                     "Start by underlining the exact words of the claim. Most claims have two parts, and the right evidence matches both."),
                   W("Worked example: match both parts",
                     "Claim: a researcher argues that bees prefer flowers that are both blue and scented. Which finding would most directly support the claim?",
                     ["The claim has two parts: blue and scented.",
                      "A finding that bees visit blue flowers more often matches only one part.",
                      "A finding that bees visit scented flowers more often also matches only one part.",
                      "A finding that bees visited blue, scented flowers more than blue unscented or scented non-blue flowers matches both parts. That is the answer."],
                     "The finding that compares blue and scented flowers with flowers that have only one of the two features"),
                   C(),
                   T("Support, weaken, illustrate",
                     "Read the question word carefully. Support means the evidence makes the claim more likely. Weaken means it makes the claim less likely. Illustrate means it is an example of what the claim describes.\n\n"
                     "For a poem or story, the claim is often about a character's feeling or a theme. Pick the line that shows that exact feeling, not a line that is merely about the same subject."),
                   K("Remember", [
                       "Underline the claim, and split it into its parts.",
                       "The answer must match every part of the claim.",
                       "Evidence that is true but about something else is a trap.",
                       "Check the verb in the question: support, weaken or illustrate.",
                   ]),
                   C2,
               ]),
        lesson("RW-IAI-03", "Command of evidence: quantitative",
               "Read a table or graph closely enough to pick the choice that uses the data correctly to finish a claim.",
               9, [
                   T("Read the text first, then the graphic",
                     "These questions pair a short text with a table or graph. The text tells you what claim is being made. The graphic holds the numbers.\n\n"
                     "Read the text first and note what it wants to show. Then read the title, the labels and the units of the graphic before looking at any numbers."),
                   W("Worked example: the right comparison",
                     "A student claims that recycling at her school increased between 2021 and 2024. A table shows the tonnes recycled: 2021, 12; 2022, 15; 2023, 14; 2024, 18. Which choice most effectively uses the data to support the claim?",
                     ["Check each choice for accuracy first. 'Recycling rose every year' is false: it fell from 15 in 2022 to 14 in 2023.",
                      "'Recycling fell from 2022 to 2023' is accurate, but it does not support a claim about an increase.",
                      "'The school recycled 18 tonnes in 2024' is accurate but gives no comparison, so it cannot show an increase.",
                      "'Recycling rose from 12 tonnes in 2021 to 18 tonnes in 2024' is accurate and shows the increase the claim describes."],
                     "Recycling rose from 12 tonnes in 2021 to 18 tonnes in 2024"),
                   C(),
                   T("Two checks for every choice",
                     "Every choice must pass two checks. Is it accurate? Every number and comparison must match the graphic. Is it relevant? It must help the claim in the text, not just describe the data.\n\n"
                     "Watch for the wrong row or column, a comparison in the wrong direction, and words like 'all', 'every' or 'only' that the data does not back up."),
                   K("Remember", [
                       "Read the text's claim first, then the title, labels and units.",
                       "A choice must be accurate and must support the claim.",
                       "Check the direction of every comparison.",
                       "Be wary of 'every', 'all' and 'only'.",
                   ]),
                   C2,
               ]),
        lesson("RW-IAI-04", "Inferences",
               "Finish a text with the conclusion that follows most logically from what it says, without adding outside assumptions.",
               8, [
                   T("What an inference is here",
                     "An inference question gives you a short argument with the last step missing. You pick the ending that must follow from what is already said.\n\n"
                     "On this test, a good inference is a small, safe step. It is not a bold guess. If you need to add a fact the text never gave you, the choice is too far."),
                   W("Worked example: the smallest safe step",
                     "A text says a plant grows only in soil with a lot of iron. Scientists found the plant growing on a hillside. Therefore, _______",
                     ["List what we know: the plant needs iron-rich soil, and it grows on this hillside.",
                      "Put them together: the hillside soil must be rich in iron.",
                      "A choice saying the hillside has the most iron in the region adds 'most' and is not supported.",
                      "A choice saying the plant will spread to other hills adds a prediction the text never supports."],
                     "The soil on the hillside likely contains a lot of iron"),
                   C(),
                   T("Follow the logic words",
                     "Look for words that show the structure of the argument: however, because, although, only, unless. They tell you which way the conclusion has to go.\n\n"
                     "If the text sets up a contrast (scientists expected X, however...), the ending usually completes the surprise. If it sets up a rule (only when...), the ending applies the rule."),
                   K("Remember", [
                       "Pick the conclusion that must be true, not one that might be true.",
                       "Do not add outside knowledge or new facts.",
                       "Watch the logic words: however, only, unless, because.",
                       "Extreme words (always, never, all) are usually too strong.",
                   ]),
                   C2,
               ]),
        lesson("RW-CAS-01", "Words in context",
               "Choose the word that fits both the meaning and the tone of the sentence it completes.",
               7, [
                   T("Predict before you look",
                     "Cover the choices. Read the sentence and fill the blank with your own simple word. Then pick the choice closest to your word.\n\n"
                     "The clues are almost always nearby: a contrast word (but, although), a cause (because, so) or a description that restates the missing idea."),
                   W("Worked example: use the contrast",
                     "Although the scientist's early results were _______, later experiments confirmed her theory beyond doubt.",
                     ["'Although' sets up a contrast with 'confirmed beyond doubt'.",
                      "So the early results must have been unclear or uncertain.",
                      "A word like 'inconclusive' fits. A word like 'impressive' does not contrast. A word like 'false' is too strong, since the theory turned out right."],
                     "inconclusive"),
                   C(),
                   T("Common meaning versus meaning here",
                     "Some questions ask what a familiar word means in this sentence. A word like 'sharp' can mean pointed, clever, sudden or harsh. Replace the word with each choice and read the sentence again; only one keeps the meaning.\n\n"
                     "Precision matters too. 'Big' and 'enormous' are close, but if the text says the change was slight, neither fits."),
                   K("Remember", [
                       "Predict your own word before reading the choices.",
                       "Look for contrast and cause words near the blank.",
                       "Plug each choice back into the sentence.",
                       "Match the strength and tone, not just the general meaning.",
                   ]),
                   C2,
               ]),
        lesson("RW-CAS-02", "Text structure and purpose",
               "Say what a text, or one sentence in it, is doing: describing, arguing, contrasting, giving an example or raising a problem.",
               8, [
                   T("Describe the job, not the topic",
                     "A purpose question asks why the writer wrote the text or a sentence. The answer is a verb: to describe, to explain, to argue, to contrast, to question, to illustrate.\n\n"
                     "Many wrong choices name the right topic with the wrong verb. A text about volcanoes might describe one, argue about one or challenge an old theory about one."),
                   W("Worked example: the role of one sentence",
                     "A text: Many people assume octopuses are solitary. Divers recently filmed dozens of octopuses sharing dens in one bay. The finding suggests some species are more social than expected. What is the function of the first sentence?",
                     ["Ask what the rest of the text does with the first sentence. It challenges it.",
                      "So the first sentence sets up a common belief that the rest of the text questions.",
                      "A choice saying it 'presents the main finding' is wrong: the finding comes second.",
                      "A choice saying it 'gives evidence for the conclusion' is wrong: it is the view being challenged."],
                     "It presents a common assumption that the rest of the text calls into question"),
                   C(),
                   T("Map the text in three words",
                     "Before reading the choices, label each sentence with a short tag: claim, example, contrast, result, question. Then the overall structure is easy to see, for example 'old view, new finding, conclusion'.\n\n"
                     "Match the choice to your map. If a choice mentions something your map does not have, such as a solution or a comparison of two studies, cross it out."),
                   K("Remember", [
                       "The answer is a verb: what the writer is doing.",
                       "Tag each sentence: claim, example, contrast, result.",
                       "For one sentence, ask how the rest of the text uses it.",
                       "Right topic with the wrong verb is the most common trap.",
                   ]),
                   C2,
               ]),
        lesson("RW-CAS-03", "Cross-text connections",
               "Compare two short texts on the same topic and predict how one author would respond to the other.",
               9, [
                   T("Find each author's main point first",
                     "Two short texts share a topic but usually not a view. Before reading the question, write a few words for each: what does Text 1 claim, and what does Text 2 claim?\n\n"
                     "Then find the relationship. Does Text 2 agree, disagree, add a condition, or offer a different explanation?"),
                   W("Worked example: how would the author respond?",
                     "Text 1: A historian argues that a city grew because of its port. Text 2: Another historian notes that the city grew fastest after a railway arrived, decades after the port opened. How would the author of Text 2 most likely respond to Text 1?",
                     ["Text 1 main point: the port caused the growth.",
                      "Text 2 main point: the fastest growth came with the railway.",
                      "So Text 2's author would say the port was not the main cause, or not the only one.",
                      "A choice saying Text 2's author would reject that the port mattered at all is too strong: Text 2 only says the railway mattered more."],
                     "By arguing that the railway, not the port alone, best explains the city's growth"),
                   C(),
                   T("Strength matters",
                     "Disagreement comes in sizes. 'Completely wrong' is rare; 'incomplete' or 'overstated' is common. Choose the choice that matches how strongly the second text actually pushes back.\n\n"
                     "Also check direction: the question may ask how Text 1's author would respond to Text 2. Keep the names straight."),
                   K("Remember", [
                       "Summarise each text in a few words before reading the choices.",
                       "Name the relationship: agree, disagree, qualify or add.",
                       "Match the strength of the disagreement.",
                       "Check which author is responding to which.",
                   ]),
                   C2,
               ]),
        lesson("RW-EOI-01", "Transitions",
               "Pick the linking word or phrase that shows the real relationship between two ideas.",
               7, [
                   T("Name the relationship, then the word",
                     "Read the sentence before the blank and the sentence after it. Ask how they relate. Then pick the word that names that relationship.\n\n"
                     "The main families: adding (also, furthermore), contrast (however, nevertheless), cause and result (therefore, as a result), example (for instance), sequence (then, finally), and similarity (similarly, likewise)."),
                   W("Worked example: result or contrast?",
                     "The bridge was closed for repairs for three months. _______, traffic on the nearby ferry doubled.",
                     ["The first sentence gives a cause: the bridge closed.",
                      "The second gives what happened because of it: more people took the ferry.",
                      "That is cause and result, so 'As a result' fits.",
                      "'However' would suggest a surprise, and 'For example' would need the second sentence to be an instance of the first."],
                     "As a result"),
                   C(),
                   T("Watch the trap pairs",
                     "Two contrast words are not always interchangeable. 'However' shows a simple contrast. 'Nevertheless' means 'in spite of that'. 'Instead' means one thing replaced another.\n\n"
                     "Similarly, 'therefore' is a logical conclusion, while 'then' is just time order. Read the two ideas aloud with your choice between them and listen for whether it makes sense."),
                   K("Remember", [
                       "Ignore the choices until you have named the relationship.",
                       "Contrast, result, addition, example, sequence and similarity are the main families.",
                       "Within a family, check the exact shade of meaning.",
                       "Read the two sentences with the word between them to test it.",
                   ]),
                   C2,
               ]),
        lesson("RW-EOI-02", "Rhetorical synthesis (notes questions)",
               "Use a student's notes to write a sentence that meets one specific goal.",
               8, [
                   T("The goal is the whole question",
                     "You get a list of notes and a goal, such as 'emphasise a difference between the two studies' or 'introduce the scientist to a new audience'. Every choice is accurate to the notes. Only one meets the goal.\n\n"
                     "So read the goal first and underline its key words. You barely need the notes until you check the final answer."),
                   W("Worked example: meet the exact goal",
                     "Notes: Lake A is 40 metres deep. Lake B is 12 metres deep. Both lakes formed from glaciers. Goal: emphasise a difference between the two lakes.",
                     ["The goal word is 'difference'.",
                      "A choice saying both lakes formed from glaciers states a similarity, so it fails.",
                      "A choice giving only Lake A's depth does not compare anything.",
                      "A choice saying Lake A, at 40 metres, is more than three times as deep as Lake B, at 12 metres, states a difference."],
                     "The choice comparing the two depths"),
                   C(),
                   T("Audience and purpose goals",
                     "Some goals name an audience: 'for readers unfamiliar with the topic'. Those need a choice that explains or defines things, not one that assumes knowledge.\n\n"
                     "Other goals name a purpose: 'present the study's aim and method'. Check that the choice includes both the aim and the method, not just one."),
                   K("Remember", [
                       "Read the goal first and underline its key words.",
                       "All choices are true to the notes; only one meets the goal.",
                       "Check every part of the goal is met.",
                       "Audience goals need explanation; comparison goals need two things compared.",
                   ]),
                   C2,
               ]),
        lesson("RW-SEC-02", "Form, structure and sense",
               "Make verbs agree with their subjects, keep tenses consistent, and choose the right pronoun, possessive and modifier.",
               9, [
                   T("Find the real subject",
                     "Agreement questions hide the subject. In 'The list of new rules _______ posted on the wall', the subject is 'list', not 'rules'. So the verb is 'was', not 'were'.\n\n"
                     "Cross out phrases that start with of, with, along with or that, and the subject is easier to see."),
                   W("Worked example: subject and verb",
                     "The collection of letters written by early settlers _______ now kept in the city museum.",
                     ["Cross out 'of letters written by early settlers'.",
                      "What is left: The collection _______ now kept.",
                      "'Collection' is singular, so the verb is 'is'."],
                     "is"),
                   C(),
                   T("Tense, pronouns and possessives",
                     "Tense: match the time frame the rest of the text uses. If the text tells a past event, stay in the past unless a clue word (now, today) shifts it.\n\n"
                     "Pronouns: 'it' and 'its' for a singular thing, 'they' and 'their' for plural. 'Its' is possessive; 'it's' means 'it is'.\n\n"
                     "Possessives: one student's book, two students' books, the children's books.\n\n"
                     "Modifiers: a describing phrase at the start of a sentence must describe the word right after the comma. 'Walking to school, the rain started' says the rain was walking."),
                   K("Remember", [
                       "Cross out the extra phrase to find the subject.",
                       "Keep the tense the text is already using.",
                       "Its means belonging to it; it's means it is.",
                       "An opening describing phrase must sit next to the thing it describes.",
                   ]),
                   C2,
               ]),
    ]
