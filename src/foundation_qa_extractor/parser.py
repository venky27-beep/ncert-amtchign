"""Region/section/item parsing for Foundation .mmd files.

A Foundation file stores its question banks and a mirrored "SOLUTIONS" region
separately, both organised as ``\\section*{...}`` headers containing numbered
items (``1.``, ``2.`` ...). This module splits a file into those two regions and
parses each into section *instances* whose items are keyed by their number.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

SEC_RE = re.compile(r"^\\section\*\{(.*?)\}\s*$")
ITEM_RE = re.compile(r"^(\d{1,3})\.\s")

# Canonical names for every question-bank section we recognise.
SECTION_ALIASES = {
    "multiple choice questions": "mcq",
    "multiple choice questions mcqs": "mcq",
    "mcqs": "mcq",
    "single option correct": "single_opt",
    "more than one correct option": "multi_opt",
    "more than one option correct": "multi_opt",
    "one or more than one option correct": "multi_opt",
    "assertion reason": "assertion",
    "fill in the blanks": "fill",
    "true false": "truefalse",
    "match the following": "match",
    "matching questions": "match",
    "multiple matching questions": "multimatch",
    "multiple matching question": "multimatch",
    "passage based questions": "passage",
    "very short answer questions": "vsa",
    "short answer questions": "sa",
    "long answer questions": "la",
    "reasoning based questions": "reasoning",
    "hots questions": "hots",
    "case study based mcqs": "casemcq",
    "case based mcqs": "casemcq",
    "text book questions": "textbook_q",
    "text book exercise": "textbook_ex",
    "exemplar questions": "exemplar",
    "integer type questions": "integer",
    "integer numeric questions": "integer",
    "integer numerical value type questions": "integer",
}

# Sub-labels that appear *inside* a bank (DIRECTIONS, Column I, Passage intro,
# Exercise dividers ...). They must not terminate the current section, only stop
# trailing prose from gluing onto the previous item.
SOFT_PREFIXES = (
    "directions", "column", "list", "passage", "note", "physics", "master",
    "keep in memory", "learn", "more", "foundation builder", "exercise",
    "biology", "chemistry", "maths", "mathematics",
)


def clean_header(raw: str) -> str:
    """Normalise a raw section header to lowercase alnum words."""
    raw = re.sub(r"\\\\", " ", raw)
    raw = re.sub(r"!\[\]\([^)]*\)", "", raw)
    raw = re.sub(r"\\[a-zA-Z]+", " ", raw)
    raw = re.sub(r"[^A-Za-z0-9&/ ]", " ", raw)
    return re.sub(r"\s+", " ", raw).strip().lower()


def canon(header_clean: str):
    """Map a cleaned header to its canonical bank name, or ``None``."""
    h = header_clean.replace("&", " ").replace("/", " ")
    h = re.sub(r"\s+", " ", h).strip()
    return SECTION_ALIASES.get(h)


def _header_kind(header_clean: str, c):
    if c:
        return "bank"
    for p in SOFT_PREFIXES:
        if header_clean.startswith(p):
            return "soft"
    return "hard"


@dataclass
class SectionInstance:
    name: str
    items: dict = field(default_factory=dict)   # number -> list[str] (raw lines)
    order: list = field(default_factory=list)   # numbers in appearance order
    _last: int | None = None
    _max: int = 0


def load(path: str) -> list[str]:
    with open(path, encoding="utf-8", errors="ignore") as fh:
        return fh.read().split("\n")


def find_solutions_split(lines: list[str]):
    """Return the index of the bulk ``SOLUTIONS`` header, or ``None``."""
    for i, ln in enumerate(lines):
        m = SEC_RE.match(ln)
        if m and clean_header(m.group(1)).startswith("solutions"):
            return i
    return None


def parse_region(lines: list[str], lo: int, hi: int) -> list[SectionInstance]:
    """Parse ``lines[lo:hi]`` into a list of :class:`SectionInstance`."""
    instances: list[SectionInstance] = []
    cur: SectionInstance | None = None
    for i in range(lo, hi):
        ln = lines[i]
        m = SEC_RE.match(ln)
        if m:
            hc = clean_header(m.group(1))
            c = canon(hc)
            kind = _header_kind(hc, c)
            if kind == "bank":
                cur = SectionInstance(name=c)
                instances.append(cur)
            elif kind == "soft":
                if cur is not None:
                    cur._last = None
            else:  # hard reset
                cur = None
            continue
        if cur is None:
            continue
        im = ITEM_RE.match(ln)
        if im:
            num = int(im.group(1))
            # A duplicate or restarting-low number signals a foreign block
            # (e.g. fill-blank answers dumped inside another section). Skip it.
            if num in cur.items or num <= cur._max:
                cur._last = None
                continue
            cur.items[num] = [ln]
            cur.order.append(num)
            cur._max = num
            cur._last = num
        elif cur._last is not None:
            cur.items[cur._last].append(ln)
    return instances
