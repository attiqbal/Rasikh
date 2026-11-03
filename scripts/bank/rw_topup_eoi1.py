"""Coverage top-up batch 5: harder Transitions (RW-EOI-01).

The older sets lean on the common words (However, For example, As a result) in two-sentence texts. These use longer
texts, where the relationship has to be read across two or three sentences, and the less common transitions the real
test uses in its harder module: Admittedly, To that end, Hence, Conversely, In turn, Previously, Ultimately, Rather,
That said and others. Each wrong option signals a different relationship, never a synonym of the key.
"""
from __future__ import annotations

from rw_build import TRN, Entries


def build() -> list[dict]:
    e = Entries("RW-EOI-01", "RW-EOI1", 5933, start=200)

    def T(d: int, text: str, ok: str, w1: str, w2: str, w3: str, expl: str) -> None:
        e.add(d, TRN, ok, [(w1, "rel"), (w2, "rel"), (w3, "rel")], expl, stimulus=text)

    # ---- result
    T(5, "For decades, astronomers assumed that Saturn's rings were as old as the planet itself. Data from a recent probe, "
         "however, showed the ring particles to be surprisingly free of dust, which builds up over time. _______ many researchers "
         "now think the rings formed within the last few hundred million years.",
      "Hence,", "Similarly,", "For instance,", "Previously,",
      "The young age of the rings is a conclusion drawn from the clean particles.")
    T(6, "Lowering the speed limit on Harmon Avenue reduced crashes there by a third in the first year. _______ the city plans to "
         "lower the limits on four other busy streets next spring.",
      "Accordingly,", "Conversely,", "For example,", "Admittedly,",
      "The new plan follows from the success on Harmon Avenue.")
    T(6, "When wolves returned to the valley, elk began avoiding the open riverbanks where they were easy to see. Willow and aspen, "
         "no longer eaten down to stumps, grew back along the banks. _______ the new trees gave beavers the wood they needed to "
         "build dams again.",
      "In turn,", "Conversely,", "Specifically,", "Admittedly,",
      "Each change caused the next: the returning trees in turn supported the beavers.")
    T(7, "The early printing press made books cheaper to produce than hand-copied manuscripts. Cheaper books reached far more "
         "readers, and more readers created a demand for books in everyday languages rather than Latin. _______ printers "
         "increasingly published in the languages people actually spoke.",
      "Thus,", "Even so,", "In other words,", "Meanwhile,",
      "Printing in everyday languages is the outcome of the chain of causes described.")
    T(5, "The glacier has lost nearly half its ice since 1950, and its meltwater feeds the river that supplies three towns. "
         "_______ planners in those towns have begun building reservoirs to store water for dry summers.",
      "Consequently,", "Conversely,", "In fact,", "Similarly,",
      "Building reservoirs is a response caused by the shrinking glacier.")

    # ---- purpose
    T(6, "The engineers wanted the new bridge to survive a once-in-a-century flood. _______ they raised its deck two meters above "
         "the highest water level ever recorded on the river.",
      "To that end,", "Even so,", "In contrast,", "Similarly,",
      "Raising the deck is the step taken to reach the stated goal.")
    T(7, "The museum's director hoped to bring in visitors who had never set foot in an art gallery. _______ she opened the "
         "building free of charge on Friday evenings and invited local bands to play in the main hall.",
      "To that end,", "Nonetheless,", "Conversely,", "In other words,",
      "The free evenings and concerts were the means chosen to reach new visitors.")

    # ---- concession before a counterpoint
    T(6, "Critics argue that the proposed subway line is too expensive. _______ the price is steep: about $4 billion, more than "
         "twice the city's yearly transit budget. But the cost would be spread over thirty years, and the line would carry an "
         "estimated 200,000 riders a day.",
      "Admittedly,", "Conversely,", "As a result,", "Previously,",
      "The writer concedes the critics' point about cost before answering it with 'But'.")
    T(7, "Some readers find the novel's opening chapters slow. _______ the author spends nearly eighty pages describing a single "
         "village before anything happens. Yet those pages are what make the village's destruction, later in the book, so hard to bear.",
      "Granted,", "Hence,", "Instead,", "Meanwhile,",
      "'Granted' concedes the readers' complaint before the writer defends the slow chapters with 'Yet'.")
    T(6, "Opponents of the four-day school week say it leaves younger children without care on Fridays. _______ some families "
         "have had to pay for extra childcare. Still, districts that adopted the schedule report better teacher retention and "
         "no drop in test scores.",
      "To be sure,", "Similarly,", "By contrast,", "Previously,",
      "The writer accepts that the opponents have a point before giving the other side.")

    # ---- contrast and reversal
    T(5, "In most bird species, males compete for mates and females raise the young. _______ in the red phalarope, females "
         "compete for males, and the males sit on the eggs and care for the chicks alone.",
      "By contrast,", "Hence,", "Likewise,", "To that end,",
      "The phalarope reverses the usual pattern just described.")
    T(6, "Warm air can hold more water vapor than cold air does, so a warm room often feels humid. _______ cold winter air holds "
         "so little moisture that heated indoor air can become uncomfortably dry.",
      "Conversely,", "In turn,", "For instance,", "Ultimately,",
      "The second sentence describes the reverse case of the first.")
    T(6, "Most sharks must keep swimming to push water over their gills. _______ some species, such as the nurse shark, can rest "
         "on the seafloor and pump water over their gills by moving the muscles of their mouths.",
      "However,", "Thus,", "Similarly,", "Specifically,",
      "Resting sharks are an exception that contrasts with most sharks.")
    T(7, "The study's authors did not conclude that screen time harms sleep in every teenager. _______ they found that it "
         "mattered mostly in the hour before bed, and mainly for students who already slept fewer than seven hours.",
      "Rather,", "Similarly,", "As a result,", "Admittedly,",
      "'Rather' replaces the broad claim the authors did not make with the narrower one they did.")
    T(6, "The city did not tear down the old rail yard, as many residents had expected. _______ it turned the tracks into a "
         "raised walking path lined with native grasses.",
      "Instead,", "Similarly,", "For example,", "Hence,",
      "The walking path took the place of the expected demolition.")
    T(7, "Moving the factory overseas was supposed to save the company money. _______ shipping delays and quality problems "
         "made the move so costly that within five years the company brought production back home.",
      "In reality,", "Likewise,", "Hence,", "To that end,",
      "What actually happened contradicted what the move was supposed to achieve.")

    # ---- concession after the fact (despite)
    T(6, "The novelist always insisted that her books were not about her own life. _______ the town in her first novel shares its "
         "layout, its shops and even several street names with the town where she grew up.",
      "Still,", "Accordingly,", "Specifically,", "Likewise,",
      "The similarities stand in tension with her insistence; 'Still' marks the surprising fact.")
    T(7, "The treaty was never formally repealed, and it remains on the books in all five countries that signed it. _______ "
         "within a decade every one of those countries had stopped following it.",
      "Nevertheless,", "Accordingly,", "For instance,", "Similarly,",
      "The treaty was ignored despite remaining officially in force.")
    T(6, "Researchers warned that the new vaccine would be hard to store, since it must be kept at very low temperatures. "
         "_______ health workers delivered it to remote villages using solar-powered freezers.",
      "Even so,", "Thus,", "In other words,", "Previously,",
      "The workers succeeded despite the storage problem.")
    T(7, "The theater's last three plays sold out every night. _______ the board voted to close it, citing a roof that would "
         "cost more to repair than the building was worth.",
      "Regardless,", "Hence,", "Likewise,", "In particular,",
      "The board's decision went ahead despite the full houses.")
    T(6, "The proposal has strong support among the town's farmers, who would gain new irrigation channels. _______ it faces "
         "opposition from residents downstream, who fear the channels would lower the river.",
      "That said,", "Thus,", "Similarly,", "Specifically,",
      "'That said' qualifies the support with the opposition that remains.")
    T(5, "The museum's collection is small, with fewer than two hundred objects. _______ nearly every piece was chosen to tell "
         "part of the region's story, and visitors often stay for hours.",
      "Even so,", "Hence,", "For instance,", "Similarly,",
      "The careful choice of pieces works against what the small size would suggest.")

    # ---- time
    T(6, "Today, a weather forecast for the next five days is about as accurate as a one-day forecast was in 1980. _______ "
         "forecasters had only a few hundred ground stations and no satellite data to work from.",
      "Back then,", "Hence,", "Likewise,", "Specifically,",
      "The sentence describes the earlier period mentioned in the first sentence.")
    T(7, "The museum now keeps its oldest maps in a dark, climate-controlled vault. _______ the maps hung in the main hall for "
         "decades, where sunlight slowly faded their inks.",
      "Previously,", "Hence,", "Likewise,", "In particular,",
      "The second sentence describes what was done before the vault.")
    T(6, "The team spent three years testing materials for the telescope's mirror. They tried glass, metal and several ceramics "
         "before settling on a lightweight silicon carbide. _______ the mirror was launched aboard a satellite in 2021.",
      "Ultimately,", "Conversely,", "For instance,", "Admittedly,",
      "The launch is the final outcome of the long testing process.")
    T(5, "The two scientists first met as graduate students in 1998, when they shared a lab bench. _______ they published more "
         "than forty papers together.",
      "Over the next twenty years,", "Conversely,", "For example,", "Admittedly,",
      "The papers came later, over the years that followed the meeting.")
    T(6, "The volcano erupted for eleven days, burying three farms under ash. _______ scientists flew drones over the crater to "
         "measure the gases still escaping from it.",
      "Meanwhile,", "Conversely,", "For example,", "Hence,",
      "The drone flights happened during the same period as the eruption.")
    T(5, "The architect drew the first sketches for the library in 1962. _______ construction did not begin until 1971, after "
         "years of disputes over funding.",
      "However,", "Similarly,", "In particular,", "Hence,",
      "The long delay contrasts with the early sketches.")

    # ---- specification and emphasis
    T(6, "Honeybees tell one another where to find food by performing a 'waggle dance.' _______ the angle of the dance, measured "
         "from straight up, shows the direction of the food relative to the sun.",
      "Specifically,", "Nonetheless,", "Alternatively,", "Similarly,",
      "The second sentence gives a precise detail about how the dance works.")
    T(7, "The council's report says the new bus lanes are 'performing within expectations.' _______ buses on the avenue are no "
         "faster than before, but no slower either.",
      "In other words,", "Nonetheless,", "For instance,", "Similarly,",
      "The second sentence restates the report's vague phrase in plain terms.")
    T(6, "Octopuses are skilled problem solvers. _______ in laboratory tests, some have learned to unscrew the lids of jars to "
         "reach food inside, and a few have escaped their tanks at night.",
      "Indeed,", "Even so,", "Conversely,", "Previously,",
      "The examples confirm and strengthen the claim about problem solving.")
    T(7, "Many people assume that deserts are empty of life. _______ the Sonoran Desert is home to more than two thousand plant "
         "species and hundreds of kinds of birds, reptiles and mammals.",
      "In fact,", "Hence,", "Similarly,", "Previously,",
      "'In fact' introduces evidence that corrects the common assumption.")
    T(6, "The festival draws visitors from all over the region. _______ hotels in the town are fully booked for the week, and "
         "some residents rent out spare rooms.",
      "As a result,", "Conversely,", "Instead,", "Previously,",
      "Full hotels are an effect of the crowds of visitors.")

    T(5, "The new trail system has been popular with visitors of every kind. _______ families with young children have praised "
         "its flat, paved loops and its many benches.",
      "In particular,", "Conversely,", "Hence,", "Previously,",
      "Families with young children are one group singled out from the visitors in general.")

    # ---- addition and similarity
    T(6, "The new wind farm will supply power to about 40,000 homes. _______ its builders have agreed to fund a training "
         "program for local workers who want jobs maintaining the turbines.",
      "Moreover,", "Conversely,", "Hence,", "In other words,",
      "The training program is a further benefit added to the first.")
    T(7, "A city that builds more roads to cure traffic jams often finds that the new roads fill up with new drivers. _______ "
         "a city that adds bus routes may find that riders appear who would never have taken the bus before.",
      "By the same token,", "Instead,", "Hence,", "Previously,",
      "The second case follows the same logic as the first: new capacity creates new users.")
    T(6, "Wolves rely on cooperation to hunt prey much larger than any single wolf. _______ lions often surround a buffalo from "
         "several sides before a member of the pride moves in to attack.",
      "Similarly,", "Conversely,", "Hence,", "Previously,",
      "Lions are a parallel case of cooperative hunting.")

    # ---- alternative and condition
    T(6, "Travelers must confirm their reservations at least two days before the flight. _______ the airline may give their "
         "seats to passengers on the waiting list.",
      "Otherwise,", "Moreover,", "For example,", "Similarly,",
      "The sentence states what happens if the condition is not met.")
    T(5, "The committee could ask the author to cut the manuscript by a hundred pages. _______ it could publish the book in "
         "two volumes and keep every chapter.",
      "Alternatively,", "Consequently,", "For example,", "Similarly,",
      "The sentence offers a second option.")

    # ---- example
    T(5, "Some everyday inventions began as accidents. _______ the first artificial sweetener was discovered when a chemist "
         "forgot to wash his hands and noticed that his bread tasted sweet.",
      "For instance,", "Conversely,", "Hence,", "Even so,",
      "The sweetener is a case of an accidental invention.")
    return e.items
