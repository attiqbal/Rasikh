"""Option sets for paired-text (CAS-03) and central-idea/structure (CAS-02) items, rewritten so the correct choice
is not the longest or most specific and each distractor is a plausible but unsupported reading of the texts.

Format matches rw_errata.ERRATA (`opts`, `key`).
"""
from __future__ import annotations

BALANCE: dict[str, dict] = {
    "EX-RW-CAS3-0001": dict(
        opts=["By agreeing that rooftop hives are a benefit that requires very little care|rev",
              "By arguing that city gardens already have more than enough pollinators|unsup",
              "By noting that rooftop hives can harm native bees, so they are not simply beneficial",
              "By proposing that cities limit the number of rooftop hives allowed in a district|unsup"],
        key="By noting that rooftop hives can harm native bees, so they are not simply beneficial"),
    "EX-RW-CAS3-0002": dict(
        opts=["The author would agree that e-books are more convenient and are likely to replace print|rev",
              "The author would argue that e-book sales have begun to decline in recent years|unsup",
              "The author would claim that most readers find reading devices inconvenient to carry|unsup",
              "The author would cite sales data and reader preferences to doubt that print will disappear"],
        key="The author would cite sales data and reader preferences to doubt that print will disappear"),
    "EX-RW-CAS3-0003": dict(
        opts=["The author would deny that the inventor relied on any earlier research at all|rev",
              "The author would argue that the inventor deserves no credit for the telegraph|ovr",
              "The author would grant the point about earlier work but call the contribution significant",
              "The author would argue that the earlier researchers deserve the credit for it|ovr"],
        key="The author would grant the point about earlier work but call the contribution significant"),
    "EX-RW-CAS3-0004": dict(
        opts=["It would argue that wolves had little effect on the number of elk in the park|ovr",
              "It would suggest that factors other than wolves may explain part of the recovery",
              "It would agree that wolves alone were responsible for the willows' recovery|rev",
              "It would claim that rainfall rather than elk numbers controls willow growth|unsup"],
        key="It would suggest that factors other than wolves may explain part of the recovery"),
    "EX-RW-CAS3-0005": dict(
        opts=["The letters confirm that the painter's eyesight was failing when she was in her seventies|rev",
              "The letters prove that the biography misdates the painter's late work by many years|unsup",
              "The letters show that the painter imitated younger artists against her own wishes|rev",
              "The letters suggest that the painter's style was a choice rather than a result of poor vision"],
        key="The letters suggest that the painter's style was a choice rather than a result of poor vision"),
    "EX-RW-CAS3-0006": dict(
        opts=["Text 2 disputes the amount of time that Text 1 says commuters save each week|rev",
              "Text 2 accepts the time savings Text 1 describes but adds a drawback to them",
              "Text 2 explains why some employees prefer to commute to an office each day|unsup",
              "Text 2 reports the same benefits as Text 1 and offers nothing beyond them|part"],
        key="Text 2 accepts the time savings Text 1 describes but adds a drawback to them"),
    "EX-RW-CAS3-0007": dict(
        opts=["Physical cues are a minor factor in memory for most readers, whatever the medium|ovr",
              "Students who read digitally retain more than students who read on paper|ovr",
              "Familiarity with screens may explain much of the paper advantage Text 1 cites",
              "Screens can offer cues as useful to memory as a page's position in a book|unsup"],
        key="Familiarity with screens may explain much of the paper advantage Text 1 cites"),
    "EX-RW-CAS3-0008": dict(
        opts=["It would reject the ban because pollution would simply move to other parts of the city|unsup",
              "It would support the ban only if pedestrian injuries were shown to fall sharply|unsup",
              "It would argue that downtown shops would gain new customers from a ban on cars|rev",
              "It would support the goal of a ban but caution that its costs must be addressed"],
        key="It would support the goal of a ban but caution that its costs must be addressed"),
    "EX-RW-CAS3-0009": dict(
        opts=["By agreeing that time spent on games takes time away from reading books|rev",
              "By conceding that gaming reduces reading time but arguing the loss is small|part",
              "By arguing that game-related reading does not count as real reading|unsup",
              "By citing evidence that gaming and reading are not necessarily in competition"],
        key="By citing evidence that gaming and reading are not necessarily in competition"),
    "EX-RW-CAS3-0010": dict(
        opts=["It would deny that rivalry played any part in the decision to land on the moon|ovr",
              "It would argue that scientists opposed the rivalry and tried to slow the program|unsup",
              "It would grant that rivalry mattered but insist that science was also central",
              "It would claim that rivalry mattered less to the landings than funding did|unsup"],
        key="It would grant that rivalry mattered but insist that science was also central"),
    "EX-RW-CAS3-0011": dict(
        opts=["By agreeing that the ending leaves the protagonist's fate open to interpretation|rev",
              "By arguing that the train ticket and the letter are red herrings in the plot|unsup",
              "By agreeing the clues exist but calling them inconclusive about the escape|rev",
              "By pointing to clues that make the ending less open than Text 1 claims"],
        key="By pointing to clues that make the ending less open than Text 1 claims"),
    "EX-RW-CAS3-0012": dict(
        opts=["It would suggest that income may account for part of the link Text 1 attributes to parks",
              "It would argue that parks raise the incomes of the residents who live beside them|unsup",
              "It would deny that residents near parks reported lower stress than other residents|rev",
              "It would claim that stress is unrelated to contact with nature in any setting|ovr"],
        key="It would suggest that income may account for part of the link Text 1 attributes to parks"),
    "EX-RW-CAS3-0013": dict(
        opts=["Text 2 agrees that the quartets defy expectations but denies that they are difficult|part",
              "Text 2 claims that the quartets are easy to follow on a first hearing|rev",
              "Text 2 argues that the composer meant the quartets to be heard only once|unsup",
              "Text 2 suggests that the difficulty Text 1 describes may ease with familiarity"],
        key="Text 2 suggests that the difficulty Text 1 describes may ease with familiarity"),
    "EX-RW-CAS3-0014": dict(
        opts=["It would argue that handwriting has no benefits for children who are learning to write|ovr",
              "It would agree that handwriting has value but argue that keyboarding deserves equal emphasis",
              "It would claim that students no longer use keyboards once they begin their careers|rev",
              "It would insist that handwriting be removed from schools in favor of keyboarding|ovr"],
        key="It would agree that handwriting has value but argue that keyboarding deserves equal emphasis"),
    "EX-RW-CAS3-0015": dict(
        opts=["It would agree that old buildings should never be altered, whatever the cost to the city|rev",
              "It would argue that adapting old buildings can keep the community connected to its past",
              "It would claim that old buildings have no value to the community that surrounds them|ovr",
              "It would propose demolishing the old warehouses to make room for new housing|unsup"],
        key="It would argue that adapting old buildings can keep the community connected to its past"),
    "EX-RW-CAS3-0016": dict(
        opts=["It would stress that the campaign's success depended on many people, not only its leader",
              "It would deny that the campaign succeeded in reaching the goals its leaders set|ovr",
              "It would agree that one leader deserves nearly all of the credit for the campaign|rev",
              "It would argue that local organizers were opposed to the campaign's best-known leader|unsup"],
        key="It would stress that the campaign's success depended on many people, not only its leader"),
    "EX-RW-CAS3-0017": dict(
        opts=["Text 2 denies that any animals other than humans use tools in the wild|rev",
              "Text 2 accepts the premise of Text 1 but locates the human distinction elsewhere",
              "Text 2 agrees fully with Text 1 that humans are not distinct from other animals|rev",
              "Text 2 claims that humans use no tools but rely on language to solve problems|unsup"],
        key="Text 2 accepts the premise of Text 1 but locates the human distinction elsewhere"),
    "EX-RW-CAS3-0018": dict(
        opts=["It would agree that no new jobs will be created by the spread of automation|rev",
              "It would expect some jobs to be lost while new ones emerge, not a general loss of work",
              "It would argue that automation has never changed the way that office work is done|ovr",
              "It would deny that any workers will be affected by further waves of automation|ovr"],
        key="It would expect some jobs to be lost while new ones emerge, not a general loss of work"),
}
