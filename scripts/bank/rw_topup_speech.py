"""Coverage top-up batch 7 (2026-11-03): Reading and Writing items on public-domain US presidential addresses.

The real test includes historical texts about government and civic life. These items quote short passages, word for
word, from inaugural addresses given in 1925 or earlier (US government works, so public domain; source id
`public-domain-us-addresses` in content/sat/blueprint/source_register.json). Passages were chosen for civic themes and
avoid partisan or sensitive topics. Claims, stems, options and explanations are original Examutor writing.
"""
from __future__ import annotations

from rw_build import Entries
from rw_pd import WORKS, mark_public_domain

MAIN = "Which choice best states the main idea of the text?"
PURPOSE = "Which choice best states the main purpose of the text?"
STRUCTURE = "Which choice best describes the overall structure of the text?"


def wic(word: str) -> str:
    return f'As used in the text, what does the word "{word}" most nearly mean?'


def func(which: str) -> str:
    return f"Which choice best describes the function of the {which} sentence in the text as a whole?"


PASSAGES = {
    "garfield_height": ("garfield", "We stand to-day upon an eminence which overlooks a hundred years of national life -- a century crowded with perils, but crowned with the triumphs of liberty and law. Before continuing the onward march let us pause on this height for a moment to strengthen our faith and renew our hope by a glance at the pathway along which our people have traveled."),
    "garfield_union": ("garfield", "We can not overestimate the fervent love of liberty, the intelligent courage, and the sum of common sense with which our fathers made the great experiment of self-government. When they found, after a short trial, that the confederacy of States, was too weak to meet the necessities of a vigorous and expanding republic, they boldly set it aside, and in its stead established a National Union, founded directly upon the will of the people, endowed with full power of self-preservation and ample authority for the accomplishment of its great object."),
    "garfield_constitution": ("garfield", "Under this Constitution the boundaries of freedom have been enlarged, the foundations of order and peace have been strengthened, and the growth of our people in all the better elements of national life has indicated the wisdom of the founders and given new hope to their descendants. Under this Constitution our people long ago made themselves safe against danger from without and secured for their mariners and flag equality of rights on all the seas. Under this Constitution twenty-five States have been added to the Union, with constitutions and laws, framed and enforced by their own citizens, to secure the manifold blessings of local self-government."),
    "garfield_voters": ("garfield", "The voters of the Union, who make and unmake constitutions, and upon whose will hang the destinies of our governments, can transmit their supreme authority to no successors save the coming generation of voters, who are the sole heirs of sovereign power. If that generation comes to its inheritance blinded by ignorance and corrupted by vice, the fall of the Republic will be certain and remediless."),
    "garfield_farms": ("garfield", "The interests of agriculture deserve more attention from the Government than they have yet received. The farms of the United States afford homes and employment for more than one-half our people, and furnish much the largest part of all our exports. As the Government lights our coasts for the protection of mariners and the benefit of commerce, so it should give to the tillers of the soil the best lights of practical science and experience."),
    "garfield_industry": ("garfield", "Our manufacturers are rapidly making us industrially independent, and are opening to capital and labor new and profitable fields of employment. Their steady and healthy growth should still be matured. Our facilities for transportation should be promoted by the continued improvement of our harbors and great interior waterways and by the increase of our tonnage on the ocean."),
    "cleveland_duty": ("cleveland", "This impressive ceremony adds little to the solemn sense of responsibility with which I contemplate the duty I owe to all the people of the land. Nothing can relieve me from anxiety lest by any act of mine their interests may suffer, and nothing is needed to strengthen my resolution to engage every faculty and effort in the promotion of their welfare."),
    "cleveland_choice": ("cleveland", "Amid the din of party strife the people's choice was made, but its attendant circumstances have demonstrated anew the strength and safety of a government by the people. In each succeeding year it more clearly appears that our democratic principle needs no apology, and that in its fearless and faithful application is to be found the surest guaranty of good government."),
    "cleveland_zeal": ("cleveland", "But the best results in the operation of a government wherein every citizen has a share largely depend upon a proper limitation of purely partisan zeal and effort and a correct appreciation of the time when the heat of the partisan should be merged in the patriotism of the citizen."),
    "cleveland_constitution": ("cleveland", "On this auspicious occasion we may well renew the pledge of our devotion to the Constitution, which, launched by the founders of the Republic and consecrated by their prayers and patriotic devotion, has for almost a century borne the hopes and the aspirations of a great people through prosperity and peace and through the shock of foreign conflicts and the perils of domestic strife and vicissitudes."),
    "taft_oath": ("taft", "My fellow citizens: Anyone who has taken the oath I have just taken must feel a heavy weight of responsibility. If not, he has no conception of the powers and duties of the office upon which he is about to enter, or he is lacking in a proper sense of the obligation which the oath imposes."),
    "wilson_restore": ("wilson", "We have come now to the sober second thought. The scales of heedlessness have fallen from our eyes. We have made up our minds to square every process of our national life again with the standards we so proudly set up at the beginning and have always carried at our hearts. Our work is a work of restoration."),
    "wilson_dedication": ("wilson", "This is not a day of triumph; it is a day of dedication. Here muster, not the forces of party, but the forces of humanity. Men's hearts wait upon us; men's lives hang in the balance; men's hopes call upon us to say what we will do. Who shall live up to the great trust? Who dares fail to try? I summon all honest men, all patriotic, all forward-looking men, to my side. God helping me, I will not fail them, if they will but counsel and sustain me!"),
    "coolidge_conferences": ("coolidge", "If we are to judge by past experience, there is much to be hoped for in international relations from frequent conferences and consultations. We have before us the beneficial results of the Washington conference and the various consultations recently held upon European affairs, some of which were in response to our suggestions and in some of which we were active participants. Even the failures can not but be accounted useful and an immeasurable advance over threatened or actual warfare. I am strongly in favor of continuation of this policy, whenever conditions are such that there is even a promise that practical and favorable results might be secured."),
    "coolidge_maintain": ("coolidge", "We are not without our problems, but our most important problem is not to secure new advantages but to maintain those which we already possess. Our system of government made up of three separate and independent departments, our divided sovereignty composed of Nation and State, the matchless wisdom that is enshrined in our Constitution, all these need constant effort and tireless vigilance for their protection and support."),
    "coolidge_congress": ("coolidge", "The essence of a republic is representative government. Our Congress represents the people and the States. In all legislative affairs it is the natural collaborator with the President. In spite of all the criticism which often falls to its lot, I do not hesitate to say that there is no more independent and effective legislative body in the world. It is, and should be, jealous of its prerogative. I welcome its cooperation, and expect to share with it not only the responsibility, but the credit, for our common effort to secure beneficial legislation."),
}


