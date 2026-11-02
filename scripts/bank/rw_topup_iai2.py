"""Top-up batch 1 for Command of evidence: textual (RW-IAI-02), written 2026-11-02 after the bank coverage audit.

Two kinds of item:
- literary quotation items: the claim is ours, the four quotations are word-for-word from public-domain novels
  (source id "public-domain-literature" in content/sat/blueprint/source_register.json);
- finding items: invented researchers and studies, so no fact can be wrong or borrowed. About a third ask which
  finding would weaken the claim, a form the bank did not have before.
All are drafts that need an independent blind solve and human review.
"""
from rw_build import Entries
from rw_pd import mark_public_domain

QUOTE = "Which quotation from {work} most effectively illustrates the claim?"
SUPPORT = "Which finding, if true, would most directly support {who}'s {what}?"
WEAKEN = "Which finding, if true, would most directly weaken {who}'s {what}?"


def _w(s: str) -> tuple[str, str]:
    text, code = s.rsplit("|", 1)
    return text, code


def literary() -> list[dict]:
    e = Entries("RW-IAI-02", "RW-IAI2", 5201, start=200)

    def Q(d, work_key, work, claim, ok, w1, w2, w3, expl):
        e.add(d, QUOTE.format(work=work), ok, [_w(w) for w in (w1, w2, w3)], expl, stimulus=claim)
        mark_public_domain(e.items[-1], work_key)

    Q(5, "persuasion", "the novel",
      "In Jane Austen's 1817 novel Persuasion, Sir Walter Elliot must rent out his family home, Kellynch Hall, to pay his debts. "
      "A student claims that Sir Walter cares more about how the move will look to others than about the move itself.",
      "Sir Walter could not have borne the degradation of being known to design letting his house.",
      "Could not be a better time, Sir Walter, for having a choice of tenants, very responsible tenants.|det",
      "Sir Walter made no objection, and Elizabeth did nothing worse than look cold and unconcerned.|irr",
      "Lady Russell had another excellent one at hand, for being extremely glad that Sir Walter and his family were to remove from the country.|det",
      "Sir Walter's distress is about being known to let the house, which is a concern with appearances. The other quotations are about tenants, consent and Lady Russell.")
    Q(5, "persuasion", "the novel",
      "In Jane Austen's 1817 novel Persuasion, Anne Elliot visits Mrs Smith, an old school friend who is now poor and ill. "
      "A student claims that Mrs Smith keeps a lively spirit even though her circumstances are hard.",
      "Anne found in Mrs Smith the good sense and agreeable manners which she had almost ventured to depend on, and a disposition to converse and be cheerful beyond her expectation.",
      "She could scarcely imagine a more cheerless situation in itself than Mrs Smith's.|part",
      "Miss Hamilton, now Mrs Smith, had shewn her kindness in one of those periods of her life when it had been most valuable.|det",
      "Their mutual friend answered for the satisfaction which a visit from Miss Elliot would give Mrs Smith, and Anne therefore lost no time in going.|irr",
      "The claim has two parts, hard circumstances and a lively spirit. The key shows her cheerful beyond Anne's expectation; the 'cheerless situation' quotation shows only the hardship.")
    Q(4, "emma", "the novel",
      "In Jane Austen's 1815 novel Emma, Mr. Woodhouse is the heroine's elderly father. "
      "A student claims that Mr. Woodhouse's worries about health shape how he responds to social plans.",
      "Emma said it would be awkward; Mrs. Weston was in distress about the supper; and Mr. Woodhouse opposed it earnestly, on the score of health.",
      "Sixteen years had Miss Taylor been in Mr. Woodhouse's family, less as a governess than a friend, very fond of both daughters, but particularly of Emma.|irr",
      "With this treatment, Mr. Woodhouse was soon composed enough for talking as usual.|unsup",
      "While they were thus comfortably occupied, Mr. Woodhouse was enjoying a full flow of happy regrets and fearful affection with his daughter.|det",
      "Only the key shows him opposing a social plan, and it names health as the reason.")
    Q(3, "sense", "the novel",
      "In Jane Austen's 1811 novel Sense and Sensibility, Mrs. Jennings is a sociable older woman. "
      "A student claims that Mrs. Jennings is eager to pass on every piece of news she has.",
      "Mrs. Jennings, in the meantime, talked on as loud as she could ... without ceasing till every thing was told.",
      "Mrs. Jennings was so far from being weary of her guest, that she pressed them very earnestly to return with her again from Cleveland.|det",
      "Mrs. Jennings and Mrs. Palmer joined their entreaties, all seemed equally anxious to avoid a family party; and the young ladies were obliged to yield.|irr",
      "He looked at them slightly, without seeming to know who they were, and merely nodded to Mrs. Jennings from the other side of the room.|irr",
      "Talking 'without ceasing till every thing was told' is exactly an eagerness to share all the news.")
    Q(6, "sense", "the novel",
      "In Jane Austen's 1811 novel Sense and Sensibility, Marianne Dashwood suffers a painful disappointment while staying in Mrs. Jennings's house. "
      "A student claims that Mrs. Jennings feels real sympathy for Marianne, even though Marianne does not believe it.",
      "Mrs. Jennings came immediately to their room on her return, and without waiting to have her request of admittance answered, opened the door and walked in with a look of real concern.",
      "Her heart was hardened against the belief of Mrs. Jennings's entering into her sorrows with any compassion.|part",
      "Mrs. Jennings, in the meantime, talked on as loud as she could, and continued her account of their surprise, the evening before, on seeing their friends, without ceasing till every thing was told.|irr",
      "Mrs. Palmer had her child, and Mrs. Jennings her carpet-work; they talked of the friends they had left behind, arranged Lady Middleton's engagements, and wondered whether Mr. Palmer and Colonel Brandon would get farther than Reading that night.|irr",
      "The claim is about Mrs. Jennings's real sympathy. The key's 'look of real concern' shows it; the 'heart was hardened' quotation shows only Marianne's disbelief.")
    Q(5, "sense", "the novel",
      "In Jane Austen's 1811 novel Sense and Sensibility, Marianne Dashwood is a young woman with strong feelings. "
      "A student claims that Marianne tends to read other people's behavior in whatever way suits her own wishes.",
      "But Marianne, who saw his agitation, and could easily trace it to whatever cause best pleased herself, was perfectly satisfied, and soon talked of something else.",
      "They were no sooner in the passage than Marianne came hastily out of the parlour apparently in violent affliction, with her handkerchief at her eyes; and without noticing them ran up stairs.|det",
      "She soon caught his eye, and he immediately bowed, but without attempting to speak to her, or to approach Marianne, though he could not but see her; and then continued his discourse with the same lady.|irr",
      "Elinor could hardly believe this to be true, as it seemed very unlikely that Willoughby should propose, or Marianne consent, to enter the house while Mrs. Smith was in it, with whom Marianne had not the smallest acquaintance.|irr",
      "Tracing his agitation 'to whatever cause best pleased herself' is reading behavior in the way that suits her wishes.")
    Q(4, "moby", "the novel",
      "In Herman Melville's 1851 novel Moby-Dick, the narrator, Ishmael, meets a harpooner named Queequeg. "
      "A student claims that Ishmael forms a close and lasting attachment to Queequeg.",
      "From that hour I clove to Queequeg like a barnacle; yea, till poor Queequeg took his last long dive.",
      "Queequeg was a native of Rokovoko, an island far away to the West and South.|det",
      "After all, I do not think that my remarks about religion made much impression upon Queequeg.|irr",
      "Queequeg thought he knew what he was about, I suppose; he seemed to be content; and there let him rest.|irr",
      "Clinging 'like a barnacle' from 'that hour' until Queequeg's death shows an attachment that is both close and lasting.")
    Q(6, "moby", "the novel",
      "In Herman Melville's 1851 novel Moby-Dick, Starbuck is the first mate of a whaling ship commanded by Captain Ahab. "
      "A student claims that Starbuck keeps his private doubts to himself and carries out his duties anyway.",
      "Meanwhile, whatever were his own secret thoughts, Starbuck said nothing, but quietly he issued all requisite orders.",
      "In obedience to a sign from Ahab, Starbuck was now pulling obliquely across Stubb's bow.|part",
      "Now these three mates--Starbuck, Stubb, and Flask, were momentous men.|irr",
      "But when he was helped to the deck, all eyes were fastened upon him; as instead of standing by himself he still half-hung upon the shoulder of Starbuck.|irr",
      "Only the key shows both halves of the claim: secret thoughts left unspoken, and orders carried out. The 'obedience' quotation shows duty but no hidden doubt.")
    Q(5, "brown", "the collection",
      "In G. K. Chesterton's 1914 short story collection The Wisdom of Father Brown, the detective is a plain, quiet priest. "
      "A student claims that there is more to Father Brown's inner life than his plain manner suggests.",
      "Despite his prosaic appearance and generally practical walk of life, Father Brown was not without a certain streak of romance in his composition.",
      "He liked Father Brown in a slightly patronizing way; and Father Brown liked him, though he heartily disliked his theories.|irr",
      "No one can calculate the turns of mood in convalescence: but Father Brown's depression must have had a great deal to do with his mere unfamiliarity with the sea.|det",
      "The moment before Greywood Usher had been coming to the conclusion that Father Brown might possibly be mad.|irr",
      "The key sets his 'prosaic appearance' against 'a certain streak of romance', which is the contrast the claim describes.")
    Q(6, "thursday", "the novel",
      "In G. K. Chesterton's 1908 novel The Man Who Was Thursday, Gabriel Syme is a poet. "
      "A student claims that Syme's imagination tends to turn ordinary scenes into something vast and strange.",
      "To Syme's exaggerative mind the bright, bleak houses and terraces by the Thames looked as empty as the mountains of the moon.",
      "As the car sped on it left a floating patch of white smoke behind it, and Syme had heard a shot shriek past his ear.|det",
      "The new poet, who introduced himself by the name of Gabriel Syme was a very mild-looking mortal, with a fair, pointed beard and faint, yellow hair.|det",
      "Syme understood his rude impatience and instinctively looked over his shoulder to see whether the train was coming in sight.|irr",
      "Ordinary riverside houses become 'as empty as the mountains of the moon' in Syme's mind: an everyday scene made vast and strange.")
    return e.items


