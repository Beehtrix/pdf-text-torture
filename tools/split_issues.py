"""Splits ISSUES.md into files for publish.sh: NN.title and NN.body."""

import re
import sys
from pathlib import Path


def split(text: str) -> list[tuple[str, str]]:
    parts = re.split(r"^## (.+)$", text, flags=re.M)[1:]
    return [(title.strip(), body.strip() + "\n") for title, body in zip(parts[::2], parts[1::2])]


if __name__ == "__main__":
    source, target = Path(sys.argv[1]), Path(sys.argv[2])
    for number, (title, body) in enumerate(split(source.read_text(encoding="utf-8")), 1):
        (target / f"{number:02}.title").write_text(title, encoding="utf-8")
        (target / f"{number:02}.body").write_text(body, encoding="utf-8")
