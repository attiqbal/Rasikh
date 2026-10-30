"""Option sets for the IAI-03 table items, rewritten so the correct choice is not the longest or most detailed.

Keys are unchanged in meaning; distractors now carry figures from (or misreadings of) the table.
Format matches rw_errata.ERRATA (`opts`, `key`).
"""
from __future__ import annotations

BALANCE: dict[str, dict] = {
    "EX-RW-IAI3-0002": dict(
        opts=["plants grown under red light averaged the greatest height, at 18 cm.",
              "plants grown under blue light averaged the greatest height, at 12 cm.|misread",
              "plants grown under white light averaged the greatest height, at 15 cm.|misread",
              "plants grown under red and blue light averaged the same height, at 18 cm.|misread"],
        key="plants grown under red light averaged the greatest height, at 18 cm."),
    "EX-RW-IAI3-0003": dict(
        opts=["the percentage of bike commuters fell between 2018 and 2022, from 9 percent to 4 percent.|misread",
              "the percentage of bike commuters doubled between 2020 and 2022, rising from 6 percent to 9 percent.|misread",
              "in 2020, the percentage of bike commuters was 9 percent, the highest of the three years.|misread",
              "the percentage of bike commuters rose with each measurement, from 4 percent in 2018 to 9 percent in 2022."],
        key="the percentage of bike commuters rose with each measurement, from 4 percent in 2018 to 9 percent in 2022."),
    "EX-RW-IAI3-0004": dict(
        opts=["on average, participants who did not use the app took more steps per day than app users did.|misread",
              "on average, app users took about 14,500 steps a day, the sum of the two group averages.|misread",
              "app users and non-users averaged nearly the same number of daily steps, at about 7,000.|misread",
              "on average, app users took about 2,300 more steps per day than participants who did not use the app."],
        key="on average, app users took about 2,300 more steps per day than participants who did not use the app."),
    "EX-RW-IAI3-0005": dict(
        opts=["More coffee shops than restaurants closed within the first year, which supports her claim.",
              "The same number of coffee shops and restaurants closed within the first year, which does not support her claim.|misread",
              "Most coffee shops and restaurants closed within the first year, which supports her claim.|misread",
              "Fewer coffee shops than restaurants closed within the first year, which does not support her claim."],
        key="Fewer coffee shops than restaurants closed within the first year, which does not support her claim."),
    "EX-RW-IAI3-0006": dict(
        opts=["treatment B led to faster recovery, since its patients spent an average of 12 days recovering.|misread",
              "treatment A led to an average recovery three days faster than treatment B among equal-sized groups.",
              "treatment A included more patients than treatment B, 40 compared with 12.|misread",
              "treatment A and treatment B produced identical average recovery times of about 9 days.|misread"],
        key="treatment A led to an average recovery three days faster than treatment B among equal-sized groups."),
    "EX-RW-IAI3-0007": dict(
        opts=["the restoration benefited all three species by roughly equal amounts, adding about 10 pairs each.|misread",
              "the restoration appears to have helped herons far more than egrets, while ibises did not increase.",
              "the restoration benefited ibises more than the other two species, as their nesting pairs grew most.|misread",
              "egret pairs more than doubled after the restoration, rising from 22 pairs to 25 pairs.|misread"],
        key="the restoration appears to have helped herons far more than egrets, while ibises did not increase."),
    "EX-RW-IAI3-0008": dict(
        opts=["the four-person households cut their water use by the greatest percentage, from 240 to 216 gallons.|misread",
              "the one-person households cut their water use by the greatest amount, from 70 to 62 gallons.|misread",
              "all three household sizes cut their water use by exactly 10 percent after the campaign.|misread",
              "the two-person households cut their water use by the greatest percentage, 20 percent, from 130 to 104 gallons."],
        key="the two-person households cut their water use by the greatest percentage, 20 percent, from 130 to 104 gallons."),
    "EX-RW-IAI3-0009": dict(
        opts=["the most birds were seen on Monday, when students counted 12 birds at the feeder.|misread",
              "fewer birds were seen on Wednesday than on Friday, with counts of 16 and 20.|misread",
              "the same number of birds was seen on Monday and on Friday, 16 birds each day.|misread",
              "the most birds were seen on Wednesday, when students counted 20 birds at the feeder."],
        key="the most birds were seen on Wednesday, when students counted 20 birds at the feeder."),
    "EX-RW-IAI3-0010": dict(
        opts=["rye was the best seller on Saturday, with 18 loaves sold.|misread",
              "sourdough sold the most loaves, 45, while rye sold the fewest, 18.",
              "whole wheat sold the fewest loaves on Saturday, at 27 loaves.|misread",
              "sourdough and whole wheat sold the same number of loaves, 45 each.|misread"],
        key="sourdough sold the most loaves, 45, while rye sold the fewest, 18."),
    "EX-RW-IAI3-0011": dict(
        opts=["dissolved oxygen decreased with distance from the outflow, from 7.4 mg/L at 1 km to 3.1 mg/L at 10 km.|misread",
              "dissolved oxygen was highest at 1 km, at 3.1 mg/L, and lowest at 10 km, at 7.4 mg/L.|misread",
              "dissolved oxygen rose with distance from the outflow, from 3.1 mg/L at 1 km to 7.4 mg/L at 10 km.",
              "dissolved oxygen was the same at 5 km and 10 km, at about 7 mg/L.|misread"],
        key="dissolved oxygen rose with distance from the outflow, from 3.1 mg/L at 1 km to 7.4 mg/L at 10 km."),
    "EX-RW-IAI3-0012": dict(
        opts=["a majority of students at both schools preferred paper, with Lakeview students the more likely to choose it.|misread",
              "a majority of students at both schools preferred computers, with only about a third choosing paper.|misread",
              "a majority of Hillcrest students preferred paper, but a majority of Lakeview students preferred computers.",
              "fewer Hillcrest students than Lakeview students preferred paper, 128 compared with 84.|misread"],
        key="a majority of Hillcrest students preferred paper, but a majority of Lakeview students preferred computers."),
    "EX-RW-IAI3-0013": dict(
        opts=["The players' average time rose each month, from 12.4 seconds to 13.2 seconds, which supports the claim.|misread",
              "The players' average time was lowest in January, at 13.2 seconds, which supports the claim.|misread",
              "The players' average time fell each month, from 13.2 seconds to 12.4 seconds, which fits the coach's claim.",
              "The players' average time stayed the same from February to March, which is consistent with the claim.|misread"],
        key="The players' average time fell each month, from 13.2 seconds to 12.4 seconds, which fits the coach's claim."),
    "EX-RW-IAI3-0014": dict(
        opts=["Clinic X had the higher survival rate in every age group, including patients 65 and over.|misread",
              "Clinic Y had the higher survival rate in every age group, including patients under 40.|misread",
              "Clinic Y had the higher rate among patients 40 and over, but Clinic X did better among patients under 40.",
              "both clinics had identical survival rates among patients 65 and over, at 60 percent.|misread"],
        key="Clinic Y had the higher rate among patients 40 and over, but Clinic X did better among patients under 40."),
    "EX-RW-IAI3-0015": dict(
        opts=["the renewable share of the town's energy quadrupled from 2015 to 2025, while heating use doubled.|misread",
              "between 2015 and 2025, both the energy share and the heating share rose by less than a factor of two.|misread",
              "between 2015 and 2025, the renewable energy share more than tripled and the heating share more than quadrupled.",
              "the heating share grew faster than the energy share between 2015 and 2020, and slower after 2020.|misread"],
        key="between 2015 and 2025, the renewable energy share more than tripled and the heating share more than quadrupled."),
    "EX-RW-IAI3-0016": dict(
        opts=["Thursday had the most visitors, with 80 visitors counted by the park ranger.|misread",
              "Sunday had more visitors than Saturday, with 180 visitors compared with 210.|misread",
              "Friday had the fewest visitors of the four days, with 95 visitors counted.|misread",
              "Saturday had the most visitors of the four days, with 210 visitors counted."],
        key="Saturday had the most visitors of the four days, with 210 visitors counted."),
    "EX-RW-IAI3-0017": dict(
        opts=["average nightly homework time fell with grade level, from 110 minutes in 7th grade to 45 in 11th.|misread",
              "average nightly homework time grew with grade level, from 45 minutes in 7th grade to 110 in 11th.",
              "ninth graders spent the most time on homework each night, at an average of 75 minutes.|misread",
              "seventh graders and eleventh graders spent the same time on homework, about 45 minutes a night.|misread"],
        key="average nightly homework time grew with grade level, from 45 minutes in 7th grade to 110 in 11th."),
    "EX-RW-IAI3-0018": dict(
        opts=["omnivores averaged more fiber than vegetarians, 32 grams compared with 21 grams a day.|misread",
              "vegetarians averaged exactly twice the fiber of omnivores, 32 grams compared with 16 grams a day.|misread",
              "vegetarians averaged about 11 grams more fiber a day than omnivores and over twice that of the low-carbohydrate group.",
              "the low-carbohydrate group averaged more than 20 grams of fiber a day, close to the omnivores.|misread"],
        key="vegetarians averaged about 11 grams more fiber a day than omnivores and over twice that of the low-carbohydrate group."),
    "EX-RW-IAI3-0019": dict(
        opts=["preference for chat support increased with age, from 11 percent among 18-34 year-olds to 58 percent among those 55 and over.|misread",
              "email was the most preferred method among every age group, though its share changed little with age.|misread",
              "chat preference fell with age, from 58 percent of 18-34 year-olds to 11 percent of those 55 and over, while phone rose.",
              "preference for phone support decreased with age, from 61 percent among 18-34 year-olds to 12 percent among those 55 and over.|misread"],
        key="chat preference fell with age, from 58 percent of 18-34 year-olds to 11 percent of those 55 and over, while phone rose."),
    "EX-RW-IAI3-0020": dict(
        opts=["seedlings grown with fertilizer Y were taller than those grown with fertilizer X at every week.|misread",
              "the seedlings under both fertilizers had identical heights in week 3, at about 7 centimeters.|misread",
              "fertilizer X seedlings began nearly level with fertilizer Y seedlings but reached 11.2 centimeters by week 4, against 8.3.",
              "seedlings under fertilizer X grew faster in week 1 than in week 4, adding more height early on.|misread"],
        key="fertilizer X seedlings began nearly level with fertilizer Y seedlings but reached 11.2 centimeters by week 4, against 8.3."),
    "EX-RW-IAI3-0021": dict(
        opts=["nests increased after the ordinance, and the share disoriented by light also increased, from 12 to 56.|misread",
              "the number of nests decreased after the ordinance while the share disoriented by light fell.|misread",
              "after the ordinance nests increased and the share disoriented by light fell from 40 percent to about 6 percent.",
              "in 2023, about 12 percent of the nests on the beach were disoriented by artificial light.|misread"],
        key="after the ordinance nests increased and the share disoriented by light fell from 40 percent to about 6 percent."),
}
