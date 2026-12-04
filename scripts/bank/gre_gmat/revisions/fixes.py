"""Ambiguity fixes (F13) as field patches: {question_id: (note, fields or a function of the item returning fields)}."""
import copy


def _set(table_row: str, col: int, value: str):
    def fn(it: dict) -> dict:
        t = copy.deepcopy(it["table"])
        for row in t[1:]:
            if row[0] == table_row:
                row[col] = value
        return {"table": t}
    return fn


def _stem(old: str, new: str):
    def fn(it: dict) -> dict:
        assert old in it["stem"], it["question_id"]
        return {"stem": it["stem"].replace(old, new)}
    return fn


FIELD_PATCHES = {f"GM-QR-05-S0{n}": ("wording: 'only one of them may be picked' could be read as 'exactly one'; now says the editor will not pick both",
                                    _stem("and only one of them may be picked", "and the editor will not pick both of them"))
                 for n in range(37, 43)}
FIELD_PATCHES["GM-DI-02-G007"] = ("two products shared the highest price, so 'the product with the highest price' was arguable; the mixer's price is now 87 (every statement keeps its answer)",
                                  _set("Mixer", 1, "87"))
FIELD_PATCHES["GM-DI-02-D012"] = ("two products tied on units sold; the grill now sold 79 units (every statement keeps its answer)",
                                  _set("Grill", 2, "79"))
FIELD_PATCHES["GM-DI-04-U002"] = ("two values of q satisfy the equations (10 and 40); the stem now says the price rise was under 50 percent, which leaves one",
                                  lambda it: {
                                      "stem": it["stem"].replace("The value of p was exactly twice the value of q.",
                                                                  "The value of p was exactly twice the value of q, and the price rise was less than 50 percent."),
                                      "explanation": it["explanation"].replace("q = 40 would need p = 80, which is not offered, so p = 20 and q = 10",
                                                                              "q = 40 would need p = 80, which breaks the condition that the rise was under 50 percent, so p = 20 and q = 10")})

# F11: the two items the audit read and found tagged too hard (a plain assumption tagged 6, a plain weaken tagged 5).
# Only these are moved; the rest of the bands wait for response data or a second blind solver.
DIFFICULTY = {"GM-VR-03-W009": 4, "GM-VR-04-W022": 4}
