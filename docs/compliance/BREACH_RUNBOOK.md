# Personal data breach runbook (72 hours)

PDPPL Art. 13: the processor tells the controller at once. Art. 14 and NCSA's breach
notification guideline: the controller notifies NCSA without delay and within 72 hours of
becoming aware where the breach could cause damage, and the people affected within 72 hours
where serious damage is likely. For pupils' data the school is the controller; Rasikh runs this
runbook as processor and does the work for the school.

The register is `privacy_breaches` (API: `/api/v1/privacy/breaches`, Rasikh staff only). The
nightly job reports `breaches_needing_action` once a breach is 48 hours old and still lacks an
assessment, the schools' notice, or (where serious harm is likely) the NCSA and family notices.

## Hour 0-4: contain and record
1. Whoever notices it tells the on-call engineer and the data protection lead at once.
2. Contain: revoke keys or sessions, disable the affected feature, block the route.
3. Open a register entry (`POST /privacy/breaches`) with discovery time, plain summary (no
   names), data categories, affected schools, severity. The 72-hour clock starts at discovery.

## Hour 4-24: assess and tell the schools
4. Assess: what data, how many people, children involved, who got it, can it be recovered, is
   serious harm likely. Record the decision and why (`/assess`). Children's data counts towards
   "serious harm likely" unless clearly contained.
5. Tell every affected school (controller) without delay, within 24 hours at most
   (`/step controllers_told`), using template A.

## Hour 24-72: notify
6. Where damage is possible, the school (with Rasikh's help) notifies NCSA through its breach
   notification channel with template B; record the reference (`/step ncsa_notified`).
7. Where serious harm is likely, notify parents (and staff affected) with template C in Arabic
   and English (`/step people_notified`).
8. If facts are incomplete, notify with what is known and follow up; do not wait past 72 hours.

## After
9. Mark contained, then closed with lessons learned (`/step contained`, `/step closed`; closing
   needs an assessment). Keep the entry 5 years. Review the DPIA if a measure failed.

## Templates

### A. To the school (English)
Subject: Personal data incident affecting [school] in Rasikh. On [date and time] we found
[what happened]. It affects [categories] of about [number] people. We have [containment]. Our
assessment so far: [serious harm likely / unlikely, why]. Next: [steps]. Contact: [name, phone].

### A. إلى المدرسة (العربية)
الموضوع: حادثة تخص البيانات الشخصية لـ[اسم المدرسة] في راسخ. في [التاريخ والوقت] اكتشفنا
[ما حدث]. تشمل [فئات البيانات] لنحو [العدد] شخصًا. قمنا بـ[إجراءات الاحتواء]. تقديرنا حتى الآن:
[احتمال ضرر جسيم أو عدمه، والسبب]. الخطوات التالية: [الخطوات]. للتواصل: [الاسم، الهاتف].

### B. To NCSA (English; the school submits)
Controller: [school, CR number]. Processor: [Rasikh operator]. Discovered: [time]. Nature of the
breach: [description]. Categories and approximate number of individuals and records: [..].
Special-nature data involved: [children's data]. Likely consequences: [..]. Measures taken and
proposed: [..]. Contact: [data protection lead]. Notified individuals: [yes, when / planned].

### C. To parents (Arabic, then English)
نود إبلاغكم بأن حادثة وقعت في [التاريخ] أثّرت على بعض بيانات طفلكم في منصة راسخ: [البيانات].
قمنا فورًا بـ[الإجراءات]. ننصحكم بـ[ما يمكنهم فعله]. نعتذر عن ذلك. للاستفسار: [جهة التواصل].

We are writing to tell you that on [date] an incident affected some of your child's data in
Rasikh: [data]. We immediately [actions]. We suggest you [what they can do]. We are sorry. For
questions: [contact].
