"""Study-design items for MATH-PSD-07: each entry carries its own explanation and a reason for every wrong option.

Entries are (stem, key, [(wrong option, reason)], explanation). {n} and {pop} are filled in by the template.
Options are written to be about the same length as the key, so length gives nothing away (audit S6-01, S6-09).
"""
from __future__ import annotations

G = "Generalizes to a larger group than the study can speak for."
C = "Claims a cause that the design cannot show."
D = "Denies a conclusion that the design does support."
N = "Limits the conclusion to fewer people than the design covers."
R = "Treats a self-selected or non-random sample as representative."
M = "Claims more than the data can show."
W = "Reverses or ignores what the study found."
DF = "Uses a group that is likely to differ from the whole population."
S = "Relies on respondents who chose themselves, so the sample is not random."

REASONS = (G, C, D, N, R, M, W, DF, S)

DESIGNS = [
    ("{n} students were selected at random from all {pop} students at a school and surveyed about lunch.",
     "The results can reasonably be generalized to all {pop} students at the school",
     [("The results can likely be generalized to all students in the country, not only this school", G),
      ("The results probably show that the cafeteria menu causes the students' lunch preferences", C),
      ("The results likely apply only to the {n} students who were surveyed and to no one else", N)],
     "The {n} students were chosen at random from all {pop} students at the school, so the results can be generalized to those {pop} students and no further. "
     "Nothing was assigned to anyone, so no cause can be shown."),
    ("A website invited visitors to take a poll about online privacy, and {n} visitors chose to respond.",
     "The results may not represent all internet users because respondents chose themselves",
     [("The results likely represent all internet users, since a large number of {n} visitors responded", R),
      ("The results likely show that most internet users care deeply about their online privacy", M),
      ("The sample is probably random because anyone who visited the website could respond to it", R)],
     "Visitors chose whether to respond, so the sample is self-selected and may differ from internet users as a whole. A large number of responses does not fix that."),
    ("{n} volunteers with trouble sleeping were randomly assigned to follow a new bedtime routine or to keep their usual routine. The routine group reported better sleep.",
     "The routine likely caused better sleep among volunteers like these",
     [("The routine likely improves sleep for all adults everywhere, including those who did not volunteer", G),
      ("Random assignment cannot support any conclusion about cause, so the better sleep may be a coincidence", D),
      ("The result likely applies to people who already sleep well, who were not part of the study at all", G)],
     "The volunteers were randomly assigned to the new routine or the usual one, so the difference in sleep can be credited to the routine. "
     "They were volunteers rather than a random sample, so the conclusion holds only for people like them."),
    ("A study of {n} adults found that those who drank more coffee also reported more headaches. Participants were not assigned to any treatment.",
     "The study shows an association but cannot show that coffee causes headaches",
     [("The study likely shows that drinking more coffee causes people to have more headaches", C),
      ("The study likely shows that having more headaches causes people to drink more coffee", C),
      ("The study shows that coffee drinking and headaches are unrelated in the adults studied", D)],
     "No one was assigned to drink coffee, so this is an observational study. The data show an association between coffee and headaches, "
     "but they cannot tell whether coffee causes headaches, headaches change coffee habits, or something else explains both."),
]

