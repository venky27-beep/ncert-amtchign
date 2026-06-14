# foundation-qa-extractor

Extract clean **Question + Solution** pairs from Foundation textbook `.mmd`
files (Mathpix Markdown), excluding answer option-keys and decorative image
addresses.

These Foundation files store their question banks and a mirrored *solutions*
region separately. This tool reunites them: it parses both regions, aligns them
by section and item number, strips the correct-option key from each solution,
removes image tags, and writes one `*_QA_extracted.mmd` per chapter.

## Install

```bash
pip install -e .
```

(Pure standard library — no runtime dependencies.)

## Usage

```bash
# single file
foundation-qa-extract chapter.mmd -o out/chapter_QA.mmd

# whole directory (writes <stem>_QA_extracted.mmd into ./qa_output)
foundation-qa-extract ./foundation_files -d ./qa_output
```

As a library:

```python
from foundation_qa_extractor import extract

text, stats = extract("foundation_ch01_c10_chemical_reactions_and_equations.mmd")
print(stats.questions, stats.doublets, stats.singlets)
open("out.mmd", "w", encoding="utf-8").write(text)
```

## Output format

```
\section*{Multiple Choice Questions}

**Q1.** Which of the following is a decomposition reaction?
(a) ...
(b) ...

**Solution.** A decomposition reaction is a type of chemical reaction in which ...
```

* **Doublet** — `**Q**` + `**Solution**` (a real solution exists).
* **Singlet** — `**Q**` only (no solution text in the source for that item).

## How it works

1. **Split.** Each file is divided into a *question region* and a *solution
   region* at the bulk `\section*{SOLUTIONS ...}` header. Files that lack that
   header (e.g. the *Pair of Linear Equations* chapter, laid out as
   `[Ex1 Q][Ex3 Q][Ex1 Sol][Ex3 Sol]`) are split via `SPLIT_OVERRIDE` in
   `emitter.py`.
2. **Parse.** Within each region, recognised question-bank headers
   (`Multiple Choice Questions`, `Very Short Answer Questions`, …) open numbered
   item blocks. Sub-labels such as `DIRECTIONS`, `Column I`, `Passage`, and
   `Exercise N` are treated as *soft* headers — they don't break a section.
3. **Align.** The k-th occurrence of a section name in the question region is
   paired with the k-th occurrence in the solution region, then item `N` is
   matched to item `N`.
4. **Emit.** Question text is kept verbatim (only the leading `N.` enumerator
   and image tags are removed); the solution's leading option key `(a)`…`(d)` is
   stripped.

## Integrity guarantees

* A solution is attached **only** when its number exists in *both* the question
  and solution instance — the tool never attaches a wrong solution. Worst case,
  a question is emitted as a singlet.
* Source files dump fill-in-the-blank answers across other blocks, so the
  objective sections — **Assertion-Reason, Fill in the Blanks, True/False,
  Match** — are emitted **question-only** by policy (`NO_SOLUTION` in
  `emitter.py`) to avoid mis-pairing. High-value sections (MCQ, VSA/SA/LA,
  Reasoning, HOTS, Text-Book, Exemplar, Single/Multi-Option, Integer, Passage)
  keep their solutions.
* A duplicate or restarting-low item number is treated as a foreign block and
  skipped, preventing cross-section contamination.

## Tuning

* **Keep figure references** for diagram-dependent questions: relax `IMG_RE`
  handling in `emitter._clean_item`.
* **Add a differently-laid-out file:** add its basename and solution-start line
  index to `SPLIT_OVERRIDE`.
* **Recognise a new section header:** add an alias to `SECTION_ALIASES` in
  `parser.py`.

## Tests

```bash
pip install -e ".[dev]"
pytest
```

## License

MIT — see [LICENSE](LICENSE).
