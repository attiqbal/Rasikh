"""Third batch of hand-written GMAT Focus critical reasoning drafts (assumption, strengthen and
weaken, flaws, evaluation, boldface roles and inference). Original Examutor writing about invented
places, firms and studies. Author keys: each needs an independent blind solve before approval.
"""
from __future__ import annotations

from common import LETTERS, Bank, lettered

# (skill, difficulty, argument and question, key, four wrong options, explanation)
GM_CR3: list[tuple[str, int, str, str, list[str], str]] = []


def build() -> Bank:
    bank = Bank("gmat", seed=2026_11_21, written_tag="X")
    rng = bank.rng
    for skill, diff, stem, key, wrong, expl in GM_CR3:
        assert len(wrong) == 4 and key not in wrong, stem[:60]
        opts = [key, *wrong]
        rng.shuffle(opts)
        bank.written(skill, diff, "multiple_choice", stem, LETTERS[opts.index(key)], expl, options=lettered(opts))
    return bank


# ---- assumption (GM-VR-03), part 1
GM_CR3 += [
    ("GM-VR-03", 2, "The Quarry Lane swimming pool plans to raise its income by opening an hour earlier each weekday. The manager points out that several regular swimmers have said they would like to swim before work.\n\nThe manager's plan assumes that",
     "enough swimmers will come in the extra hour to bring in more than it costs to open",
     ["the pool's evening sessions are already more crowded than its morning sessions", "swimmers who come before work will also buy drinks and snacks at the pool café", "the regular swimmers who asked for the change will swim on every weekday morning", "other pools in the area do not already open early in the morning on weekdays"],
     "The plan raises income only if the extra hour earns more than it costs. The tempting trap is the claim that the requesters swim every weekday, which is stronger than the plan needs."),
    ("GM-VR-03", 3, "Tallis Hardware will stop printing its paper catalogue and instead email it to customers. The owners reason that this will save printing and postage costs without reducing catalogue orders.\n\nWhich of the following is an assumption on which the owners' reasoning depends?",
     "Most customers who order from the catalogue can and will read it by email.",
     ["Printing costs have risen faster than postage costs in the past five years.", "Customers who order online spend more per order than those who phone in.", "Rival hardware firms have also stopped printing their paper catalogues.", "The emailed catalogue will contain more products than the printed one did."],
     "If catalogue readers cannot or will not read it by email, orders fall. Rivals' behaviour is irrelevant to whether Tallis's own orders hold up."),
    ("GM-VR-03", 3, "A school canteen in Brenmouth replaced fizzy drinks with water and milk. The head teacher expects pupils to drink fewer sugary drinks during the school day as a result.\n\nThe head teacher's expectation depends on the assumption that",
     "pupils will not simply bring sugary drinks from home to drink at school",
     ["pupils prefer milk to water when both are offered at the same price", "the canteen will earn as much from water and milk as it did from fizzy drinks", "pupils at Brenmouth drink more sugary drinks than pupils at other schools", "parents of most pupils support the decision to remove the fizzy drinks"],
     "Removing the drinks from the canteen cuts consumption only if pupils do not replace them from elsewhere. Parental support is pleasant but not needed for the outcome."),
    ("GM-VR-03", 2, "A museum in Carrow wants more school groups to visit, so it will offer free entry to school groups. The director says the entry charge is what keeps schools away.\n\nThe director's reasoning assumes that",
     "schools are not kept away mainly by other costs, such as the cost of transport",
     ["the museum's exhibits are suitable for pupils of every age group", "the museum earns most of its income from adult visitors, not schools", "school groups will spend money in the museum shop during their visits", "teachers would prefer to visit the museum than any other in the region"],
     "If transport or other costs are the real barrier, free entry will not bring schools in. The shop spending option concerns revenue, not visits."),
    ("GM-VR-03", 4, "Dorrington Council plans to reduce flooding in the lower town by planting trees on the hills above it. Tree roots help soil absorb rainwater, so less water will run off the hills into the town.\n\nThe council's plan depends on which of the following assumptions?",
     "Much of the floodwater in the lower town comes from rain running off those hills.",
     ["Trees planted on the hills will grow faster than trees planted in the town.", "The cost of planting the trees is lower than the cost of building flood walls.", "Residents of the lower town have asked the council to plant more trees.", "Rainfall in Dorrington has increased over the past twenty years or so."],
     "If the floods come mainly from the river or drains rather than hill runoff, the trees will not help. The cost comparison is about whether the plan is wise, not whether it works."),
    ("GM-VR-03", 4, "Pell & Garth, a law firm, found that its lawyers who bill the most hours also bring in the most new clients. The managing partner concludes that pressing all lawyers to bill more hours will bring in more new clients.\n\nThe conclusion assumes that",
     "billing many hours is not merely a result of having brought in many clients",
     ["lawyers who bill many hours are paid more than other lawyers at the firm", "new clients are more profitable for the firm than its existing clients", "most lawyers at the firm could bill more hours if they were pressed to", "clients prefer lawyers who have worked at the firm for many years"],
     "The correlation may run the other way: lawyers with many clients have more work to bill. The option about lawyers being able to bill more is relevant to feasibility but does not address the causal claim."),
    ("GM-VR-03", 5, "In Selwick, a ban on cars in the old market square was followed by a 20 percent rise in the number of people visiting the square on weekends. Planners in Ostrey, a town with a similar square, argue that a car ban there would also raise weekend visits.\n\nThe planners' argument assumes which of the following?",
     "The rise in Selwick was not due mainly to something that Ostrey lacks.",
     ["Ostrey's square has more shops and cafés than Selwick's square has.", "Most visitors to Selwick's square arrive on foot or by bicycle.", "Weekend visitors spend more in the square than weekday visitors do.", "Ostrey's residents drive into their square more than Selwick's did."],
     "Transferring a result between towns requires that the cause in Selwick also operates in Ostrey. The option about Ostrey having more shops is a difference that could help or hurt, so it is not required."),
    ("GM-VR-03", 4, "Vane Logistics will equip its trucks with software that plans routes to avoid left turns across traffic. The company expects this to cut accidents involving its trucks.\n\nWhich of the following is an assumption on which the company's expectation depends?",
     "A meaningful share of the trucks' accidents occur while turning across traffic.",
     ["The software will also cut fuel use by shortening the trucks' delivery routes.", "Drivers who follow the software will reach customers faster than they did before.", "Other haulage firms have reported fewer accidents after using similar software.", "Accidents involving the company's trucks have been rising over the past year."],
     "Avoiding these turns lowers accidents only if such turns cause some of them. The fuel option is a separate benefit and is not needed."),
    ("GM-VR-03", 5, "Herbalist: People in the hill villages of Corvia drink a tea made from marrow-leaf every day, and they rarely suffer from joint pain in old age. So marrow-leaf tea protects the joints.\n\nThe herbalist's argument assumes that",
     "the villagers' low rate of joint pain is not due to some other feature of their lives",
     ["marrow-leaf tea has no unpleasant side effects for people who drink it daily", "people outside Corvia could easily obtain marrow-leaf to make the tea", "the villagers began drinking the tea in childhood rather than in old age", "the villagers would report joint pain to a doctor if they suffered from it"],
     "The argument infers cause from an association, so it must assume no other factor, such as diet or activity, explains the low pain rate. The option about reporting pain to a doctor is tempting but the claim rests on rarely suffering, not on medical reports."),
    ("GM-VR-03", 5, "Fernhill University will raise the grade needed to enter its engineering course. The dean argues that, since students with higher entry grades are less likely to fail the first year, the change will lower the percentage of first-year engineering students who fail.\n\nThe dean's argument relies on the assumption that",
     "some applicants admitted under the old rule had grades below the new required grade",
     ["students with higher entry grades also earn higher salaries after they graduate", "the first year of the course will not be made any easier in the coming years", "other universities have already raised their own entry grades for engineering", "students who fail the first year often move to another course at Fernhill"],
     "If no admitted student had a grade below the new bar, the intake and its failure rate would not change. The option about the first year not getting easier is not needed, since an easier year would only lower failures further."),
]

