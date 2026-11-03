"""Public-domain passages used in Reading and Writing items.

The passage or quotation text is public domain (published before 1930 by authors who died more than 80 years ago,
so it is free in the US and in life-plus-70 countries). Our claims, stems, options that are not quotations, and
explanations are original Examutor writing. The source id is recorded in content/sat/blueprint/source_register.json.
Every excerpt was checked word for word against the Project Gutenberg text when the item was written.
"""
from __future__ import annotations

SOURCE_ID = "public-domain-literature"

WORKS = {
    "persuasion": ("Jane Austen", "Persuasion", 1817, "https://www.gutenberg.org/ebooks/105"),
    "emma": ("Jane Austen", "Emma", 1815, "https://www.gutenberg.org/ebooks/158"),
    "sense": ("Jane Austen", "Sense and Sensibility", 1811, "https://www.gutenberg.org/ebooks/161"),
    "moby": ("Herman Melville", "Moby-Dick", 1851, "https://www.gutenberg.org/ebooks/2701"),
    "brown": ("G. K. Chesterton", "The Wisdom of Father Brown", 1914, "https://www.gutenberg.org/ebooks/223"),
    "thursday": ("G. K. Chesterton", "The Man Who Was Thursday", 1908, "https://www.gutenberg.org/ebooks/1695"),
    "ball": ("G. K. Chesterton", "The Ball and the Cross", 1909, "https://www.gutenberg.org/ebooks/5265"),
}

# US presidential inaugural addresses: US government works (17 U.S.C. 105), all from 1925 or earlier.
SPEECH_SOURCE_ID = "public-domain-us-addresses"
SPEECHES = {
    "garfield": ("James A. Garfield", "Inaugural Address", 1881),
    "cleveland": ("Grover Cleveland", "First Inaugural Address", 1885),
    "taft": ("William Howard Taft", "Inaugural Address", 1909),
    "wilson": ("Woodrow Wilson", "First Inaugural Address", 1913),
    "coolidge": ("Calvin Coolidge", "Inaugural Address", 1925),
}
for _k, (_a, _t, _y) in SPEECHES.items():
    WORKS[_k] = (_a, _t, _y, "https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/packages/corpora/inaugural.zip")

# Death years, so the public-domain check is recorded on every item (same shape as rw_open_pd.py).
AUTHOR_DIED = {"Jane Austen": 1817, "Herman Melville": 1891, "G. K. Chesterton": 1936, "James A. Garfield": 1881,
               "Grover Cleveland": 1908, "William Howard Taft": 1930, "Woodrow Wilson": 1924, "Calvin Coolidge": 1933}


def mark_public_domain(item: dict, work_key: str) -> dict:
    author, title, year, url = WORKS[work_key]
    speech = work_key in SPEECHES
    item["provenance"] = "licensed_open"
    item["license_source"] = SPEECH_SOURCE_ID if speech else SOURCE_ID
    item["source_text"] = {
        "author": author, "author_died": AUTHOR_DIED[author], "title": title, "first_published": year,
        "edition": "NLTK inaugural corpus" if speech else "Project Gutenberg etext", "url": url, "excerpt": "verbatim",
    }
    why = "a US government work given in 1925 or earlier, public domain" if speech else "public domain"
    item["copyright_declaration"] = (
        f"Quoted text: {author}, {title} ({year}), {why} ({url}). "
        "Claim, stem, other options and explanation are original Examutor writing. Not copied from any College Board item."
    )
    return item