def stim(key: str) -> str:
    work, text = PASSAGES[key]
    author, title, year, _ = WORKS[work]
    return f"The following text is from {author}'s {title.lower()} as president of the United States, given in {year}.\n\n{text}"


def build_cas1() -> list[dict]:
    e = Entries("RW-CAS-01", "RW-CAS1", 6101, start=300)

    def add(d: int, key: str, word: str, ok: str, wrongs: list[tuple[str, str]], expl: str) -> None:
        e.add(d, wic(word), ok, wrongs, expl, stimulus=stim(key))
        mark_public_domain(e.items[-1], PASSAGES[key][0])

    add(5, "cleveland_zeal", "zeal", "eagerness", [("wisdom", "word"), ("courtesy", "word"), ("suspicion", "opp")],
        "The text pairs 'zeal' with 'effort' and with 'the heat of the partisan', so it means strong eagerness for one's party.")
    add(6, "coolidge_congress", "jealous", "protective", [("envious", "word"), ("bitter", "word"), ("unaware", "opp")],
        "Congress should guard its own rights and powers ('its prerogative'), so 'jealous' means protective, not envious of others.")
    add(6, "garfield_voters", "remediless", "beyond repair", [("unexpected", "irr"), ("gradual", "irr"), ("undeserved", "irr")],
        "The fall is 'certain' and cannot be remedied: it would be beyond repair.")
    add(5, "garfield_height", "eminence", "high place", [("famous person", "word"), ("great honor", "word"), ("long delay", "irr")],
        "The speaker invites listeners to 'pause on this height', so the eminence is a high place that 'overlooks' the past.")
    add(6, "garfield_industry", "matured", "developed", [("aged", "word"), ("ended", "opp"), ("measured", "irr")],
        "The growth of manufacturing should continue to be brought to full development, so 'matured' means developed.")
    add(6, "taft_oath", "conception", "understanding", [("beginning", "word"), ("design", "word"), ("approval", "irr")],
        "Someone who feels no responsibility has no understanding of the office's powers and duties.")
    return e.items