# ---- assumption (GM-VR-03), part 2
GM_CR3 += [
    ("GM-VR-03", 6, "Over the past five years, the share of Quillon Bank's loans that went unpaid fell from 4 percent to 2 percent, while the bank's total lending doubled. A board member concludes that the bank's loan officers have become better at judging which borrowers will repay.\n\nThe board member's conclusion depends on which of the following assumptions?",
     "The bank's recent borrowers were not, as a group, much less likely to default than its earlier ones.",
     ["The total amount lost on unpaid loans was lower in the final year than in the first year.", "The bank's loan officers have received more training than officers at rival banks.", "The bank charges higher interest rates now than it charged five years ago.", "Most of the bank's new lending went to borrowers who had borrowed from it before."],
     "A falling default rate credits the officers only if the pool of applicants did not simply get safer, for example in a boom. The trap is the amount lost: with lending doubled, 2 percent of the larger total equals 4 percent of the old one, and the conclusion is about judgment, not totals."),
    ("GM-VR-03", 6, "Ecologist: Since the Drave River dam was removed, salmon have been seen spawning upstream of the old dam site for the first time in decades. Removing the three remaining dams on the river's tributaries would therefore increase the river's total salmon population.\n\nThe ecologist's argument assumes that",
     "the tributaries above those dams have conditions in which salmon could successfully spawn",
     ["salmon spawning upstream of the old dam site produce more young than salmon spawning below it", "the three remaining dams provide less electricity than the removed dam provided", "salmon seen above the old dam site had not previously spawned elsewhere in the river", "the cost of removing each tributary dam is lower than the cost of the first removal"],
     "Opening the tributaries helps only if salmon can actually breed there. The tempting option about salmon not having spawned elsewhere bears on the first dam's effect, but the conclusion can hold even if some spawning merely moved, as long as new habitat adds capacity."),
    ("GM-VR-03", 7, "Ardley Motors' share of the regional car market rose from 10 percent to 12 percent after it extended its warranty from three years to five. Its chief executive argues that the longer warranty was worth its cost, because each percentage point of market share brings in more profit than the warranty extension costs per point gained.\n\nWhich of the following is an assumption required by the chief executive's argument?",
     "Ardley's market share would not have risen by as much had the warranty stayed at three years.",
     ["The total number of cars sold in the region did not fall during the period.", "Ardley's main rival did not extend its own warranty during the same period.", "Customers who bought Ardley cars for the warranty will buy from Ardley again.", "Warranty repair costs at Ardley are lower than at most other carmakers."],
     "The cost-benefit claim credits the warranty with the two-point gain, so it needs the gain not to have happened anyway. The total-market option is a trap: share profits per point are given, so the market's size is already built into the comparison."),
    ("GM-VR-03", 6, "Nutrition researcher: In a ten-year study, adults who ate fermented foods at least four times a week were 30 percent less likely to develop type 2 diabetes than those who rarely ate them, even after we adjusted for weight, exercise and income. So adding fermented foods to one's diet lowers the risk of the disease.\n\nThe researcher's conclusion relies on the assumption that",
     "people who were already developing the disease did not tend to avoid fermented foods",
     ["fermented foods are eaten more often in rural areas than in large cities", "the study's participants reported their eating habits with perfect accuracy", "adults who ate fermented foods were less likely to smoke than the others", "fermented foods lower the risk of heart disease as well as of diabetes"],
     "Reverse causation remains open: early disease or medical advice might steer people away from these foods. Perfect accuracy of self-reports is too strong; the argument only needs errors not to bias the result."),
    ("GM-VR-03", 6, "Kelling Water Company says that installing household water meters in the town of Ambry reduced water use per household by 15 percent. It plans to install meters in Pewsey, expecting the same 15 percent cut, since Pewsey's households use about as much water as Ambry's did before meters.\n\nThe company's expectation depends on which of the following assumptions?",
     "Pewsey's households have about as much scope as Ambry's had to cut water use.",
     ["Pewsey's households are larger, on average, than the households in Ambry.", "The meters in Pewsey will be cheaper to install than the meters in Ambry.", "Water bills in Ambry fell after the meters were installed in the town.", "Ambry's residents supported the meters before they were installed there."],
     "Similar usage levels do not guarantee similar room to cut: if Pewsey's use is mostly essential, for example, the 15 percent saving will not repeat. The household size option is a difference that is not required and could cut either way."),
    ("GM-VR-03", 7, "Between 2015 and 2025, the number of patients treated for heatstroke in Talvern's hospitals rose by 40 percent, while Talvern's population grew by only 5 percent. A public health official concludes that heatstroke has become a more serious health threat in Talvern.\n\nThe official's conclusion depends on which of the following assumptions?",
     "People with heatstroke were not much more likely to go to hospital in 2025 than in 2015.",
     ["Average summer temperatures in Talvern rose between 2015 and 2025.", "Most of the patients treated for heatstroke in 2025 were over the age of 65.", "Talvern's hospitals had more beds in 2025 than they had in 2015.", "Heatstroke was the most common heat-related illness treated in Talvern in 2025."],
     "A rise in treated cases may reflect more people seeking care, not more illness. Rising temperatures would support the conclusion but are not required, since the threat could grow for other reasons, such as an ageing population."),
    ("GM-VR-03", 6, "Larkspur Software reports that 92 percent of the customers who answered its satisfaction survey rated its product as good or excellent. The company plans to use this figure in advertising as evidence that nearly all its customers are satisfied.\n\nThe company's plan to use the figure in this way assumes that",
     "customers who answered the survey were not much more satisfied than those who did not",
     ["more than half of the company's customers answered the satisfaction survey", "customers who rated the product as good would recommend it to their friends", "the company's rivals report lower satisfaction scores in their own surveys", "satisfied customers are more likely than others to renew their contracts"],
     "The figure speaks for all customers only if responders resemble non-responders. The response rate option is a trap: a high response rate would help, but it is neither necessary nor sufficient for the sample to be representative."),
    ("GM-VR-03", 7, "Historian: Letters from the 1720s show that merchants in the port of Saltreach complained far more often about piracy than merchants in the nearby port of Wenlow did. So pirates attacked ships bound for Saltreach more often than ships bound for Wenlow.\n\nThe historian's argument depends on the assumption that",
     "Saltreach merchants were not simply more inclined to complain about piracy in letters",
     ["more letters from Saltreach merchants survive today than letters from Wenlow merchants", "pirates in the 1720s preferred to attack ships carrying the most valuable cargo", "Saltreach handled more ships each year than Wenlow did in the 1720s", "piracy caused more financial loss to merchants than storms did in that period"],
     "More complaints indicate more attacks only if the two groups complained at similar rates per attack. The surviving-letters option is tempting, but the argument says complained far more often, which concerns frequency, and in any case more surviving letters is not required to be false."),
    ("GM-VR-03", 6, "The city of Brask plans to cut its annual spending on road repairs by switching to a new asphalt that costs 20 percent more to lay but, according to its maker, lasts twice as long before needing repair.\n\nThe city's plan relies on which of the following assumptions?",
     "The new asphalt will last much longer than the old one under Brask's own traffic and weather.",
     ["The maker of the new asphalt is the largest supplier of road materials in the country.", "Brask's roads carry more heavy lorries than the roads in most other cities.", "The old asphalt has become cheaper to lay over the past several years.", "Residents will notice fewer potholes in the first year after the switch."],
     "Paying 20 percent more saves money only if the longer life holds in Brask's conditions. Fewer potholes in year one is a different, short-term outcome and is not needed."),
    ("GM-VR-03", 4, "A survey of Rowan Hill residents found that most of them want a supermarket in the area. A developer concludes that a supermarket built there would be profitable.\n\nWhich of the following is an assumption on which the developer's conclusion depends?",
     "Enough residents who want the supermarket would actually shop there regularly.",
     ["Rowan Hill residents shop more often than residents of nearby areas.", "A supermarket would also attract shoppers from outside Rowan Hill.", "The survey asked residents which supermarket chain they prefer.", "Most Rowan Hill residents own a car and drive to do their shopping."],
     "Wanting a store is not the same as spending in it; profit needs actual custom. Outside shoppers would help but are not required."),
    ("GM-VR-03", 4, "Carvey Pharmaceuticals plans to sell its cough syrup in a cheaper plastic bottle instead of glass. The company says this will raise its profit on each bottle sold.\n\nThe company's claim assumes that",
     "the change will not reduce the price at which each bottle can be sold",
     ["customers have complained that the glass bottles break too easily", "plastic bottles are lighter and so cheaper to transport than glass", "the syrup has been the company's best-selling product for years", "competing cough syrups are already sold in plastic bottles"],
     "Profit per bottle rises from a cost cut only if the selling price holds. Lighter transport would add to the savings but is not needed for the claim."),
    ("GM-VR-03", 5, "Ridgeway Primary introduced a programme in which older pupils read with younger ones each week. After a year, the younger pupils' reading scores were higher than those of the previous year's younger pupils. The head teacher concludes that the programme raised reading scores.\n\nThe head teacher's conclusion assumes that",
     "this year's younger pupils were not stronger readers to begin with than last year's",
     ["the older pupils also improved their reading by taking part in the programme", "the programme took up less than an hour of classroom time each week", "parents of the younger pupils read with them at home more than before", "most other schools in the area do not run a similar reading programme"],
     "Comparing different cohorts credits the programme only if the cohorts started out alike. The option about parents reading more at home names a rival cause, so it weakens rather than being assumed."),
    ("GM-VR-03", 5, "Polder Airlines plans to fill more seats on its early morning flights by cutting their fares by 30 percent. The airline expects the plan to raise revenue from those flights.\n\nWhich of the following is an assumption on which the airline's expectation depends?",
     "The lower fares will attract enough extra passengers to make up for the lower price per seat.",
     ["Passengers on early morning flights mostly travel for business rather than leisure.", "Polder's later flights in the day are usually full or very nearly full already.", "Rival airlines will not also cut their fares on early morning flights this year.", "The fare cut will be advertised widely before the new timetable comes into force."],
     "A 30 percent fare cut raises revenue only if volume rises enough. Rivals not cutting fares is tempting, but the plan could still succeed even if they did, so it is not required."),
    ("GM-VR-03", 3, "A theatre in Holm wants to sell more tickets, so it will start staying open for an extra show on Sunday afternoons. Its manager says that many people have asked for a Sunday show.\n\nThe manager's plan assumes that",
     "Sunday shows will not mostly take audiences away from the theatre's other shows",
     ["the theatre's actors would prefer to perform on Sundays than on Mondays", "most people who asked for a Sunday show live within a short walk of it", "ticket prices for Sunday shows will be the same as for weekday shows", "the theatre has staged more shows this year than it did last year"],
     "If Sunday viewers would otherwise have come on another day, total tickets do not rise. The ticket price option is not needed for selling more tickets."),
    ("GM-VR-03", 2, "Bryn's Bakery stopped selling sliced bread after noticing that its customers buy far more whole loaves. The owner concludes that the change will not lose the bakery many customers.\n\nThe owner's conclusion assumes that",
     "few customers come to the bakery mainly to buy sliced bread",
     ["whole loaves cost the bakery less to make than sliced loaves", "the bakery's customers prefer brown bread to white bread", "sliced bread sells well in the supermarket across the road", "the bakery will add new kinds of cake in place of sliced bread"],
     "Customers who come only for sliced bread would be lost. Lower production cost is a reason for the change, not something the conclusion about customers needs."),
]
