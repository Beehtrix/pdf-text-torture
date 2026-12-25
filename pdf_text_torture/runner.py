"""Runs an extractor command once per case."""

from __future__ import annotations

import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

from .compare import Verdict, compare


@dataclass(frozen=True)
class Result:
    record: dict
    verdict: Verdict
    output: str


def build_command(template: list[str], pdf: Path, out: Path) -> list[str]:
    """Substitute {pdf} and {out}; append the PDF path if {pdf} is absent."""
    if not any("{pdf}" in arg for arg in template):
        template = [*template, "{pdf}"]
    return [arg.replace("{pdf}", str(pdf)).replace("{out}", str(out)) for arg in template]


def run_case(template: list[str], pdf: Path, record: dict, timeout: float) -> Result:
    with tempfile.TemporaryDirectory(prefix="pdf-text-torture-") as scratch:
        out = Path(scratch) / "out.txt"
        command = build_command(template, pdf.resolve(), out)
        try:
            done = subprocess.run(command, capture_output=True, timeout=timeout,
                                  stdin=subprocess.DEVNULL)
        except subprocess.TimeoutExpired:
            return Result(record, Verdict("error", f"timed out after {timeout:g}s", 0.0), "")
        if done.returncode:
            stderr = done.stderr.decode("utf-8", "replace").strip().splitlines()
            detail = f"exit {done.returncode}" + (f": {stderr[-1][:100]}" if stderr else "")
            return Result(record, Verdict("error", detail, 0.0), "")
        if any("{out}" in arg for arg in template):
            if not out.is_file():
                return Result(record, Verdict("error", "command did not write {out}", 0.0), "")
            raw = out.read_bytes()
        else:
            raw = done.stdout
    output = raw.decode("utf-8", "replace")
    return Result(record, compare(record, output), output)
