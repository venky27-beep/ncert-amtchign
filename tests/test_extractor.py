"""Unit tests with synthetic .mmd fixtures (no copyrighted content)."""
import os
import tempfile

from foundation_qa_extractor import extract
from foundation_qa_extractor import parser as P


SAMPLE = r"""\section*{Some Concept}
Lesson text that should be ignored.

\section*{Exercise 1}

\section*{Multiple Choice Questions}
1. What is 2 + 2?
(a) 3
(b) 4
(c) 5
(d) 6
2. What is the capital symbol?
(a) X
(b) Y

\section*{Fill in the Blanks}
\section*{DIRECTIONS : fill the blank.}
1. Water is made of H and ____.
2. The sky is ____.

\section*{Very Short Answer Questions}
1. Define a set.
2. State one law.
![](./images/decorative.jpg)

\section*{SOLUTIONS (Brief Explanations of Selected Questions)}

\section*{Multiple Choice Questions}
1. (b) Because two plus two equals four.
2. (a) X is the symbol.

\section*{Fill in the Blanks}
2. blue

\section*{Very Short Answer Questions}
1. A set is a collection of distinct objects.
2. Newton's first law.
"""


def _write(tmp, text):
    p = os.path.join(tmp, "sample.mmd")
    with open(p, "w", encoding="utf-8") as fh:
        fh.write(text)
    return p


def test_split_detected():
    lines = SAMPLE.split("\n")
    assert P.find_solutions_split(lines) is not None


def test_extract_counts_and_pairing():
    with tempfile.TemporaryDirectory() as tmp:
        path = _write(tmp, SAMPLE)
        text, stats = extract(path)

    # 6 questions total: 2 MCQ + 2 Fill + 2 VSA
    assert stats.questions == 6
    # MCQ1, MCQ2, VSA1, VSA2 have solutions = 4 doublets (Fill is NO_SOLUTION)
    assert stats.doublets == 4
    assert stats.singlets == 2

    # option key stripped from MCQ solution
    assert "**Solution.** Because two plus two equals four." in text
    assert "**Solution.** (b)" not in text

    # Fill emitted question-only (no solution) despite a source answer existing
    assert "Water is made of H and ____." in text
    assert "**Solution.** blue" not in text

    # decorative image removed
    assert "![]" not in text

    # verbatim question text, enumerator stripped
    assert "**Q1.** Define a set." in text


def test_directions_does_not_reset_section():
    """The DIRECTIONS sub-header must not drop the Fill items."""
    with tempfile.TemporaryDirectory() as tmp:
        path = _write(tmp, SAMPLE)
        text, _ = extract(path)
    assert "The sky is ____." in text
