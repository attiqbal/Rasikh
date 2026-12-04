"""Reading and Writing items built on public-domain literary excerpts.

Each excerpt is copied word for word from a public-domain text (Project Gutenberg editions, as
packaged in the NLTK `gutenberg` corpus). Every author died before 1940, so the texts are in
the public domain in the United States and in countries that protect works for life plus 70
years. The excerpt and its locator are recorded on each item (`source_text`), and the licence
is the register entry `public-domain-literature` in content/sat/blueprint/source_register.json.
The questions, choices and explanations are original Examutor writing. We do not use the
Project Gutenberg name or trademark.

Run from the repo root: python3 scripts/bank/rw_open_pd.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "content" / "sat" / "items" / "rw-open-public-domain.json"
NOW = "2026-11-02"
DECL = ("Passage: public-domain text, quoted word for word (see source_text). Question, choices and "
        "explanations: original Examutor writing. Not copied from any College Board item.")

WORKS = {
    "persuasion": ("Jane Austen", 1817, "novel", "Persuasion", 1817, "austen-persuasion.txt"),
    "emma": ("Jane Austen", 1815, "novel", "Emma", 1817, "austen-emma.txt"),
    "sense": ("Jane Austen", 1811, "novel", "Sense and Sensibility", 1817, "austen-sense.txt"),
    "edgeworth": ("Maria Edgeworth", 1796, "story collection", "The Parent's Assistant", 1849,
                  "edgeworth-parents.txt"),
    "moby": ("Herman Melville", 1851, "novel", "Moby-Dick", 1891, "melville-moby_dick.txt"),
    "thursday": ("G. K. Chesterton", 1908, "novel", "The Man Who Was Thursday", 1936,
                 "chesterton-thursday.txt"),
    "ball": ("G. K. Chesterton", 1909, "novel", "The Ball and the Cross", 1936, "chesterton-ball.txt"),
}

# Excerpts, keyed by short id: (work, paragraph number in the corpus file, exact text).
P = {
    "anne_years": ("persuasion", 205, "Soon, however, she began to reason with herself, and try to be feeling less. Eight years, almost eight years had passed, since all had been given up. How absurd to be resuming the agitation which such an interval had banished into distance and indistinctness! What might not eight years do? Events of every description, changes, alienations, removals--all, all must be comprised in it, and oblivion of the past-- how natural, how certain too! It included nearly a third part of her own life."),
    "anne_heard": ("persuasion", 348, "The sounds were retreating, and Anne distinguished no more. Her own emotions still kept her fixed. She had much to recover from, before she could move. The listener's proverbial fate was not absolutely hers; she had heard no evil of herself, but she had heard a great deal of very painful import. She saw how her own character was considered by Captain Wentworth, and there had been just that degree of feeling and curiosity about her in his manner which must give her extreme agitation."),
    "anne_room": ("persuasion", 640, "In her own room, she tried to comprehend it. Well might Charles wonder how Captain Wentworth would feel! Perhaps he had quitted the field, had given Louisa up, had ceased to love, had found he did not love her. She could not endure the idea of treachery or levity, or anything akin to ill usage between him and his friend. She could not endure that such a friendship as theirs should be severed unfairly."),
    "sisters": ("persuasion", 729, "Very, very happy were both Elizabeth and Anne Elliot as they walked in. Elizabeth arm in arm with Miss Carteret, and looking on the broad back of the dowager Viscountess Dalrymple before her, had nothing to wish for which did not seem within her reach; and Anne--but it would be an insult to the nature of Anne's felicity, to draw any comparison between it and her sister's; the origin of one all selfish vanity, of the other all generous attachment."),
    "weston": ("emma", 1521, "Mrs. Weston was most comfortably pleased on the occasion. Her looks and words had nothing to restrain them. She was happy, she knew she was happy, and knew she ought to be happy. Her congratulations were warm and open; but Emma could not speak so fluently. _She_ was a little occupied in weighing her own feelings, and trying to understand the degree of her agitation, which she rather thought was considerable."),
    "gipsies": ("emma", 1663, "The gipsies did not wait for the operations of justice; they took themselves off in a hurry. The young ladies of Highbury might have walked again in safety before their panic began, and the whole history dwindled soon into a matter of little importance but to Emma and her nephews:--in her imagination it maintained its ground, and Henry and John were still asking every day for the story of Harriet and the gipsies, and still tenaciously setting her right if she varied in the slightest particular from the original recital."),
    "elton": ("emma", 1624, "Mrs. Weston said no more; and Emma could imagine with what surprize and mortification she must be returning to her seat. This was Mr. Elton! the amiable, obliging, gentle Mr. Elton.-- She looked round for a moment; he had joined Mr. Knightley at a little distance, and was arranging himself for settled conversation, while smiles of high glee passed between him and his wife."),
    "marianne_hope": ("sense", 182, "Marianne began now to perceive that the desperation which had seized her at sixteen and a half, of ever seeing a man who could satisfy her ideas of perfection, had been rash and unjustifiable. Willoughby was all that her fancy had delineated in that unhappy hour and in every brighter period, as capable of attaching her; and his behaviour declared his wishes to be in that respect as earnest, as his abilities were strong."),
    "marianne_submits": ("sense", 1087, "Marianne had promised to be guided by her mother's opinion, and she submitted to it therefore without opposition, though it proved perfectly different from what she wished and expected, though she felt it to be entirely wrong, formed on mistaken grounds, and that by requiring her longer continuance in London it deprived her of the only possible alleviation of her wretchedness, the personal sympathy of her mother, and doomed her to such society and such scenes as must prevent her ever knowing a moment's rest."),
    "widow": ("edgeworth", 2, "Near the ruins of the castle of Rossmore, in Ireland, is a small cabin, in which there once lived a widow and her four children. As long as she was able to work, she was very industrious, and was accounted the best spinner in the parish; but she overworked herself at last, and fell ill, so that she could not sit to her wheel as she used to do, and was obliged to give it up to her eldest daughter, Mary."),
    "mary_fair": ("edgeworth", 79, "It was in vain that Mary related the fact. She saw that she gained no belief, as her character was not known to this man, or to any of those who were present. She left the fair as soon as she could; and though she struggled against it, she felt very melancholy. Still she exerted herself every day at her little manufacture; and she endeavoured to console herself by reflecting that she had two friends left who would not give up her character, and who continued steadily to protect her and her sisters."),
    "susan": ("edgeworth", 721, "\"Some of them! All of them, I think, seem to be wrong, if I can read,\" said her father, rather angrily, and he pointed out to her sundry strange mistakes. Her head, indeed, had been running upon her poor lamb. She corrected all the mistakes with so much patience, and bore to be blamed with so much good humour, that her father at last said, that it was impossible ever to scold Susan, without being in the wrong at the last."),
    "brian": ("edgeworth", 981, "Brian, after the shop was shut up at night, used to amuse himself with reading some little books which the schoolmaster who formerly taught him arithmetic was so good as to lend him. Amongst these he one evening met with a little book full of the history of birds and beasts; he looked immediately to see whether the pigeon was mentioned amongst the birds, and, to his great joy, he found a full description and history of his favourite bird."),
    "partners": ("edgeworth", 1840, "Oakly laughed at his own folly, in having been persuaded to go to law about the plum-tree; and he, in process of time, so completely conquered his early prejudice against Scotchmen, that he and Grant became partners in business. Mr. Grant's book-LARNING and knowledge of arithmetic he found highly useful to him; and he, on his side, possessed a great many active, good qualities, which became serviceable to his partner."),
    "grapes": ("edgeworth", 3141, "Francisco, as he was coming from his father's vineyard with a large dish of purple and white grapes upon his head, and a basket of melons and figs hanging upon his arm, chanced to see Piedro seated in this melancholy posture. Touched with compassion, Francisco approached him softly; his footsteps were not heard upon the sands, and Piedro did not perceive that anyone was near him till he felt something cold touch his hand; he then started, and, looking up, saw a bunch of grapes, which Francisco was holding over his head."),
    "christmas": ("moby", 597, "At last the anchor was up, the sails were set, and off we glided. It was a short, cold Christmas; and as the short northern day merged into night, we found ourselves almost broad upon the wintry ocean, whose freezing spray cased us in ice, as in polished armor. The long rows of teeth on the bulwarks glistened in the moonlight; and like the white ivory tusks of some huge elephant, vast curving icicles depended from the bows."),
    "colonel": ("thursday", 1038, "NEXT morning five bewildered but hilarious people took the boat for Dover. The poor old Colonel might have had some cause to complain, having been first forced to fight for two factions that didn't exist, and then knocked down with an iron lantern. But he was a magnanimous old gentleman, and being much relieved that neither party had anything to do with dynamite, he saw them off on the pier with great geniality."),
    "elephant": ("thursday", 1123, "The beast outstripped the cabs. They lost him round several corners, and when they came to one of the gates of the Earl's Court Exhibition they found themselves finally blocked. In front of them was an enormous crowd; in the midst of it was an enormous elephant, heaving and shuddering as such shapeless creatures do. But the President had disappeared."),
    "morning": ("ball", 415, "Evan MacIan came out the next morning into the little garden to a fresh silver day, his long face looking more austere than ever in that cold light, his eyelids a little heavy. He carried one of the swords. Turnbull was in the little house behind him, demolishing the end of an early breakfast and humming a tune to himself, which could be heard through the open window. A moment or two later he leapt to his feet and came out into the sunlight, still munching toast, his own sword stuck under his arm like a walking-stick."),
    "ridge": ("ball", 865, "Turnbull ran off ahead with a rapidity now far greater than his rival's, and soon vanished over the disputed sand-hill. Then five minutes passed, and then seven minutes; and MacIan bit his lip and swung his sword, and the other did not reappear. Finally, with a Gaelic oath, Evan started forward to the rescue, and almost at the same moment the small figure of the missing man appeared on the ridge against the sky."),
}


def intro(pid: str) -> str:
    work = WORKS[P[pid][0]]
    author, year, kind, title = work[0], work[1], work[2], work[3]
    return f"The following text is from {author}'s {year} {kind} {title}."


def stimulus(pid: str) -> str:
    return f"{intro(pid)}\n\n{P[pid][2]}"


TAG = {"RW-IAI-01": "IAI1", "RW-IAI-02": "IAI2", "RW-CAS-01": "CAS1", "RW-CAS-02": "CAS2"}
DOMAIN = {"RW-IAI-01": "Information and Ideas", "RW-IAI-02": "Information and Ideas",
          "RW-CAS-01": "Craft and Structure", "RW-CAS-02": "Craft and Structure"}
COUNT: dict[str, int] = {}


def item(skill: str, pid: str, stem: str, options: list[str], key: str, explanation: str,
         why: dict[str, tuple[str, str]], difficulty: int, seconds: int = 75) -> dict:
    """`why` maps each wrong letter to (trap code, rationale)."""
    COUNT[skill] = COUNT.get(skill, 0) + 1
    work = WORKS[P[pid][0]]
    assert len(options) == 4 and key in "ABCD" and set(why) == set("ABCD") - {key}
    return {
        "question_id": f"EX-RW-PD-{TAG[skill]}-{COUNT[skill]:03d}",
        "version": 1,
        "status": "draft",
        "tier": "exam_grade_candidate",
        "section": "reading_writing",
        "domain": DOMAIN[skill],
        "skill_id": skill,
        "difficulty_initial": difficulty,
        "answer_type": "multiple_choice",
        "stimulus": stimulus(pid),
        "stem": stem,
        "options": [f"{letter}) {text}" for letter, text in zip("ABCD", options)],
        "correct_answer": key,
        "explanation": explanation,
        "distractor_rationales": {k: v[1] for k, v in sorted(why.items())},
        "distractor_traps": {k: v[0] for k, v in sorted(why.items())},
        "provenance": "licensed_open",
        "license_source": "public-domain-literature",
        "source_text": {
            "author": work[0], "author_died": work[4], "title": work[3], "first_published": work[1],
            "edition": "Project Gutenberg etext as packaged in the NLTK gutenberg corpus",
            "corpus_file": work[5], "paragraph": P[pid][1], "excerpt": "verbatim",
        },
        "copyright_declaration": DECL,
        "author": "Claude (AI-assisted questions on a public-domain passage)",
        "estimated_time_seconds": seconds,
        "created_at": NOW,
        "updated_at": NOW,
        "validation_results": {"key_verified_by": "author-check; needs independent blind solve",
                               "difficulty_basis": "author"},
    }


MAIN = "Which choice best states the main idea of the text?"
FUNC = "Which choice best describes the function of the sentence in square brackets in the text as a whole?"
PURPOSE = "Which choice best describes the overall structure of the text?"
WIC = "As used in the text, what does the word \"{w}\" most nearly mean?"
QUOTE = "Which quotation from the text most effectively illustrates the claim?"


def bracket(pid: str, sentence: str) -> str:
    text = P[pid][2]
    assert sentence in text, sentence
    return f"{intro(pid)}\n\n" + text.replace(sentence, f"[{sentence}]", 1)


def iai1() -> list[dict]:
    s = "RW-IAI-01"
    return [
        item(s, "anne_years", MAIN, [
            "Anne regrets the choices she made eight years earlier and wishes she could undo them.",
            "Anne tries to calm her feelings by telling herself that eight years is long enough to have changed everything.",
            "Anne is surprised to learn how many events have taken place during the past eight years.",
            "Anne decides that she has wasted nearly a third of her life worrying about the past.",
        ], "B", "Anne 'began to reason with herself' and argues that eight years must have brought change and forgetting; that effort to feel less is the main idea.",
            {"A": ("unsup", "The text never says she wishes to undo her choices."),
             "C": ("misread", "She imagines what eight years 'might' do; she does not learn of actual events."),
             "D": ("ovr", "The 'third part of her own life' measures the time; she does not call it wasted.")}, 3),
        item(s, "widow", MAIN, [
            "A widow who had been the best spinner in her parish became too ill to work, so her eldest daughter took over the spinning.",
            "A family living near a ruined castle in Ireland was forced to leave its cabin.",
            "A mother taught all four of her children to spin so that the family could earn more money.",
            "Mary was a more skilful spinner than her mother had ever been.",
        ], "A", "The text tells how the hard-working widow overworked herself, fell ill and gave her wheel to Mary.",
            {"B": ("unsup", "The family still lives in the cabin; nothing says they leave."),
             "C": ("unsup", "Only Mary takes over the wheel; teaching all four is never mentioned."),
             "D": ("unsup", "The mother is called the best spinner; Mary's skill is not compared.")}, 1),
        item(s, "partners", MAIN, [
            "Oakly wins his lawsuit about the plum-tree and then forgives Grant.",
            "Grant teaches Oakly arithmetic so that Oakly can run his business alone.",
            "Oakly overcomes his early prejudice, and he and Grant become partners who each benefit from the other's strengths.",
            "Oakly comes to believe that knowledge from books is more useful than active, practical qualities.",
        ], "C", "Oakly 'conquered his early prejudice', the two became partners, and each found the other's qualities useful.",
            {"A": ("unsup", "Oakly laughs at his folly in going to law; the text does not say he won."),
             "B": ("rev", "Grant's arithmetic is useful to Oakly in their joint business, not so Oakly can work alone."),
             "D": ("opp", "The text values both kinds of quality, each serving the partner.")}, 2),
        item(s, "colonel", MAIN, [
            "The Colonel is angry at the five travellers for involving him in a fight.",
            "Five travellers must hurry to Dover before the Colonel can complain about them.",
            "The Colonel learns that the factions he fought for were planning to use dynamite.",
            "Despite having been badly treated, the Colonel is generous and cheerful as he sees the travellers off.",
        ], "D", "The text admits he 'might have had some cause to complain' but says he was magnanimous and saw them off with 'great geniality'.",
            {"A": ("opp", "He could have complained but instead is good-natured."),
             "B": ("unsup", "Nothing suggests they are fleeing the Colonel."),
             "C": ("opp", "He is relieved that neither party had anything to do with dynamite.")}, 2),
        item(s, "sisters", MAIN, [
            "Elizabeth is happier than Anne because she is walking with Miss Carteret.",
            "Both sisters are very happy, but the narrator suggests that Anne's happiness comes from a far better source than Elizabeth's.",
            "Anne envies the attention that Elizabeth receives from the dowager Viscountess.",
            "Anne and Elizabeth are happy for exactly the same reasons.",
        ], "B", "Both are 'very, very happy', but Elizabeth's joy comes from 'selfish vanity' and Anne's from 'generous attachment'.",
            {"A": ("rev", "The narrator ranks Anne's happiness above her sister's, not below."),
             "C": ("unsup", "Envy is never mentioned."),
             "D": ("opp", "The text contrasts the sources of their happiness.")}, 3),
        item(s, "brian", MAIN, [
            "Brian is delighted to find a full description of his favourite bird in a borrowed book.",
            "Brian closes the shop early so that he can read about birds and beasts.",
            "Brian's old schoolmaster teaches him the history of pigeons.",
            "Brian prefers reading about birds to studying arithmetic.",
        ], "A", "In a book lent by his old schoolmaster, Brian finds 'to his great joy' a full description of the pigeon.",
            {"B": ("misread", "He reads after the shop is shut, not by closing it early."),
             "C": ("misread", "The schoolmaster lends the books; the book holds the history."),
             "D": ("unsup", "The text does not compare his interest in birds with arithmetic.")}, 1),
        item(s, "marianne_submits", MAIN, [
            "Marianne persuades her mother to let her leave London.",
            "Marianne is pleased that her mother's advice matches her own wishes.",
            "Marianne refuses to follow her mother's advice because she thinks it is mistaken.",
            "Marianne keeps her promise to follow her mother's opinion even though she believes it is wrong and will make her more unhappy.",
        ], "D", "She 'submitted to it therefore without opposition, though' she felt it was entirely wrong and would deny her any relief.",
            {"A": ("opp", "She stays longer in London, as her mother's opinion requires."),
             "B": ("opp", "The opinion is 'perfectly different from what she wished'."),
             "C": ("opp", "She submits 'without opposition'.")}, 2),
        item(s, "gipsies", MAIN, [
            "The young ladies of Highbury remain frightened long after the gipsies leave.",
            "Although the incident with the gipsies soon seems unimportant to most people, it stays vivid for Emma and her young nephews.",
            "Emma's nephews are afraid of the gipsies and ask her for protection every day.",
            "The gipsies are punished for their actions before they leave Highbury.",
        ], "B", "The 'whole history dwindled' for most, but in Emma's imagination 'it maintained its ground' and her nephews ask for the story daily.",
            {"A": ("opp", "They 'might have walked again in safety before their panic began'."),
             "C": ("misread", "The nephews ask for the story, not for protection."),
             "D": ("opp", "The gipsies 'did not wait for the operations of justice'.")}, 3),
    ]


def iai2() -> list[dict]:
    s = "RW-IAI-02"

    def q(pid: str, claim: str, options: list[str], key: str, expl: str,
          why: dict[str, tuple[str, str]], diff: int) -> dict:
        for o in options:
            assert o.strip('"') in P[pid][2], o
        it = item(s, pid, QUOTE, options, key, expl, why, diff)
        it["stimulus"] = f"{stimulus(pid)}\n\nClaim: {claim}"
        return it

    return [
        q("weston", "Emma reacts to the news less openly than Mrs. Weston does.", [
            "\"Mrs. Weston was most comfortably pleased on the occasion.\"",
            "\"She was happy, she knew she was happy, and knew she ought to be happy.\"",
            "\"Her congratulations were warm and open; but Emma could not speak so fluently.\"",
            "\"Her looks and words had nothing to restrain them.\"",
        ], "C", "Only this quotation sets Mrs. Weston's open congratulations against Emma's difficulty in speaking.",
            {"A": ("part", "Describes Mrs. Weston only; Emma is not mentioned."),
             "B": ("part", "Describes Mrs. Weston's happiness, with no comparison to Emma."),
             "D": ("part", "Describes Mrs. Weston only.")}, 2),
        q("mary_fair", "Although Mary is unhappy, she keeps working and looks for comfort.", [
            "\"It was in vain that Mary related the fact.\"",
            "\"Still she exerted herself every day at her little manufacture; and she endeavoured to console herself\"",
            "\"She saw that she gained no belief, as her character was not known to this man\"",
            "\"She left the fair as soon as she could\"",
        ], "B", "'Still she exerted herself every day' shows her continuing to work, and 'endeavoured to console herself' shows her seeking comfort.",
            {"A": ("det", "Shows her failure to be believed, not her persistence."),
             "C": ("det", "Explains why she was not believed."),
             "D": ("opp", "Shows her leaving, not persisting.")}, 2),
        q("susan", "Susan accepts criticism calmly.", [
            "\"Her head, indeed, had been running upon her poor lamb.\"",
            "\"said her father, rather angrily, and he pointed out to her sundry strange mistakes\"",
            "\"Some of them! All of them, I think, seem to be wrong, if I can read,\"",
            "\"She corrected all the mistakes with so much patience, and bore to be blamed with so much good humour\"",
        ], "D", "Correcting mistakes 'with so much patience' and bearing blame 'with so much good humour' is calm acceptance of criticism.",
            {"A": ("det", "Explains why she made mistakes, not how she took criticism."),
             "B": ("part", "Describes the father's anger, not Susan's response."),
             "C": ("part", "This is the criticism itself, not her reaction to it.")}, 1),
        q("grapes", "Francisco treats Piedro with gentle kindness.", [
            "\"Touched with compassion, Francisco approached him softly\"",
            "\"Francisco, as he was coming from his father's vineyard with a large dish of purple and white grapes upon his head\"",
            "\"Piedro did not perceive that anyone was near him\"",
            "\"chanced to see Piedro seated in this melancholy posture\"",
        ], "A", "'Compassion' shows kindness and 'approached him softly' shows gentleness.",
            {"B": ("det", "Describes what Francisco is carrying, not how he treats Piedro."),
             "C": ("part", "Describes Piedro's state, not Francisco's kindness."),
             "D": ("part", "Shows Piedro's sadness, not Francisco's response.")}, 2),
        q("anne_room", "Anne cares deeply that a friendship between two men should not be harmed.", [
            "\"In her own room, she tried to comprehend it.\"",
            "\"Well might Charles wonder how Captain Wentworth would feel!\"",
            "\"She could not endure that such a friendship as theirs should be severed unfairly.\"",
            "\"Perhaps he had quitted the field, had given Louisa up, had ceased to love\"",
        ], "C", "'Could not endure' shows how deeply she cares, and the object is the friendship being 'severed unfairly'.",
            {"A": ("det", "Shows her thinking, not her concern for the friendship."),
             "B": ("part", "Reports Charles's curiosity, not Anne's concern."),
             "D": ("det", "Speculates about Wentworth's feelings for Louisa, not the friendship.")}, 3),
        q("morning", "Turnbull is in a more relaxed mood than MacIan.", [
            "\"He carried one of the swords.\"",
            "\"Evan MacIan came out the next morning into the little garden to a fresh silver day\"",
            "\"his long face looking more austere than ever in that cold light, his eyelids a little heavy\"",
            "\"Turnbull was in the little house behind him, demolishing the end of an early breakfast and humming a tune to himself\"",
        ], "D", "Eating breakfast and 'humming a tune' shows Turnbull at ease; the other choices describe only MacIan or the morning.",
            {"A": ("det", "Describes MacIan's sword, not Turnbull's mood."),
             "B": ("det", "Describes the morning, not either man's mood."),
             "C": ("part", "Shows MacIan's stern mood but says nothing about Turnbull.")}, 2),
        q("ridge", "MacIan grows anxious while he waits for Turnbull.", [
            "\"Turnbull ran off ahead with a rapidity now far greater than his rival's\"",
            "\"Then five minutes passed, and then seven minutes; and MacIan bit his lip and swung his sword\"",
            "\"soon vanished over the disputed sand-hill\"",
            "\"the small figure of the missing man appeared on the ridge against the sky\"",
        ], "B", "The passing minutes and MacIan biting his lip and swinging his sword show growing anxiety.",
            {"A": ("det", "Describes Turnbull's speed, not MacIan's feelings."),
             "C": ("det", "Describes Turnbull disappearing, not MacIan's reaction."),
             "D": ("det", "Describes Turnbull reappearing, which ends the wait.")}, 2),
        q("anne_heard", "What Anne overhears upsets her, even though nobody spoke badly of her.", [
            "\"The sounds were retreating, and Anne distinguished no more.\"",
            "\"she had heard no evil of herself, but she had heard a great deal of very painful import\"",
            "\"She saw how her own character was considered by Captain Wentworth\"",
            "\"Her own emotions still kept her fixed.\"",
        ], "B", "This quotation contains both parts of the claim: 'no evil of herself' and 'very painful import'.",
            {"A": ("det", "Describes the conversation fading, not her reaction."),
             "C": ("part", "Shows what she learned but not that it upset her or that nobody spoke badly of her."),
             "D": ("part", "Shows strong emotion but not the 'no evil of herself' part of the claim.")}, 3),
    ]


def cas1() -> list[dict]:
    s = "RW-CAS-01"

    def w(pid: str, word: str, options: list[str], key: str, expl: str,
          why: dict[str, tuple[str, str]], diff: int) -> dict:
        assert word in P[pid][2], word
        return item(s, pid, WIC.format(w=word), options, key, expl, why, diff, seconds=50)

    return [
        w("christmas", "depended", ["relied", "hung", "trusted", "waited"], "B",
          "Icicles 'depended from the bows' means they hung down from the front of the ship.",
          {"A": ("word", "The everyday meaning of 'depend'; icicles cannot rely on anything."),
           "C": ("word", "Another everyday meaning that makes no sense for icicles."),
           "D": ("irr", "Nothing in the sentence suggests waiting.")}, 3),
        w("susan", "bore", ["carried", "tired", "tolerated", "produced"], "C",
          "She 'bore to be blamed with so much good humour': she put up with the blame.",
          {"A": ("word", "'Bore' can mean carried, but blame is not carried here."),
           "B": ("word", "Confuses 'bore' with 'bored'."),
           "D": ("word", "'Bore' can mean produced, as fruit, which does not fit blame.")}, 2),
        w("colonel", "magnanimous", ["generous", "enormous", "wealthy", "forgetful"], "A",
          "He forgives his rough treatment and sees them off kindly: he is generous in spirit.",
          {"B": ("word", "Sounds like 'magna' (great size) but the word describes character."),
           "C": ("unsup", "Nothing in the text concerns money."),
           "D": ("unsup", "He remembers what happened; he simply does not hold it against them.")}, 2),
        w("marianne_hope", "delineated", ["erased", "pictured", "measured", "warned"], "B",
          "Willoughby was everything her 'fancy had delineated': everything her imagination had pictured.",
          {"A": ("opp", "The opposite of drawing or describing."),
           "C": ("word", "Lines can measure, but fancy imagines rather than measures."),
           "D": ("irr", "Nothing suggests a warning.")}, 4),
        w("marianne_submits", "alleviation", ["cause", "memory", "relief", "warning"], "C",
          "Her mother's sympathy was the 'only possible alleviation of her wretchedness': the only relief from it.",
          {"A": ("opp", "Sympathy would ease her misery, not cause it."),
           "B": ("irr", "Nothing refers to remembering."),
           "D": ("irr", "Nothing refers to warning.")}, 3),
        w("anne_years", "interval", ["pause in a concert", "period of time", "space between objects", "short break"], "B",
          "'Such an interval' refers back to the 'eight years' that had passed.",
          {"A": ("word", "A real meaning of 'interval', but not this one."),
           "C": ("word", "The text is about time, not physical space."),
           "D": ("tone", "Eight years is not a short break.")}, 2),
        w("sisters", "felicity", ["luck", "happiness", "kindness", "pride"], "B",
          "The text compares Anne's and Elizabeth's happiness, which both sisters feel in the first sentence.",
          {"A": ("word", "Close, but the text is about how happy the sisters are, not chance."),
           "C": ("det", "Anne is kind, but the word refers to her happy state."),
           "D": ("opp", "Pride or vanity is how the text describes Elizabeth, in contrast to Anne.")}, 3),
        w("gipsies", "tenaciously", ["persistently", "rudely", "nervously", "quietly"], "A",
          "The boys keep correcting her 'if she varied in the slightest particular': they are persistent.",
          {"B": ("unsup", "Nothing says the boys were rude."),
           "C": ("irr", "Nothing suggests nervousness."),
           "D": ("irr", "The word is about holding on, not volume.")}, 3),
    ]


def cas2() -> list[dict]:
    s = "RW-CAS-02"

    def f(pid: str, sentence: str, options: list[str], key: str, expl: str,
          why: dict[str, tuple[str, str]], diff: int) -> dict:
        it = item(s, pid, FUNC, options, key, expl, why, diff)
        it["stimulus"] = bracket(pid, sentence)
        return it

    return [
        f("elephant", "But the President had disappeared.", [
            "It explains why the crowd had gathered.",
            "It reveals that, despite the chase, the pursuers have lost the person they were after.",
            "It describes the elephant's behaviour in more detail.",
            "It suggests that the President was hiding inside the crowd.",
        ], "B", "After the elephant is found, 'But' introduces the twist that the President, whom they were chasing, is gone.",
            {"A": ("unsup", "The sentence gives no reason for the crowd."),
             "C": ("misread", "The elephant is described in the previous sentence."),
             "D": ("unsup", "The text says only that he had disappeared, not where he went.")}, 2),
        f("weston", "Mrs. Weston was most comfortably pleased on the occasion.", [
            "It introduces a reaction that the text later contrasts with Emma's.",
            "It explains why Emma is agitated.",
            "It suggests that Mrs. Weston is pretending to be pleased.",
            "It summarises the news that Emma has received.",
        ], "A", "The first sentence sets up Mrs. Weston's open pleasure, which is then contrasted with Emma's: 'but Emma could not speak so fluently'.",
            {"B": ("unsup", "No reason for Emma's agitation is given in this sentence."),
             "C": ("opp", "'Nothing to restrain them' shows her pleasure is genuine."),
             "D": ("irr", "The news itself is never stated.")}, 2),
        f("elton", "This was Mr. Elton! the amiable, obliging, gentle Mr. Elton.--", [
            "It expresses Emma's admiration for Mr. Elton's kindness.",
            "It reports what Mrs. Weston says to Emma.",
            "It ironically sets Mr. Elton's reputation against the unkind behaviour Emma has just seen.",
            "It explains why Mr. Elton has joined Mr. Knightley.",
        ], "C", "Emma has just imagined Mrs. Weston's 'mortification'; calling Elton 'amiable, obliging, gentle' is bitter irony, confirmed by the 'smiles of high glee' with his wife.",
            {"A": ("fig", "Takes the ironic praise literally."),
             "B": ("misread", "Mrs. Weston 'said no more'; this is Emma's thought."),
             "D": ("irr", "It gives no reason for where he sits.")}, 4),
        f("morning", "He carried one of the swords.", [
            "It shows that MacIan is too tired to notice what he is carrying.",
            "It contrasts MacIan's serious purpose with Turnbull's careless way of holding his own sword.",
            "It explains why Turnbull is humming.",
            "It reveals that MacIan has taken Turnbull's sword.",
        ], "B", "MacIan simply 'carried' a sword, matching his austere face; Turnbull later has his sword 'stuck under his arm like a walking-stick'. The sentence sets up that contrast.",
            {"A": ("unsup", "His heavy eyelids suggest tiredness, but nothing says he is unaware of the sword."),
             "C": ("irr", "The sword has nothing to do with the humming."),
             "D": ("unsup", "Turnbull has 'his own sword'.")}, 4),
        f("ridge", "Then five minutes passed, and then seven minutes; and MacIan bit his lip and swung his sword, and the other did not reappear.", [
            "It builds suspense by showing time passing and MacIan's growing impatience.",
            "It explains how Turnbull escaped from MacIan.",
            "It shows that MacIan had given up waiting.",
            "It describes the landscape around the sand-hill.",
        ], "A", "The counted minutes and MacIan's restless actions build tension before he sets off and Turnbull reappears.",
            {"B": ("unsup", "Turnbull returns; he does not escape."),
             "C": ("opp", "He keeps waiting, then goes to the rescue."),
             "D": ("irr", "There is no description of the landscape in this sentence.")}, 2),
        f("mary_fair", "It was in vain that Mary related the fact.", [
            "It suggests that Mary is not telling the truth.",
            "It shows that Mary has convinced the people at the fair.",
            "It establishes Mary's failure to be believed, which explains her sadness in the rest of the text.",
            "It introduces the two friends who protect Mary.",
        ], "C", "Her account is 'in vain': she 'gained no belief', which leads to her feeling 'very melancholy'.",
            {"A": ("unsup", "The text says her character was unknown, not that she lied."),
             "B": ("opp", "'In vain' means she failed to convince them."),
             "D": ("misread", "The friends appear at the end of the text.")}, 2),
        f("anne_years", "What might not eight years do?", [
            "It asks a question that Anne answers in the next sentence by listing the changes time can bring.",
            "It shows that Anne is unsure how long it has been since the events she remembers.",
            "It suggests that Anne believes nothing has changed in eight years.",
            "It introduces a new character into the scene.",
        ], "A", "The question is followed by 'Events of every description, changes, alienations, removals': Anne answers it herself.",
            {"B": ("misread", "She knows exactly: 'almost eight years'."),
             "C": ("opp", "She is arguing that a great deal must have changed."),
             "D": ("irr", "No new character appears.")}, 3),
        f("partners", "Oakly laughed at his own folly, in having been persuaded to go to law about the plum-tree;", [
            "It shows that Oakly is still angry about the plum-tree.",
            "It shows Oakly looking back on an old quarrel as foolish, which prepares for the partnership described next.",
            "It explains Grant's knowledge of arithmetic.",
            "It suggests that Oakly won the case about the plum-tree.",
        ], "B", "Laughing at 'his own folly' shows the quarrel is behind him, leading to his conquering his prejudice and partnering with Grant.",
            {"A": ("opp", "He laughs at the quarrel; he is not angry."),
             "C": ("irr", "Grant's arithmetic is mentioned later and is unrelated to this sentence."),
             "D": ("unsup", "The outcome of the case is not given.")}, 2),
    ]


def build() -> list[dict]:
    COUNT.clear()
    return iai1() + iai2() + cas1() + cas2()


def build_final() -> list[dict]:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import rw_errata  # noqa: E402
    import rw_errata_s6  # noqa: E402
    import s6_text  # noqa: E402
    from common import apply_approvals, apply_versions  # noqa: E402

    items = [s6_text.apply(rw_errata.apply(it, rw_errata_s6.TABLE)) for it in build()]
    apply_versions(items)  # an edited item moves to a new version (bump_versions.py)
    return apply_approvals(items)  # approved only through content/sat/review/approvals*.json


if __name__ == "__main__":
    items = build_final()
    OUT.write_text(json.dumps({
        "batch": "rw-open-public-domain",
        "note": ("Reading and Writing questions on public-domain literary excerpts. Drafts: keys are "
                 "author-checked only and need an independent blind solve and human review."),
        "items": items,
    }, indent=2, ensure_ascii=False) + "\n")
    print(f"wrote {len(items)} items to {OUT.relative_to(ROOT)}")  # noqa: T201