SCOPE = [
    ("A researcher selected {n} members at random from the membership list of a city's running clubs and asked how many hours they sleep each night.",
     "The results can be generalized to members of the city's running clubs",
     [("The results can be generalized to all adults in the city, including those who do not run", G),
      ("The results show that running regularly causes people to sleep more hours each night", C),
      ("The results apply only to the {n} members who were asked, and not to other club members", N)],
     "The {n} members were chosen at random from the clubs' membership list, so the results generalize to the members of those clubs. "
     "They do not reach all adults in the city, and no one was assigned to run, so no cause is shown."),
    ("{n} volunteers who answered an advertisement were randomly assigned to drink either green tea or water each morning for a month. The tea group reported fewer afternoon headaches.",
     "Green tea likely reduces afternoon headaches for people like the volunteers",
     [("Green tea likely reduces afternoon headaches for all adults, including those who did not volunteer", G),
      ("The study cannot support any conclusion about whether green tea affects afternoon headaches", D),
      ("Water likely causes afternoon headaches for people like the volunteers who drank it each day", W)],
     "The volunteers were randomly assigned to green tea or water, so the difference in headaches can be credited to the tea. "
     "They answered an advertisement rather than being chosen at random, so the conclusion holds only for people like them."),
    ("A website asked visitors to rate a new film, and {n} visitors chose to respond. The average rating was 8.1 out of 10.",
     "The average may not reflect the opinion of all viewers, because respondents chose to take part",
     [("The average reflects the opinion of all viewers, because a large number of {n} responses came in", R),
      ("The film is likely rated 8.1 out of 10 by most professional critics as well as by viewers", M),
      ("The average would be the same for any other group of {n} viewers who rated the film", M)],
     "Visitors chose whether to rate the film, so the group is self-selected and may like it more or less than viewers as a whole. "
     "A large number of responses does not remove that bias."),
    ("A school selected {n} of its students at random. Each was randomly assigned to study with music or in silence, and the silent group scored higher on a quiz.",
     "Studying in silence likely causes higher quiz scores for students at this school",
     [("Studying in silence likely causes higher quiz scores for all students in the whole country", G),
      ("The study shows only an association between silence and quiz scores, not a cause", D),
      ("Music likely improves quiz scores for students at this school, because it keeps them focused", W)],
     "The students were selected at random and then randomly assigned to music or silence, so the higher scores in the silent group can be credited to silence "
     "and generalized to this school's students, but not beyond the school."),
    ("A study followed {n} adults for ten years and found that those who gardened regularly had lower blood pressure. No one was assigned to garden.",
     "There is an association between gardening and lower blood pressure in the adults studied",
     [("Gardening regularly causes lower blood pressure in the adults who took part in the study", C),
      ("Lower blood pressure causes adults to take up gardening and to keep it up for years", C),
      ("Gardening and blood pressure are unrelated among the adults who took part in the study", D)],
     "No one was assigned to garden, so this is an observational study. The data show that gardeners had lower blood pressure, an association, "
     "but they cannot show that gardening is the cause, since gardeners and non-gardeners may differ in other ways."),
    ("A store manager surveyed the first {n} customers who entered on a Saturday morning about their favorite products.",
     "The results may not represent all of the store's customers, because the sample was not random",
     [("The results represent all of the store's customers, because any customer could have come on that Saturday", R),
      ("The results show which products all shoppers in the region prefer, not just this store's customers", G),
      ("The results show that Saturday shoppers buy more products than customers do on any other day", M)],
     "The first {n} customers on one Saturday morning are not a random sample of all customers, so they may differ from shoppers at other times. "
     "The results cannot be generalized to the store's customers, let alone to the region."),
    ("A farmer split a field into {n} plots and randomly chose half of them to receive a new fertilizer. The fertilized plots produced more corn.",
     "The fertilizer likely caused the higher yield in plots like these",
     [("The fertilizer likely raises corn yields on every farm in the world, whatever the soil", G),
      ("The higher yield shows only an association with the fertilizer, not that it caused the yield", D),
      ("The unfertilized plots likely had poorer soil to begin with, which explains the lower yield", W)],
     "Half of the plots were chosen at random to get the fertilizer, so differences in soil are expected to balance out and the higher yield can be credited to the fertilizer. "
     "The plots are not a random sample of all farms, so the conclusion is limited to plots like these."),
    ("A city mailed a survey to {n} randomly selected households, and about one in five households returned it. Most of the returned surveys favored a new park.",
     "The results may be biased, because the households that responded may differ from those that did not",
     [("The results represent the whole city, because the households were selected at random from the city", R),
      ("Most households in the city favor the new park, because most of the returned surveys supported it", M),
      ("The low response rate shows that most households oppose the park, since few returned the survey", M)],
     "Only about one in five households replied, and those that did may feel differently from those that did not. "
     "Random selection at the start does not protect against this, so the results cannot be taken to represent the whole city."),
]

