# Day-one issues

Each section is one issue. `publish.sh` creates them.

## Add a case: text inside a Form XObject

Text drawn by a Form XObject (`/Subtype /Form`, invoked with `Do`) is lost by extractors that read only the page content stream.

Add `form-xobject` to `cases.py`: one Helvetica line in the page stream and one in a form. `PDF.add_page` needs a way to add an `/XObject` entry to the page resources.

**Done when** the case is in `corpus/` and the README table, `check` accepts the file, and the pull request shows one real extractor's output for it.

## Add a case: characters outside the Basic Multilingual Plane

A ToUnicode entry for U+1D49C is a UTF-16 surrogate pair (`D835DC9C`). Extractors that decode two bytes at a time return two broken halves.

Add `tounicode-surrogate-pair` to `cases.py` with a short line containing one such character. `SynthFont.box` already encodes ToUnicode as UTF-16BE, so no font changes should be needed.

**Done when** the case is in `corpus/` and the README table, and a test asserts that the PDF contains `D835DC9C`.

## Add a case: lines painted from bottom to top

Some producers paint lines out of order. An extractor that trusts content stream order returns the paragraphs reversed.

Add `scrambled-stream-order` to `cases.py`: four Helvetica lines, painted last line first. Mark it `heuristic`.

**Done when** the case is in `corpus/` and the README table, and a test asserts that `examples/naive.py` reports "word order" for it.

## Add a case: Devanagari reph

In र्क the reph is typed first but painted above and after the consonant. An extractor that follows painting order returns कर् instead.

Add `devanagari-reph` to `cases.py` next to `devanagari-prebase-i`, using a zero-advance glyph for the reph. Words such as अर्क and वर्ग work well.

**Done when** the case is in `corpus/` and the README table, and the case is added to `test_stream_order_is_wrong_where_reordering_is_needed`.

## Add an example wrapper for pdfminer.six

`examples/` has wrappers for pypdf and unpdf. Add `examples/pdfminer_text.py`, which calls `pdfminer.high_level.extract_text` and prints the result as UTF-8. Follow the shape of `examples/pypdf_text.py`.

**Done when** the wrapper runs under `python3 -m pdf_text_torture run`, the README links to it, and the pull request includes the summary line and the pdfminer.six version used.

## Add `list --json`

`list` prints a table for people. Test suites in other languages would benefit from the same data as JSON.

Add a `--json` flag that prints an array of objects with `id`, `category`, `title`, `recovery`, `expected` and `why`.

**Done when** `python3 -m pdf_text_torture list --json` prints valid JSON, a test in `tests/test_cli.py` parses it and checks the number of cases, and the README mentions it.

## Run the tests on Windows and macOS in CI

The project is meant to be portable but has only been run on Linux. Add `windows-latest` and `macos-latest` to the matrix in `.github/workflows/ci.yml`, for one Python version each, and fix whatever fails.

**Done when** CI passes on all three systems with the same test command the README gives.
