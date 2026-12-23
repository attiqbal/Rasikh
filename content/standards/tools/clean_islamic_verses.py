"""Take unreadable verse text out of the Islamic education standards.

The ministry's PDF prints Quran verses in a special font, so a text copy holds runs of Latin
letters and signs ("M8 7 6 5L") where the verse should be. A verse is never rebuilt or guessed:
each run becomes ﴿…﴾, and the surah and verse numbers beside it say where to read it. Brackets
the copy turned round are put right too. Safe to run again.

    python3 content/standards/tools/clean_islamic_verses.py content/standards/qa-islamic-moehe-2012.json
"""

import json
import re
import sys
from pathlib import Path

# From the font's opening sign (M) to its closing sign (L), with no Arabic letter between.
VERSE = re.compile(r"\s*M[^\u0600-\u06CF\n]*L\s*")
TURNED = re.compile(r"\)\s*([0-9\u06F0-\u06F9]+(?:\s*-\s*[0-9\u06F0-\u06F9]+)?)\s*(\.?)\s*\(")


def clean(text: str) -> str:
    out = VERSE.sub(" ﴿…﴾ ", text)
    if out == text:
        return text
    out = TURNED.sub(r"(\1)\2", out).replace("منسورة", "من سورة")
    return re.sub(r"  +", " ", out).strip()


def main(path: Path) -> int:
    raw = path.read_text(encoding="utf-8")
    changed = 0
    for old in sorted(set(re.findall(r'"text_ar": ("(?:[^"\\]|\\.)*")', raw)), key=len, reverse=True):
        new = json.dumps(clean(json.loads(old)), ensure_ascii=False)
        if new != old:
            raw = raw.replace(f'"text_ar": {old}', f'"text_ar": {new}')
            changed += 1
    json.loads(raw)
    path.write_text(raw, encoding="utf-8")
    return changed


if __name__ == "__main__":
    print(main(Path(sys.argv[1])), "texts cleaned")