def build_cas2() -> list[dict]:
    e = Entries("RW-CAS-02", "RW-CAS2", 6103, start=300)

    def add(d: int, key: str, stem: str, ok: str, wrongs: list[tuple[str, str]], expl: str) -> None:
        e.add(d, stem, ok, wrongs, expl, stimulus=stim(key))
        mark_public_domain(e.items[-1], PASSAGES[key][0])

    add(5, "garfield_height", PURPOSE, "To invite listeners to look back on the nation's history before looking ahead",
        [("To argue that the century's dangers outweighed its successes", "rev"),
         ("To describe the route of a march that the speaker plans to lead", "fig"),
         ("To announce the policies the new government will follow", "unsup")],
        "The speaker uses the image of a height to ask listeners to 'pause' and glance at 'the pathway' already traveled before 'continuing the onward march'.")
    add(6, "garfield_constitution", STRUCTURE, "It lists achievements of the nation and credits each one to the Constitution",
        [("It describes a problem with the Constitution and then proposes a remedy", "unsup"),
         ("It compares the Constitution with an earlier plan and finds the earlier plan better", "rev"),
         ("It admits that the founders made mistakes and then defends their reputation", "unsup")],
        "Each sentence begins 'Under this Constitution' and names a gain: enlarged freedom, safety at sea, twenty-five new states.")
    add(6, "garfield_farms", func("last"), "It compares the help given to shipping with the help farmers should get",
        [("It gives evidence that farms supply the largest part of the nation's exports", "det"),
         ("It criticizes the government for spending too much money on lighthouses", "unsup"),
         ("It describes a program for farmers that the government has already begun", "unsup")],
        "'As the Government lights our coasts... so it should give to the tillers of the soil the best lights' compares help for shipping with the help farmers deserve.")
    add(5, "wilson_dedication", PURPOSE, "To call on citizens to join and support the speaker in the work ahead",
        [("To celebrate the speaker's party for winning a hard-fought election", "opp"),
         ("To warn listeners that the speaker expects to fail in his new office", "rev"),
         ("To explain in detail how the new government will spend its funds", "unsup")],
        "The speaker says the day is one of 'dedication', not 'triumph', and ends by summoning 'all honest men... to my side' to 'counsel and sustain me'.")
    add(6, "coolidge_congress", func("fourth"), "It admits that Congress is often criticized before the speaker praises it",
        [("It argues that criticism has made Congress less effective than before", "rev"),
         ("It explains why Congress and the President share the same duties", "det"),
         ("It suggests that the speaker agrees with most critics of Congress", "opp")],
        "'In spite of all the criticism' acknowledges the criticism, and the same sentence then calls Congress the most 'independent and effective' legislative body in the world.")
    add(6, "taft_oath", func("second"), "It says what a lack of that feeling would reveal about a person",
        [("It describes the specific powers and duties of the president", "det"),
         ("It suggests that the speaker himself is unsure of his new duties", "unsup"),
         ("It argues that the oath of office should be changed or replaced", "unsup")],
        "'If not' refers to anyone who does not feel the weight; such a person either misunderstands the office or lacks a sense of the oath's obligation.")
    add(5, "coolidge_conferences", PURPOSE, "To express support for continuing to settle world affairs through conferences",
        [("To argue that international conferences have mostly ended in failure", "rev"),
         ("To describe one conference in detail and the agreement it produced", "scope"),
         ("To warn that the nation should avoid all contact with other nations", "opp")],
        "The speaker cites the 'beneficial results' of recent conferences, counts even failures as an advance over war, and says 'I am strongly in favor of continuation of this policy.'")
    return e.items