def findings() -> list[dict]:
    e = Entries("RW-IAI-02", "RW-IAI2", 5203, start=220)

    def F(d, stim, who, what, ok, w1, w2, w3, expl, weaken=False):
        stem = (WEAKEN if weaken else SUPPORT).format(who=who, what=what)
        e.add(d, stem, ok, [_w(w) for w in (w1, w2, w3)], expl, stimulus=stim)

    F(3, "Marine biologist Lena Okafor noticed that a reef fish, the striped grunter, makes clicking sounds at dusk. "
         "She hypothesizes that the clicks help members of a group stay together as light fades.",
      "Okafor", "hypothesis",
      "Grunters that were played recordings of the clicks in a dim tank swam toward the speaker and stayed close to it.",
      "Grunters made the same number of clicks at dusk whether they were alone or in a group of twenty fish.|opp",
      "The clicks of the striped grunter are lower in pitch than the clicks of most other reef fish.|irr",
      "Grunters spend the daylight hours feeding in open water and return to the shelter of the reef shortly before dusk.|det",
      "Fish moving toward and staying near the clicks in dim light is evidence that the sound keeps the group together.")
    F(4, "Historian Tomás Varga argues that the town of Elbury grew in the 1850s mainly because a new rail line made it easy to ship the town's wool to distant markets.",
      "Varga", "argument",
      "Wool shipments from Elbury tripled in the five years after the line opened, while the number of sheep farms nearby barely changed.",
      "Elbury's population grew by about the same amount in the 1850s as that of nearby towns that the rail line did not reach.|opp",
      "Many of the workers who built the rail line settled in Elbury after it was finished and took up farming.|rel",
      "The rail line through Elbury was paid for mostly by investors who lived in the capital, not in the town itself.|irr",
      "A sharp rise in shipped wool right after the line opened ties the town's growth to the railway's link with markets.")
    F(5, "Psychologist Ana Reyes hypothesizes that people remember a list of words better when they say the words aloud than when they read them silently, "
         "because speaking creates a distinct sound memory for each word.",
      "Reyes", "hypothesis",
      "Speaking aloud improved recall over silent reading, but only for participants who could hear their own voices.",
      "Participants who said the words aloud took longer to get through the list than participants who read them silently.|det",
      "Participants recalled more words from a short list than from a long list, whether they read aloud or silently.|irr",
      "Participants who mouthed the words without making a sound recalled as many words as those who said them aloud.|opp",
      "If the benefit appears only when speakers hear themselves, the sound memory is doing the work, which supports the explanation in the hypothesis.")
    F(6, "Botanist Ruth Adeyemi claims that the pale undersides of the leaves of the hillside sage reflect sunlight back onto the plant's lower leaves, "
         "letting those shaded leaves make more food than they otherwise could.",
      "Adeyemi", "claim",
      "Lower leaves of plants whose upper leaves were painted dark made less sugar than lower leaves of unpainted plants.",
      "Upper leaves of the hillside sage are thicker and waxier than its lower leaves.|irr",
      "Hillside sage plants growing in full sun are taller than those growing in partial shade.|irr",
      "Lower leaves of the hillside sage receive less direct sunlight than the plant's upper leaves do at midday in summer.|det",
      "Darkening the reflective undersides cut food production in the lower leaves, which is what the claim predicts. The 'less direct sunlight' choice restates the setup, not the effect.")
    F(5, "Economist Priya Mehta argues that when a city lowers bus fares, the number of riders rises mainly among people who previously walked, not among people who previously drove.",
      "Mehta", "argument",
      "After fares were cut in three cities, surveys found that most new riders had made the same trips on foot before the change.",
      "After fares were cut in three cities, total bus ridership rose by about 15 percent within a year.|part",
      "After fares were cut in three cities, traffic on major roads fell sharply during the morning rush hour each weekday.|opp",
      "After fares were cut in three cities, the cost of running the buses rose because more buses were added.|irr",
      "The argument is about who the new riders are. Only the key says they used to walk; a general rise in riders is only part of the claim.")
    F(4, "Linguist Omar Haddad hypothesizes that children learning two languages at once sometimes mix words from both in one sentence because they choose whichever word they know best, "
         "not because they are confused about which language is which.",
      "Haddad", "hypothesis",
      "Children mixed languages mostly when they lacked a word, and rarely with adults who knew only one language.",
      "Children who learned two languages at once began speaking at about the same age as children who learned one language.|irr",
      "Children mixed languages just as often with adults who knew only one of the languages as with adults who knew both.|opp",
      "Children learning two languages knew fewer words in each language than children learning only one language.|det",
      "Mixing to fill gaps, and avoiding it with listeners who would not understand, shows the children can tell the languages apart.")
    F(6, "Archaeologist Mei Lin argues that the stone circle at Carrow Hill was used to mark the midwinter sunrise, as some local accounts claim.",
      "Lin", "argument",
      "The two tallest stones of the circle frame the point on the horizon where the Sun rises at midwinter.",
      "The stones of the circle were dragged to Carrow Hill from a quarry about 30 kilometers away.|irr",
      "Pottery found near the circle dates from the same period as other circles in the region.|irr",
      "Several local accounts describe gatherings at Carrow Hill in midwinter, though none mention the sunrise.|und",
      "An alignment of the main stones with the midwinter sunrise point is direct physical evidence for the claimed use.")
    F(7, "Ecologist Sam Whitlock claims that wolves returning to a valley reduced overgrazing by elk not mainly by killing elk, but by making elk avoid open riverbanks where they could easily be caught.",
      "Whitlock", "claim",
      "Willows recovered along open riverbanks even in years when the number of elk in the valley stayed the same.",
      "The number of elk in the valley fell by nearly half in the decade after the wolves returned, mostly because of wolf kills.|opp",
      "Willows along the riverbanks grew taller in years with heavy spring rain than in dry years.|irr",
      "Wolves in the valley hunted elk more often in winter than in summer, when the elk were scattered.|irr",
      "If willows recovered without any fall in elk numbers, fewer kills cannot explain it; changed elk behavior can. A large fall in elk numbers would point to killing instead.")
    F(5, "Art historian Clara Novak argues that the painter Jonas Brandt added the small blue boat to his 1872 harbor scene years after he first finished the painting.",
      "Novak", "argument",
      "An 1873 print made from the painting shows the harbor exactly as it is today, but without the blue boat.",
      "The blue paint used for the boat was widely available to painters throughout the 1870s and 1880s.|und",
      "Brandt painted at least six harbor scenes during the 1870s, and most of them include boats.|irr",
      "The blue boat is painted with smaller and more careful brushstrokes than the rest of the water around it.|und",
      "A copy made soon after 1872 without the boat shows the boat was not there at first. The paint and brushwork choices fit either account.")
    F(4, "Nutrition researcher David Osei hypothesizes that students who eat breakfast perform better on morning tests mainly because they are less distracted by hunger.",
      "Osei", "hypothesis",
      "Students who skipped breakfast but ate a snack right before the test scored as well as breakfast eaters.",
      "Students who ate breakfast also tended to go to bed earlier on school nights than students who skipped it.|opp",
      "Students scored higher on morning tests in the spring term than in the autumn term.|irr",
      "Students who ate breakfast scored higher on morning tests than on afternoon tests.|irr",
      "If removing hunger just before the test closes the gap, hunger is the likely reason. An earlier bedtime would offer a different explanation.")
    F(6, "Astronomer Hana Sato claims that the star Kepra-9 dims every 41 days because a planet passes in front of it, not because of spots on the star's surface.",
      "Sato", "claim",
      "Every dip in Kepra-9's brightness has exactly the same depth and length, unlike the changing dips that spots cause.",
      "Kepra-9 is slightly cooler than the Sun and lies about 900 light-years from Earth, which puts it among the nearer stars of its type.|irr",
      "Kepra-9's brightness drops by less than 1 percent during each dip, which is too little to be seen with the naked eye from Earth.|det",
      "Stars like Kepra-9 often have spots, and some of these spots last for many weeks before they finally fade away and disappear.|opp",
      "A passing planet blocks the same amount of light for the same time on every orbit, while spots change. Identical dips favor the planet.")
    F(5, "Sociologist Imani Brooks argues that people in the town of Westhollow trust their neighbors more since the town opened a weekly street market, because the market gives neighbors regular chances to meet.",
      "Brooks", "argument",
      "Residents who visit the market most often report the largest increase in trust toward the neighbors on their own street.",
      "The street market sells mostly fruit, vegetables and bread that are grown or baked within the county.|irr",
      "Trust in neighbors rose by the same amount in nearby towns that did not open a market or hold any other weekly event.|opp",
      "Most of the people who sell goods at the market live outside Westhollow and travel to the town each week.|irr",
      "A larger rise in trust among the most frequent visitors links the change to meeting at the market.")
    F(3, "Engineer Kofi Mensah claims that a new road surface made with recycled glass stays cooler on hot days than ordinary asphalt.",
      "Mensah", "claim",
      "On the same summer afternoons, glass test patches measured several degrees cooler than nearby asphalt.",
      "The glass surface cost about the same to lay as ordinary asphalt on the test road.|irr",
      "Drivers reported that the glass surface felt smooth and quiet under their tires.|irr",
      "Ordinary asphalt absorbs most of the sunlight that falls on it during the day and releases the heat at night.|det",
      "A direct temperature comparison on the same afternoons is the most direct support.")
    F(7, "Historian Grace Liang argues that the 1790s letters signed 'A Farmer' in the Ridgeport Courier were written by the newspaper's own editor, Elias Thorne, and not by a farmer.",
      "Liang", "argument",
      "The letters repeat unusual spellings that appear in Thorne's private diary and in no other writing from the town.",
      "The letters discuss crop prices and weather in great detail, as a working farmer might.|opp",
      "The Ridgeport Courier often printed letters from readers under names that hid the writers' real identities.|und",
      "Thorne owned the Courier for nearly thirty years and wrote most of its unsigned articles.|und",
      "Spellings shared only with Thorne's private diary point to him in particular. That he wrote unsigned articles, or that the paper used pen names, fits but does not single him out.")
    F(4, "Zoologist Felix Andersen hypothesizes that young ravens learn which foods are safe by watching older ravens eat.",
      "Andersen", "hypothesis",
      "Young ravens refused a new food until they saw an adult eat it, then ate it themselves within minutes.",
      "Young ravens refused a new food even after watching an adult eat it, and tried it only when very hungry.|opp",
      "Adult ravens ate more of a new food when it was placed near the nest than when it was placed far away.|irr",
      "Young ravens were more likely to approach a new object when other young ravens were nearby.|irr",
      "Eating the food only after seeing an adult eat it is learning by watching.")
    F(5, "Musicologist Rosa Delgado claims that the composer Ilse Marten wrote her famous Night Waltz for a small home piano, not for a concert hall instrument.",
      "Delgado", "claim",
      "The waltz avoids the lowest and highest notes that only concert pianos of Marten's time could play.",
      "The Night Waltz was first performed in public in a large concert hall in Vienna in 1861.|opp",
      "Marten wrote more than forty waltzes over her career, most of them for students.|irr",
      "The Night Waltz takes about four minutes to perform and is in the key of A minor.|irr",
      "A piece that stays within the range of the smaller instrument fits writing for that instrument.")
    F(6, "Agricultural scientist Noor Rahimi hypothesizes that planting clover between rows of corn raises corn yields because the clover adds nitrogen to the soil.",
      "Rahimi", "hypothesis",
      "Corn grown with clover did no better than corn grown alone in fields already given plenty of nitrogen.",
      "Corn grown with clover yielded more than corn grown alone, but only in fields that were also watered every day.|irr",
      "Clover planted between rows of corn reduced the number of weeds growing in those rows.|rel",
      "Corn yields in the region rose in years with more summer rain, whether or not clover was planted.|irr",
      "If clover helps only where nitrogen is short, nitrogen is the likely reason. Fewer weeds would be a different explanation.")
    F(4, "Geologist Victor Lund claims that the round hollows on the plain near Moss Creek formed where large blocks of ice, left behind by a retreating glacier, slowly melted.",
      "Lund", "claim",
      "Glacial meltwater sand and gravel surround each hollow, and hollows occur only inside the glacier's former edge.",
      "The hollows fill with rainwater each spring and become shallow ponds used by migrating birds.|irr",
      "The plain near Moss Creek is used for grazing cattle, and few trees grow there.|irr",
      "Some of the hollows are much deeper than others, and a few of them are almost perfectly round in shape.|det",
      "Glacial deposits around each hollow, and hollows only where the ice once was, fit the melting-ice explanation.")
    F(5, "Public health researcher Elijah Moore argues that a city's new bike lanes, not better weather, explain the rise in cycling to work over the past two years.",
      "Moore", "argument",
      "Cycling to work rose sharply on streets that gained bike lanes and stayed flat on nearby streets that did not.",
      "The past two years had more dry, mild days than the two years before them.|opp",
      "Most people who cycle to work in the city travel less than eight kilometers each way.|irr",
      "The city also built new bike parking racks near several large office buildings and train stations in the same two years.|rel",
      "Weather is the same on neighboring streets, so a rise only where lanes were added points to the lanes.")
    F(6, "Literary scholar Aiko Tanaka argues that the poet Wren Halsey revised her early poems late in life to make them sound more modern.",
      "Tanaka", "argument",
      "Halsey's 1965 collection swaps old words such as 'thee' in her 1922 poems for everyday ones, keeping their subjects.",
      "Halsey's 1965 collection includes twelve new poems that do not appear in any of her earlier books.|irr",
      "Critics in 1922 praised Halsey's early poems for their fresh and unusual images.|irr",
      "Halsey's 1965 collection was published by a different company than her first book.|irr",
      "Swapping old-fashioned words for everyday ones in the same poems is revision toward a modern sound.")
    # weaken items
    F(5, "Entomologist Bruno Silva hypothesizes that a species of moth is drawn to a certain orchid by the flower's scent rather than by its color.",
      "Silva", "hypothesis",
      "Moths visited unscented paper flowers painted like the orchid as often as they visited real orchids.",
      "Moths visited real orchids more often at night, when the flowers release the most scent.|opp",
      "The orchid's scent can be detected by people only from a few centimeters away.|irr",
      "Moths visited orchids growing in the shade as often as those growing in open, sunny clearings nearby.|irr",
      "If scentless look-alikes attract the moths just as well, scent is not what draws them, which weakens the hypothesis.",
      weaken=True)
    F(6, "Economist Leila Farah claims that a rise in the price of coffee in the town of Dunmore was caused by a poor harvest abroad, not by a new local tax on cafés.",
      "Farah", "claim",
      "Coffee for home brewing, which the tax did not cover, kept its price while café prices rose.",
      "Coffee prices rose by about the same amount in towns that did not introduce any tax on cafés.|opp",
      "Reports from coffee-growing regions describe a dry season that cut the harvest by a fifth.|opp",
      "Most cafés in Dunmore buy their beans from the same two wholesale suppliers.|irr",
      "A poor harvest would raise all coffee prices. If only taxed café coffee rose, the tax looks like the cause, which weakens Farah's claim.",
      weaken=True)
    F(4, "Ornithologist Wren Castillo claims that city songbirds sing at a higher pitch than country songbirds of the same species so they can be heard over low traffic noise.",
      "Castillo", "claim",
      "City songbirds in quiet parks far from roads sing at the same high pitch as those beside busy streets.",
      "City songbirds raise their pitch further on weekday mornings, when traffic is heaviest.|opp",
      "Traffic noise is concentrated at low pitches, below most birdsong.|opp",
      "City songbirds of the species are slightly larger, on average, than country songbirds.|irr",
      "If birds far from traffic sing just as high, traffic noise does not explain the higher pitch. The other two noise choices support the claim.",
      weaken=True)
    F(7, "Historian Marcus Webb argues that the Grenfield weaving guild declined after 1720 because cheaper imported cloth took its customers, not because the guild's own rules limited how many weavers it could train.",
      "Webb", "argument",
      "Guild records show steady orders after 1720, while trained weavers dwindled as the guild turned away apprentices.",
      "Customs records show that imports of cheap cloth into Grenfield more than doubled between 1715 and 1730.|opp",
      "The guild's rules limiting apprentices were written in 1650, long before the decline began.|opp",
      "Several weavers who left the guild after 1720 opened their own shops in nearby towns.|irr",
      "Steady orders mean customers were not lost, and the shrinking workforce points to the guild's rules. That undercuts Webb.",
      weaken=True)
    F(5, "Psychologist Tess Ivanova hypothesizes that background music helps people solve puzzles because it improves their mood.",
      "Ivanova", "hypothesis",
      "People who heard music they rated as unpleasant solved puzzles just as well as those who heard music they enjoyed.",
      "People who heard music they enjoyed reported better moods and solved more puzzles than those who worked in silence.|opp",
      "People solved more puzzles in the morning than in the evening, with or without music.|irr",
      "People who heard music took slightly longer to begin each puzzle than those who worked in silence.|irr",
      "If unpleasant music helps as much as enjoyable music, better mood is not the reason, which weakens the hypothesis.",
      weaken=True)
    F(6, "Marine scientist Pablo Quintero claims that a seaweed farm off the coast of Lisport made the nearby water less acidic.",
      "Quintero", "claim",
      "Water at a site 20 kilometers away, far from any farm, became less acidic by the same amount over the same years.",
      "Water inside the seaweed farm became less acidic than water just outside it during the growing season.|opp",
      "Seaweed takes up carbon dioxide from the water as it grows, which tends to make water less acidic.|opp",
      "The seaweed farm employs about forty people from Lisport during the harvest months each spring and summer.|irr",
      "If water far from the farm changed just as much, something other than the farm likely caused the change.",
      weaken=True)
    F(4, "City planner Hana Okoye claims that planting trees along Grant Avenue reduced summer temperatures on the street.",
      "Okoye", "claim",
      "Summer temperatures fell by the same amount on nearby streets where no trees were planted.",
      "Summer temperatures on Grant Avenue were lower in the shade of the new trees than in the sun.|opp",
      "Residents of Grant Avenue said they spent more time outdoors after the trees were planted.|irr",
      "Some of the trees planted on Grant Avenue were removed after storms damaged them.|irr",
      "An equal drop on streets without trees suggests a cause other than the trees.",
      weaken=True)
    F(7, "Anthropologist Zara Mendes argues that the people of the ancient settlement at Tor Vell grew barley themselves rather than trading for it.",
      "Mendes", "argument",
      "The settlement held no sickles, grinding stones or storage pits, and its barley is a variety grown only on the far coast.",
      "Barley grains were found in many of the settlement's cooking hearths and rubbish heaps.|und",
      "The soils around Tor Vell are well suited to barley, and the climate there was milder then than it is today.|opp",
      "The settlement held many shells from the far coast, which people may have traded for or collected.|und",
      "No farming tools, and grains of a variety grown only far away, point to trade. Good soil supports Mendes, and shells or hearth grains do not settle the question.",
      weaken=True)
    F(5, "Materials scientist Jonas Ekström claims that a new paint keeps houses cooler mainly by reflecting sunlight, not by releasing heat at night.",
      "Ekström", "claim",
      "Houses with the new paint stayed cooler than other houses even on cloudy days, when there was little sunlight to reflect.",
      "Houses with the new paint stayed coolest on bright, sunny afternoons, when the most sunlight fell on their walls and roofs.|opp",
      "The new paint costs about twice as much as ordinary white paint and lasts about as long.|irr",
      "Houses with the new paint used less electricity for cooling during the summer months.|und",
      "A cooling effect that holds on cloudy days, when there is little to reflect, points to some other process.",
      weaken=True)
    F(4, "Education researcher Mina Park claims that students in Hollis County read more books after the county extended library hours into the evening.",
      "Park", "claim",
      "Library records show that the number of books borrowed by students did not change after the hours were extended.",
      "Library records show that most students who visited in the evening borrowed at least one book.|opp",
      "The libraries in Hollis County added a new computer room the same year the hours were extended.|irr",
      "Students in Hollis County reported that they preferred reading at home to reading in the library, especially at night.|irr",
      "If borrowing did not change, the data do not show students reading more, which weakens the claim.",
      weaken=True)
    return e.items
