"""A deliberately tiny PDF writer.

Streams are never compressed and no dates or IDs are written, so the output is
byte-for-byte reproducible and every file can be read in a text editor.
"""

from __future__ import annotations

PAGE_W, PAGE_H = 595, 842


class PDF:
    def __init__(self) -> None:
        self._objects: list[bytes | None] = []
        self._fonts: dict[str, int] = {}
        self._pages: list[int] = []
        self._catalog = self.reserve()
        self._page_tree = self.reserve()

    def reserve(self) -> int:
        self._objects.append(None)
        return len(self._objects)

    def add(self, body: str | bytes, number: int | None = None) -> int:
        if number is None:
            number = self.reserve()
        self._objects[number - 1] = body.encode("latin-1") if isinstance(body, str) else body
        return number

    def add_stream(self, data: bytes, extra: str = "") -> int:
        head = f"<< /Length {len(data)}{' ' + extra if extra else ''} >>\nstream\n"
        return self.add(head.encode("latin-1") + data + b"\nendstream")

    def register_font(self, name: str, number: int) -> None:
        self._fonts[name] = number

    def helvetica(self, name: str = "Helv") -> str:
        """Register the standard Helvetica font and return its resource name."""
        self.register_font(name, self.add(
            "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica "
            "/Encoding /WinAnsiEncoding >>"))
        return name

    def add_page(self, operators: list[str], rotate: int = 0) -> None:
        content = self.add_stream("\n".join(operators).encode("latin-1"))
        fonts = " ".join(f"/{name} {num} 0 R" for name, num in self._fonts.items())
        rotation = f"/Rotate {rotate} " if rotate else ""
        self._pages.append(self.add(
            f"<< /Type /Page /Parent {self._page_tree} 0 R "
            f"/MediaBox [0 0 {PAGE_W} {PAGE_H}] {rotation}"
            f"/Resources << /Font << {fonts} >> >> /Contents {content} 0 R >>"))

    def to_bytes(self) -> bytes:
        kids = " ".join(f"{n} 0 R" for n in self._pages)
        self.add(f"<< /Type /Pages /Kids [{kids}] /Count {len(self._pages)} >>", self._page_tree)
        self.add(f"<< /Type /Catalog /Pages {self._page_tree} 0 R >>", self._catalog)

        out = bytearray(b"%PDF-1.7\n%\xe2\xe3\xcf\xd3\n")
        offsets = []
        for number, body in enumerate(self._objects, 1):
            if body is None:
                raise ValueError(f"object {number} was reserved but never written")
            offsets.append(len(out))
            out += b"%d 0 obj\n" % number + body + b"\nendobj\n"
        start = len(out)
        size = len(self._objects) + 1
        out += b"xref\n0 %d\n0000000000 65535 f \n" % size
        for offset in offsets:
            out += b"%010d 00000 n \n" % offset
        out += (b"trailer\n<< /Size %d /Root %d 0 R >>\nstartxref\n%d\n%%%%EOF\n"
                % (size, self._catalog, start))
        return bytes(out)


def literal(text: str) -> str:
    """Encode text as a PDF literal string (WinAnsi range only)."""
    text.encode("cp1252")
    for char in "\\()":
        text = text.replace(char, "\\" + char)
    return f"({text})"


def text_at(font: str, size: float, x: float, y: float, operand: str,
            matrix: str = "1 0 0 1") -> str:
    """One self-contained text object. `operand` is a string or a TJ array."""
    operator = "TJ" if operand.startswith("[") else "Tj"
    return f"BT /{font} {size} Tf {matrix} {x} {y} Tm {operand} {operator} ET"
