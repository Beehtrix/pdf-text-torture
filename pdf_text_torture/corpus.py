"""Writes cases to disk as NAME.pdf plus NAME.json, and reads them back."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from .cases import CASES, Case

SCHEMA = 1


def truth(case: Case, pdf: bytes) -> dict:
    record = {
        "schema": SCHEMA,
        "id": case.id,
        "pdf": f"{case.id}.pdf",
        "sha256": hashlib.sha256(pdf).hexdigest(),
        "category": case.category,
        "title": case.title,
        "recovery": case.recovery,
        "expected": case.expected,
        "why": case.why,
    }
    if case.rendered is not None:
        record["rendered"] = case.rendered
    return record


def generate(directory: Path, cases: list[Case] = CASES) -> list[Path]:
    directory.mkdir(parents=True, exist_ok=True)
    written = []
    for case in cases:
        pdf = case.build()
        path = directory / f"{case.id}.pdf"
        path.write_bytes(pdf)
        text = json.dumps(truth(case, pdf), ensure_ascii=False, indent=2) + "\n"
        path.with_suffix(".json").write_text(text, encoding="utf-8", newline="\n")
        written.append(path)
    return written


def load(directory: Path) -> list[tuple[Path, dict]]:
    """Every ground-truth file in a directory, so you can add your own cases."""
    loaded = []
    for path in sorted(directory.glob("*.json")):
        record = json.loads(path.read_text(encoding="utf-8"))
        missing = {"id", "pdf", "recovery", "expected"} - record.keys()
        if missing:
            raise ValueError(f"{path}: missing {', '.join(sorted(missing))}")
        pdf = directory / record["pdf"]
        if not pdf.is_file():
            raise ValueError(f"{path}: {pdf.name} does not exist")
        loaded.append((pdf, record))
    return loaded
