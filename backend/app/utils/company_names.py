import re
import unicodedata


LEGAL_SUFFIXES = {
    "inc",
    "incorporated",
    "llc",
    "llp",
    "lp",
    "ltd",
    "limited",
    "corp",
    "corporation",
    "plc",
}


def normalize_company_name(name: str | None) -> str:
    if not name:
        return ""

    name = unicodedata.normalize("NFKC", name)
    name = name.casefold().strip()

    name = name.replace("&", " and ")
    name = name.replace(".", "")

    name = re.sub(r"[^\w\s]", " ", name)

    words = name.split()

    while words and words[-1] in LEGAL_SUFFIXES:
        words.pop()

    return " ".join(words)