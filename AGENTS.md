# Notes for coding agents

- Test: `python3 -m unittest discover -s tests -t .` (no network, no dependencies).
- Everything in `corpus/` is generated. Edit `pdf_text_torture/cases.py`, then run `python3 -m pdf_text_torture generate corpus`. A test fails if they differ.
- Output must stay byte-for-byte reproducible: no dates, random IDs or compression.
- Standard library only, Python 3.10 or newer.

| File | Role |
|---|---|
| `pdf.py` | PDF writer |
| `fonts.py` | builds TrueType fonts, ToUnicode maps and font dictionaries |
| `cases.py` | the cases and their expected text |
| `corpus.py` | writes and loads PDF + JSON pairs |
| `compare.py` | normalization, verdicts, symptoms |
| `runner.py` | runs the extractor command |
| `check.py` | structural self-check |

- `expected` is always in logical order. Glyphs are painted in visual order. Do not "fix" one to match the other; `TrapsAreArmedTest` protects this.
- Never edit expected text because an extractor disagrees with it. Find a reference first.
- Never add extractor results to the README that you did not produce by running that version.