BEST_METHOD = [
    ("the average number of hours that students at a large university work at paid jobs",
     "Select students at random from a list of all students at the university",
     [("Ask the students who happen to visit the university's career office this month", DF),
      ("Post an online survey and use every response that students choose to send back", S),
      ("Ask all of the students who are sitting in one large economics lecture hall", DF)],
     "Choosing students at random from a complete list gives every student the same chance of being included, so the sample should resemble all students. "
     "Visitors to the career office and the students in one lecture each form a group that may work more or fewer hours than students overall, "
     "and an online survey lets students choose themselves."),
    ("the percent of a town's residents who support a new bus route",
     "Select residents at random from a list of all addresses in the town",
     [("Ask the people who are waiting at the town's busiest bus stop on a weekday morning", DF),
      ("Ask the members of the town's cycling club at one of their weekly meetings", DF),
      ("Invite residents to call a phone line and leave their opinion on the new route", S)],
     "A random choice from a list of all addresses gives every resident a chance to be included. People at a bus stop or in a cycling club are likely to feel differently "
     "about a bus route than other residents, and callers have chosen themselves."),
    ("the average time that a library's visitors spend in the building",
     "Select visitors at random, at different times of day and on different days of the week",
     [("Time every visitor who arrives during the first hour of opening on a Monday", DF),
      ("Ask the library staff to estimate how long visitors usually stay in the building", DF),
      ("Ask the visitors who attend the library's evening book club on Thursdays", DF)],
     "Selecting visitors at random across different times and days covers the whole range of visits. Early Monday visitors, book club members and the staff's guesses "
     "all describe only part of the visits, so they are likely to differ from the average."),
    ("the percent of a company's employees who would use an on-site gym",
     "Select employees at random from the company's complete list of all of its staff",
     [("Ask the employees who already exercise in the park near the office at lunchtime", DF),
      ("Ask the employees who work on one floor of the company's main office building", DF),
      ("Send an email to everyone and use only the replies that come back from staff", S)],
     "A random choice from the full staff list gives every employee a chance to be included. Employees who already exercise are more likely to want a gym, "
     "one floor may differ from the rest, and people who reply to an email have chosen themselves."),
]

EASY_SCOPE = [
    ("A reporter asked {n} customers who were leaving one coffee shop in the morning whether they liked the new menu.",
     "The results may not represent all of the shop's customers, because the sample was not random",
     [("The results represent all coffee drinkers in the country, not only the customers of this shop", G),
      ("The results show that the new menu is the best menu of any coffee shop in the city", M),
      ("The results apply only to customers who visit the shop in the afternoon, not in the morning", N)],
     "The reporter asked only customers leaving one shop in the morning, which is not a random sample, so their answers may differ from those of the shop's other customers."),
    ("{n} students were chosen at random from a school's full roster and asked how long they spend on homework each night.",
     "The results can be generalized to all of the students at the school that was sampled",
     [("The results can be generalized to all students in the country, not only this one school", G),
      ("The results show that spending more time on homework causes students to have lower grades", C),
      ("The results apply only to the {n} students who were asked, and not to the rest of the school", N)],
     "The {n} students were chosen at random from the full roster, so the results can be generalized to the students at that school. "
     "The sample does not cover other schools, and nothing here links homework to grades."),
    ("An online store emailed a survey to every customer, and the {n} customers who replied gave an average rating of 4.7 out of 5.",
     "The average rating may not reflect all customers, because only some chose to reply",
     [("The average rating reflects all customers, because the survey was emailed to every customer", R),
      ("The store's products are rated 4.7 out of 5 by the customers of every online store", M),
      ("The average rating would be the same for any other group of {n} customers who replied", M)],
     "The survey went to everyone, but only {n} customers replied. People who choose to reply may feel differently from those who do not, so the average may not reflect all customers."),
    ("A coach randomly assigned {n} players to practice with a new warm-up routine or the usual one. The new routine group had fewer injuries over the season.",
     "The new warm-up routine likely reduced injuries for players like those in the study",
     [("The new routine likely reduces injuries for all athletes in every sport, at every level", G),
      ("The study shows only an association between the routine and injuries, not that it caused them", D),
      ("The usual routine likely causes more injuries for all players, in every season of play", W)],
     "Players were randomly assigned to the new routine or the usual one, so the lower injury count in the new routine group can be credited to the routine. "
     "They were not sampled from all athletes, so the conclusion holds only for players like these."),
    ("{n} randomly selected voters in a county were asked whether they support a new library. The results were used to estimate support among all voters in the county.",
     "The estimate is reasonable for the county's voters, because the sample was selected at random",
     [("The estimate is reasonable for voters in every county in the state, not only this county", G),
      ("The estimate shows that the new library will be built, because most voters support it", M),
      ("The estimate applies only to the {n} voters who were asked, and not to the rest of the county", N)],
     "The {n} voters were selected at random from the county, so their answers can be used to estimate support among all of the county's voters. "
     "The estimate says nothing about other counties, and support alone does not mean the library will be built."),
    ("A gym posted a sign asking members to rate the showers, and {n} members who happened to see the sign wrote a rating.",
     "The ratings may not represent all members, because respondents chose to take part",
     [("The ratings represent all members, because the sign was posted where everyone could see it", R),
      ("The ratings show that members of gyms everywhere dislike the showers at their own gyms", G),
      ("The ratings would be the same for any other group of {n} members who were asked", M)],
     "Only members who happened to see the sign and chose to write a rating are included, so the sample is self-selected and may not match the views of all members."),
]
