"""Decides whether extracted text matches the ground truth, and names the symptom."""

from __future__ import annotations

import difflib
import re
import unicodedata
from dataclasses import dataclass

# Direction marks, isolates, embeddings and BOM: legitimate, but not content.
_INVISIBLE = dict.fromkeys(
    [0x200E, 0x200F, 0x061C, 0xFEFF, *range(0x202A, 0x202F), *range(0x2066, 0x206A)])
_CID_MARKER = re.compile(r"\(cid:\d+\)")


@dataclass(frozen=True)
class Verdict:
    status: str  # exact | compat | fail
    symptom: str = ""
    similarity: float = 1.0


def normalize(text: str, form: str = "NFC") -> str:
    """Unicode-normalize, drop direction controls, collapse whitespace runs."""
    text = unicodedata.normalize(form, text).translate(_INVISIBLE)
    return " ".join(text.split())


def compare(record: dict, output: str) -> Verdict:
    if record["recovery"] == "impossible":
        return _compare_impossible(record, output)
    expected = record["expected"]
    if normalize(output) == normalize(expected):
        return Verdict("exact")
    want, got = normalize(expected, "NFKC"), normalize(output, "NFKC")
    if want == got:
        return Verdict("compat", "equal only after NFKC folding")
    ratio = difflib.SequenceMatcher(None, want, got, autojunk=False).ratio()
    return Verdict("fail", _symptom(want, got, output), ratio)


def _compare_impossible(record: dict, output: str) -> Verdict:
    if normalize(output) == normalize(record.get("rendered", "")):
        return Verdict("exact", "read the rendered text")
    if any(c.isalnum() for c in _CID_MARKER.sub("", output)):
        return Verdict("fail", "invented text", 0.0)
    return Verdict("exact", "no invented text")


def _symptom(want: str, got: str, raw: str) -> str:
    if not got:
        return "no text"
    if want.replace(" ", "") == got.replace(" ", ""):
        return "word spacing"
    if normalize("\n".join(line[::-1] for line in raw.splitlines()), "NFKC") == want:
        return "reversed line"
    if sorted(want.split()) == sorted(got.split()):
        return "word order"
    if sorted(want.replace(" ", "")) == sorted(got.replace(" ", "")):
        return "character order"
    if "�" in got or _CID_MARKER.search(got):
        return "unmapped glyphs"
    if any(unicodedata.category(c) in ("Cc", "Co") for c in got):
        return "raw glyph codes"
    remaining = iter(want)
    if all(c in remaining for c in got):
        return "characters missing"
    return "wrong characters"


def explain(record: dict, output: str) -> list[str]:
    """Human-readable lines pointing at the first difference."""
    expected = record["expected"]
    if record["recovery"] == "impossible":
        return ["expected: no letters or digits (the file does not say what they are)",
                f"got:      {_clip(normalize(output))}"]
    want, got = normalize(expected, "NFKC"), normalize(output, "NFKC")
    at = next((i for i, (a, b) in enumerate(zip(want, got)) if a != b),
              min(len(want), len(got)))
    lines = [f"expected: {_clip(want)}", f"got:      {_clip(got)}"]
    if want != got:
        lines.append(f"first difference at character {at}: "
                     f"expected {_name(want, at)}, got {_name(got, at)}")
    return lines


def _clip(text: str, limit: int = 160) -> str:
    text = "".join(c if c.isprintable() else f"\\x{ord(c):02x}" for c in text)
    return text if len(text) <= limit else text[:limit] + "..."


def _name(text: str, at: int) -> str:
    if at >= len(text):
        return "end of text"
    char = text[at]
    return f"U+{ord(char):04X} {unicodedata.name(char, 'unnamed')}"
