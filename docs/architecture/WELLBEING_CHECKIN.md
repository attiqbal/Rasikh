# Wellbeing check-in

Three tapped questions (belonging, worry, sleep) and "I would like to talk to someone", so an
adult who knows the pupil can look in on them. Module `app/modules/wellbeing`, migration r0033.

## Off until three people say yes
1. The education authority permits it (`wellbeing.checkin_permitted`, off).
2. The school switches it on (`wellbeing.checkin_enabled`, off).
3. A parent says yes for their own child (`wellbeing.checkin_needs_parent_yes`, on; only the
   authority may turn this off, and a parent's no always counts).

It also needs the school to be allowed to hold the pupil's data at all.

## Who sees answers
The pupil's class teachers and the welfare team (`wellbeing.checkin_teachers_see`; off means the
welfare team only). School leaders, admins, other schools, authorities and parents do not have a
screen for them. A family can still ask for everything held about their child, answers included,
and the pupil is told so before answering. Every staff view is in the family's access log.

Import contracts stop reports, national figures, evidence packs, other systems, early warning, the
learner profile and every AI feature from reading answers.

## The rule (`checkin-v1`)
An answer is 1 (fine), 2 (in between) or 3 (hard). Nothing is added up. The only thing worked out
is why an adult might look in: the pupil asked to talk, or gave the hardest answer to a question.
Lists are in name order, and there are no averages, class totals or trends.

This is not a screening test and says nothing about a pupil's health. A worry about a child's
safety goes through the welfare team's concern queue, and the pupil's page links to asking for help.

## Keeping and deleting
Answers go after `wellbeing.checkin_keep_weeks` (26), at once when a parent withdraws, and with the
pupil. "An adult looked in" keeps who and when, never what was said.
