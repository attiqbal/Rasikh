"""What a mock says about itself, one table per exam: names of the parts, minutes, calculator,
break and the "real exam" notes.

The exam screen used to hold SAT sentences and show them for GRE, GMAT and CFA too. The server
now builds this block from the exam's `test_structure.json`, so each course tells the student
what its own mock does, and `GET /exams/{id}` carries it as `rules`. Display text only: nothing
here changes a clock, a route, a mark or access (invariant 1).
"""

from typing import Any

from app.modules.assessment import forms
from app.modules.curriculum import exams

# Where the real exam gives an on-screen calculator. Examutor's built-in one is a scientific
# study aid; it is not offered where the exam bans calculators (GMAT Quantitative) or names its
# own approved models (CFA: BA II Plus and HP 12C, see the financial calculator page).
CALCULATOR_SECTIONS: dict[str, tuple[str, ...]] = {
    "sat": ("math",),
    "gre": ("quantitative_reasoning",),
    "gmat": ("data_insights",),
}
SECTION_NAMES = {
    "reading_writing": "Reading and Writing", "math": "Math",
    "analytical_writing": "Analytical Writing", "verbal_reasoning": "Verbal Reasoning",
    "quantitative_reasoning": "Quantitative Reasoning", "data_insights": "Data Insights",
    "session_1": "Session 1", "session_2": "Session 2",
}
UNIT = {"sat": "Module", "gre": "Part", "gmat": "Section"}


def calculator_sections(exam: str) -> tuple[str, ...]:
    return CALCULATOR_SECTIONS.get(exam, ())


def has_calculator(exam: str, section: str) -> bool:
    return section in calculator_sections(exam)


def unit_name(exam: str) -> str:
    """What one timed stretch of a section is called: Module (SAT), Part (GRE), Section."""
    spec = forms.structure(exam)
    if forms.is_linear(spec):
        return "Session"
    return UNIT.get(exam, "Module")


def _timing(exam: str, names: dict[str, str]) -> str:
    """One sentence on the minutes, read from the exam's structure."""
    spec = forms.structure(exam)
    if forms.is_linear(spec):
        return "; ".join(f"Session {s['session']} is {s['minutes']} minutes"
                         for s in spec["sessions"])
    out: list[str] = []
    for sec in spec["sections"]:
        mods = forms._modules_of(sec)
        if not mods:
            continue
        name = names.get(sec["section"], sec["section"])
        minutes = [round(m[2] / 60) for m in mods]
        if len(mods) == 1:
            out.append(f"{name} is {minutes[0]} minutes")
        elif len(set(minutes)) == 1:
            out.append(f"{name} {unit_name(exam).lower()}s are {minutes[0]} minutes each")
        else:
            out.append(f"{name} has {len(mods)} {unit_name(exam).lower()}s "
                       f"({' and '.join(str(m) for m in minutes)} minutes)")
    return "; ".join(out)


def _break_text(exam: str, mock: bool, names: dict[str, str]) -> str:
    if exam == "sat":
        return ("There is a 10-minute break between Reading and Writing and Math. "
                + ("In a mock it runs for the full 10 minutes, like the real SAT." if mock
                   else "In practice mode you can end it early."))
    if exam == "gmat":
        return ("There is one optional 10-minute break, after the first or the second section. "
                "Take it, or skip it and keep the offer for after the next section.")
    if exam == "gre":
        return ("This mock has no break between sections. The real GRE gives a 1-minute break "
                "between sections and a 10-minute break after the third section.")
    return ("This mock has no break between sessions. The real exam allows an optional break; "
            "check its current rules before test day.")


def _finish_note(exam: str) -> str:
    short = exams.get(exam).short
    if exam == "sat":
        return ("On the real SAT you cannot end a module before the timer runs out. Examutor "
                "lets you, so you can move faster through practice.")
    return (f"The real {short} may not let you end a timed part early. Examutor does, so you "
            "can move faster through practice.")


def build(exam: str, mode: str) -> dict[str, Any]:
    """The per-exam block the exam screens show."""
    names = SECTION_NAMES
    mock = mode == "mock"
    short = exams.get(exam).short
    calc = calculator_sections(exam)
    calc_names = ", ".join(names.get(s, s) for s in calc)
    if exam == "gmat":
        calc_a = ("On the real GMAT you may use the on-screen calculator in Data Insights only; "
                  "Quantitative and Verbal have none. The button shows only where it is allowed.")
    elif calc:
        calc_a = (f"In {calc_names}, tap the calculator button at the top of the screen. "
                  + ("The Formulas button above each Math question opens the formula list."
                     if exam == "sat" else "It is a study aid: use the rules of the real test "
                     "when you plan for test day."))
    elif exam.startswith("cfa"):
        calc_a = ("The real exam allows two financial calculators: the TI BA II Plus and the "
                  "HP 12C. Examutor does not put a calculator on this screen; bring your own "
                  "model and practise with it.")
    else:
        calc_a = "This test has no on-screen calculator."
    tools_a = ("Mark for review puts a bookmark on the question so you can find it in the "
               "question list. Tap the small button next to a choice to cross it out.")
    if exam == "sat":
        tools_a += (" Select some text and tap Highlight selection to highlight it. The Line "
                    "reader helps you keep your place.")
    else:
        tools_a += (" Examutor also gives you highlighting and a line reader as study aids; "
                    f"the real {short} may not have them.")
    faq = [
        {"topic": "timing", "q": "How does the timer work?",
         "a": ("Our server keeps the time, so the clock keeps running even if you close the page "
               f"or lose connection. {_timing(exam, names)} (longer with extended time). You can "
               "hide the timer, and it comes back for the last 5 minutes. When time runs out, "
               "your saved answers are handed in and the next part starts.")},
        {"topic": "questions", "q": "Can you help me with a question?",
         "a": ("No. Just like on test day, the examiner can't explain, hint at or check any "
               "question. If you are stuck, make your best guess, mark it for review and move "
               "on. There is no penalty for a wrong answer.")},
        {"topic": "calculator", "q": "Where is the calculator?", "a": calc_a},
        {"topic": "tools", "q": "How do I mark, cross out or highlight?", "a": tools_a},
        {"topic": "break", "q": "When is the break?", "a": _break_text(exam, mock, names)},
        {"topic": "connection", "q": "My internet dropped. Are my answers safe?",
         "a": ("Yes. Answers are saved on this device and sent as soon as you are back online. "
               "The clock keeps running while you are offline, and we cannot change it during "
               "your test. Tell us what happened with the form below; a person reads it "
               "afterwards.")},
        {"topic": "unwell", "q": "I don't feel well",
         "a": ("Look after yourself first. The clock keeps running, and we cannot change it "
               "during your test. You can leave the test and take another mock later.")},
    ]
    if exam == "gmat":
        faq.insert(1, {"topic": "navigation", "q": "Can I go back to a question?",
                       "a": ("Not while you work through a section: each answer is final once "
                             "you move on. If time remains after the last question, Question "
                             "Review & Edit lets you change up to 3 answers.")})
    return {
        "exam": short, "unit": unit_name(exam), "calculator_sections": list(calc),
        "finish_note": _finish_note(exam) if mock else None, "faq": faq,
    }
