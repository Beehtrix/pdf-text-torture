"""Run with: pdf-text-torture run -- python3 examples/pypdf_text.py {pdf}"""

import sys

from pypdf import PdfReader

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
for page in PdfReader(sys.argv[1]).pages:
    print(page.extract_text())
