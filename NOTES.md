# Notes

## Decisions

- **Own fonts, built in code.** ToUnicode, cmap and glyph names have to be controlled exactly, and no third-party font licence enters the repository. The cost is that non-Latin glyphs are placeholder boxes.
- **No compression, dates or file IDs.** Files are reproducible and readable in a text editor.
- **Four verdicts.** `exact`, `compat` (equal after NFKC), `fail` and `error`. Returning U+FB03 when the file says U+FB03 is faithful, so it passes unless `--strict` is given.
- **Whitespace is collapsed before comparing.** Tools disagree harmlessly about line breaks. Reading order and word boundaries are still tested.
- **An unrecoverable case is included.** Printing glyph ids as if they were ASCII is worse than printing nothing, because nobody notices. An OCR fallback that reads the page correctly also passes.
- **Glyph id = ASCII - 29 in the missing-ToUnicode cases**, so that wrong guesses look like plausible text.
- **`rtl-mixed-digits` keeps 250 and PDF apart.** Placed side by side, two different logical orders give the same picture, and the ground truth would be debatable.

## Sources checked

- ISO 32000 section 9.10.2, order of methods for finding Unicode values, read through a [mirror](https://hellowac.github.io/pdf-std-zh-cn/iso32000/c9/s10), not the ISO document itself.
- [Adobe Glyph List specification](https://github.com/adobe-type-tools/agl-specification): glyph names are split at underscores and each part is looked up.
- Lam-alef: ToUnicode in logical order, swapped by extractors, is reported independently in [WeasyPrint #3047](https://github.com/Kozea/WeasyPrint/issues/3047) and [PyMuPDF #5296](https://github.com/pymupdf/PyMuPDF/issues/5296). WeasyPrint's reporter worked around it by storing the text reversed. We keep logical order.

## Validation, 2026-12-25

- qpdf 12.4.4 (through pikepdf 10.19.0) reports no issues in any of the 16 files.
- fontTools 4.69.1 parses every table of every embedded font, checksums included.
- All pages were rendered with pdfium and looked at.
- Extractors run: pdftotext 24.02.0, pypdfium2 5.16.0, pdfminer.six 20260107 (`pdf2txt.py`), pdfplumber 0.11.11, PyMuPDF 2.3, pypdf 7.4.2, unpdf 3.1.0.
- PyMuPDF 2.3 repeats part of each word in `devanagari-actualtext` (हिन्दीन्दी किताबताब). Seen here, not reported upstream.

## Prior art

Searched on 2026-12-25: GitHub repository search (13 queries), the web, npm and Packagist, plus likely names on PyPI. Nothing found does the same job.

| Project | Overlap | Difference |
|---|---|---|
| [pdfhell](https://github.com/multivon-ai/pdfhell), 0.6.2, 2026-09-16 | generated PDFs with known answers | asks AI models questions; traps are mostly visual; depends on reportlab and model SDKs. Closest project |
| [KillerPDF-Corpus](https://github.com/SteveTheKiller/KillerPDF-Corpus), 8 stars, active | custom command adapters | 17,248 collected files; adapters test opening and saving, not text |
| [DocFailBench](https://github.com/Travor278/DocFailBench), 5 stars, pushed 2026-08-12 | failure-oriented assertions | whole pages to Markdown, Chinese and mixed Chinese-English |
| [pdf-text-extraction-benchmark](https://github.com/ckorzen/pdf-text-extraction-benchmark), 73 stars, last push 2020 | compares extractors | benchmark of body text extraction, not isolated mechanisms |
| [PDF-Bench](https://github.com/applied-artificial-intelligence/pdf-parser-benchmark), 5 stars | parser adapters | scores document corpora |
| [Stressful PDF Corpus](https://pdfa.org/stressful-pdf-corpus) | difficult files | gathered from bug trackers; aimed at errors and malformations |

pdfhell's star count could not be read (GitHub rate limit).

## Later

- Cases: Form XObjects, surrogate pairs, scrambled stream order, reph, vertical writing, hyphenation, Type 3 fonts, 180 degree rotation.
- Realistic outlines for Hebrew, Arabic and Devanagari, so OCR can be tested too.
- PyPI release.

## Decisions for Vinay

1. **Placeholder boxes for non-Latin scripts.** Default: keep them. The alternative is to embed subsets of an openly licensed font, which looks better in screenshots but adds a second licence.
2. **Results table naming real tools.** Default: include it, with versions, date and a "not a ranking" note. Remove it if you would rather not maintain it.
3. **PyPI.** Not published. The name `pdf-text-torture` returned 404 on PyPI on 2026-12-25, so it appeared to be free.
4. **PyMuPDF `/ActualText` duplication.** Worth reporting upstream from your account.
