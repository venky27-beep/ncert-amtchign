"""Join parsed question/solution regions and emit Question + Solution .mmd."""
from __future__ import annotations

import os
import re
from dataclasses import dataclass

from . import parser as P

SECTION_TITLES = {
    "mcq": "Multiple Choice Questions",
    "single_opt": "Single Option Correct",
    "multi_opt": "More Than One Option Correct",
    "assertion": "Assertion & Reason",
    "fill": "Fill in the Blanks",
    "truefalse": "True / False",
    "match": "Match the Following",
    "multimatch": "Multiple Matching Questions",
    "passage": "Passage Based Questions",
    "vsa": "Very Short Answer Questions",
    "sa": "Short Answer Questions",
    "la": "Long Answer Questions",
    "reasoning": "Reasoning Based Questions",
    "hots": "HOTS Questions",
    "casemcq": "Case Study Based MCQs",
    "textbook_q": "Text-Book Questions",
    "textbook_ex": "Text-Book Exercise",
    "exemplar": "Exemplar Questions",
    "integer": "Integer / Numeric Type Questions",
}

# Objective sections whose solution numbering is corrupted in the source
# (answers bleed across blocks). Emit these as question-only to guarantee no
# wrong solution is ever attached.
NO_SOLUTION = {"assertion", "fill", "truefalse", "match", "multimatch"}

# Files with no bulk "SOLUTIONS" header: index where the solution region begins.
SPLIT_OVERRIDE = {
    "foundation_ch03_c10_pair_of_linear_equations_in_two_variables.mmd": 1331,
}

IMG_RE = re.compile(r"!\[[^\]]*\]\([^)]*\)")
OPTKEY_RE = re.compile(r"^\s*\(([a-dA-D])\)\s*")
ENUM_RE = re.compile(r"^\s*\d{1,3}\.\s*")


@dataclass
class Stats:
    questions: int = 0
    doublets: int = 0
    singlets: int = 0


def _clean_item(lines: list[str]) -> str:
    """Strip the leading ``N.`` enumerator, remove image tags, trim blanks."""
    if not lines:
        return ""
    body = [ENUM_RE.sub("", lines[0])] + lines[1:]
    text = IMG_RE.sub("", "\n".join(body))
    out = [ln.rstrip() for ln in text.split("\n")]
    while out and not out[-1].strip():
        out.pop()
    while out and not out[0].strip():
        out.pop(0)
    return "\n".join(out).strip()


def _strip_optkey(text: str) -> str:
    """Remove a leading ``(a)``/``(b)`` answer key from a solution."""
    return OPTKEY_RE.sub("", text, count=1).strip()


def _align(q_instances, s_instances):
    """Pair each question instance with the k-th solution instance of same name."""
    by_name: dict[str, list] = {}
    for inst in s_instances:
        by_name.setdefault(inst.name, []).append(inst)
    counters: dict[str, int] = {}
    pairs = []
    for q in q_instances:
        k = counters.get(q.name, 0)
        counters[q.name] = k + 1
        lst = by_name.get(q.name, [])
        pairs.append((q, lst[k] if k < len(lst) else None))
    return pairs


def extract(path: str):
    """Return ``(text, Stats)`` or ``(None, None)`` if no solution region found."""
    lines = P.load(path)
    base = os.path.basename(path)
    split = SPLIT_OVERRIDE.get(base, P.find_solutions_split(lines))
    if split is None:
        return None, None

    q = P.parse_region(lines, 0, split)
    s = P.parse_region(lines, split, len(lines))
    pairs = _align(q, s)

    out: list[str] = [
        f"% Extracted Question + Solution pairs from {base}",
        "% (Answer option-keys excluded; decorative image addresses stripped)",
        "",
    ]
    st = Stats()
    for q_inst, s_inst in pairs:
        if not q_inst.order:
            continue
        title = SECTION_TITLES.get(q_inst.name, q_inst.name)
        out.append(f"\\section*{{{title}}}\n")
        allow = q_inst.name not in NO_SOLUTION
        for num in q_inst.order:
            qtext = _clean_item(q_inst.items[num])
            if not qtext:
                continue
            st.questions += 1
            sol = None
            if allow and s_inst and num in s_inst.items:
                sol = _strip_optkey(_clean_item(s_inst.items[num]))
            out.append(f"**Q{num}.** {qtext}\n")
            if sol:
                out.append(f"**Solution.** {sol}\n")
                st.doublets += 1
            else:
                st.singlets += 1
            out.append("")
        out.append("")
    return "\n".join(out), st