def build_iai1() -> list[dict]:
    e = Entries("RW-IAI-01", "RW-IAI1", 6105, start=300)

    def add(d: int, key: str, ok: str, wrongs: list[tuple[str, str]], expl: str) -> None:
        e.add(d, MAIN, ok, wrongs, expl, stimulus=stim(key))
        mark_public_domain(e.items[-1], PASSAGES[key][0])

    add(5, "garfield_union", "The founders replaced a weak union of states with a stronger one based on the will of the people.",
        [("The founders kept the original union of states because it served the republic well.", "rev"),
         ("The founders tried self-government briefly before choosing a different system.", "ovr"),
         ("The love of liberty mattered more to the founders than common sense did.", "unsup")],
        "The text praises the founders for setting aside a confederacy 'too weak' for the republic and creating a Union 'founded directly upon the will of the people'.")
    add(6, "garfield_voters", "The republic's survival depends on whether the next generation of voters is wise and honest.",
        [("Voters have less power than the constitutions they create and change.", "rev"),
         ("The current generation of voters has been corrupted by vice and ignorance.", "unsup"),
         ("Constitutions should be changed only by the next generation of voters.", "unsup")],
        "Supreme authority passes only to 'the coming generation of voters'; if they are ignorant or corrupt, 'the fall of the Republic will be certain'.")
    add(5, "coolidge_maintain", "The nation's chief task is to protect the system of government it already has.",
        [("The nation's chief task is to gain advantages it does not yet have.", "rev"),
         ("The nation's system of government no longer needs much protection.", "opp"),
         ("The nation should give its states more power than the national government.", "unsup")],
        "The 'most important problem' is 'not to secure new advantages but to maintain those which we already possess', and the system 'need[s] constant effort'.")
    add(6, "wilson_restore", "The nation has decided to bring its life back in line with its founding ideals.",
        [("The nation should set new standards to replace those of its founders.", "rev"),
         ("The nation has never lived up to any of its original standards.", "ovr"),
         ("The nation must act quickly before it has time for second thoughts.", "opp")],
        "The speaker says the nation will 'square every process of our national life again with the standards' set 'at the beginning': 'a work of restoration'.")
    add(5, "cleveland_duty", "The speaker feels a deep duty to the people and is resolved to work for their good.",
        [("The speaker thinks the ceremony matters more than the duties that follow it.", "rev"),
         ("The speaker doubts that he has the ability to serve the people well.", "ovr"),
         ("The speaker expects that some groups of people will be harmed by his acts.", "unsup")],
        "The ceremony 'adds little' to his 'solemn sense of responsibility', and nothing is needed to strengthen his 'resolution' to promote the people's 'welfare'.")
    add(6, "cleveland_choice", "A bitter election still proved that government by the people works.",
        [("The election was decided quietly, without much conflict between parties.", "opp"),
         ("The democratic principle has needed more defense each year than before.", "rev"),
         ("Party strife has weakened the people's trust in government by the people.", "rev")],
        "The choice was made 'amid the din of party strife', yet it 'demonstrated anew the strength and safety of a government by the people'.")
    add(6, "cleveland_constitution", "The Constitution has guided the people through good and bad times alike.",
        [("The Constitution was written to guide the nation only through times of peace.", "scope"),
         ("The founders' prayers matter more than the Constitution they wrote.", "unsup"),
         ("The Constitution has not yet been tested by foreign or domestic conflict.", "opp")],
        "The speaker asks listeners to 'renew the pledge of our devotion to the Constitution', which has 'borne the hopes' of the people through prosperity, peace, foreign conflict and domestic strife.")
    return e.items
