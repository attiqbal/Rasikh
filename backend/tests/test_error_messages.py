"""Every message the server can show a person has an Arabic version.

The server raises errors in English; the web app shows them in the reader's language from
web/messages/server-errors.ar.json (web/lib/server-errors.ts). This reads the messages out of the
code, so a new one without Arabic fails here and not in front of a parent.
"""

import ast
import json
import re
from collections.abc import Iterator
from pathlib import Path

ROOT = Path(__file__).parents[2]
APP = ROOT / "backend" / "app"
AR: dict[str, str] = json.loads(
    (ROOT / "web" / "messages" / "server-errors.ar.json").read_text(encoding="utf-8"))
# Errors a request can end in with their own words. Everything else is shown as a plain sentence
# for its status (404, 403, ...), or never leaves the server.
SHOWN = {"Refused", "Invalid", "InvalidInput", "HTTPException", "BadRequest", "Conflict",
         "WindowRefused", "CalendarError", "ChangeRefused", "PasswordPolicyError", "BadAnswer",
         "PdfRefused", "AudioRefused", "FileError", "ScoringRefused", "RosterError",
         "PermitError", "Clash", "LinkError", "MeetingError", "SpeechRefused",
         "NotifyRefused", "BadInput", "RubricError", "EraseError", "SsoError"}
# Written for whoever runs the server or loads content, never shown in a page.
OPERATORS = {
    "Webhook not configured", "Bad signature", "Unknown feature: {0}",
    "purpose must look like 'b3.submission'", "retention_days must be at least 1",
}
# The file importer and the feedback module have no page that shows these.
NO_PAGE = ("modules/feedback/",)


def _text(node: ast.expr, names: dict[str, ast.expr]) -> str | None:
    """The text of a string, an f-string (gaps as {0}, {1}), a sum of them or a constant's name."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.Name) and node.id in names:
        return _text(names[node.id], {})
    if isinstance(node, ast.JoinedStr):
        out, n = "", 0
        for v in node.values:
            if isinstance(v, ast.Constant):
                out += str(v.value)
            else:
                out, n = out + f"{{{n}}}", n + 1
        return out
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        a, b = _text(node.left, names), _text(node.right, names)
        return a + b if a and b else None
    return None


def _messages() -> Iterator[tuple[str, str]]:
    for path in sorted(APP.rglob("*.py")):
        where = path.relative_to(APP).as_posix()
        if where.startswith(NO_PAGE):
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        names = {t.id: a.value for a in tree.body if isinstance(a, ast.Assign)
                 for t in a.targets if isinstance(t, ast.Name)}
        for node in ast.walk(tree):
            if not (isinstance(node, ast.Raise) and isinstance(node.exc, ast.Call)):
                continue
            fn = node.exc.func
            name = fn.id if isinstance(fn, ast.Name) else getattr(fn, "attr", "")
            if name not in SHOWN:
                continue
            for arg in [*node.exc.args,
                        *(k.value for k in node.exc.keywords if k.arg in ("detail", "message"))]:
                if isinstance(arg, ast.Dict):
                    texts = [_text(v, names) for k, v in zip(arg.keys, arg.values, strict=True)
                             if k is not None and _text(k, names) == "message"]
                else:
                    texts = [_text(arg, names)]
                for t in texts:
                    # One word is a code the screens translate, not a sentence.
                    if (t and " " in t and t.lower() != "not found"
                            and not re.match(r"[a-z]+_[a-z_]+:", t)):
                        yield t, f"{where}:{node.lineno}"


def test_every_error_message_has_arabic() -> None:
    missing = {t: at for t, at in _messages() if t not in AR and t not in OPERATORS}
    assert missing == {}, "add these to web/messages/server-errors.ar.json"


def test_the_arabic_is_arabic_and_fills_only_what_the_english_gives() -> None:
    for en, ar in AR.items():
        assert re.search(r"[\u0600-\u06ff]", ar), en
        assert set(re.findall(r"\{\d\}", ar)) <= set(re.findall(r"\{\d\}", en)), en
