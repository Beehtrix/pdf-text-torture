"""Builds tiny TrueType fonts from scratch and embeds them in a PDF.

Drawing our own glyphs means no third-party font (and no font licence) ships in
the corpus, and gives exact control over cmap, glyph names and ToUnicode.

Latin letters are a legible 5x7 pixel face. Every other script gets placeholder
boxes: the *text layer* is realistic, the picture is not.
"""

from __future__ import annotations

import struct

from .pdf import PDF

UNITS = 1000
PIXEL = 100

# Seven rows from cap height to baseline (plus two for descenders); the low
# five bits of each hex byte are the pixels, left to right.
_PIXELS = {
    "a": "00000E010F110F", "b": "10101E1111111E", "c": "00000E1110110E",
    "d": "01010F1111110F", "e": "00000E111F100E", "f": "06081C08080808",
    "g": "00000F1111110F010E", "h": "10101E11111111", "i": "04000C0404040E",
    "j": "0200060202020212" "0C", "k": "10101214181412", "l": "0C04040404040E",
    "m": "00001A15151515", "n": "00001E11111111", "o": "00000E1111110E",
    "p": "00001E1111111E1010", "q": "00000F1111110F0101", "r": "00001618101010",
    "s": "00000F100E011E", "t": "08081C08080806", "u": "0000111111110F",
    "v": "00001111110A04", "w": "0000111115150A", "x": "0000110A040A11",
    "y": "0000111111110F010E", "z": "00001F0204081F",
    "A": "0E11111F111111", "B": "1E11111E11111E", "C": "0E11101010110E",
    "D": "1E11111111111E", "E": "1F10101E10101F", "F": "1F10101E101010",
    "G": "0E11101711110F", "H": "1111111F111111", "I": "0E04040404040E",
    "J": "0702020202120C", "K": "11121418141211", "L": "1010101010101F",
    "M": "111B1515111111", "N": "11191513111111", "O": "0E11111111110E",
    "P": "1E11111E101010", "Q": "0E11111115120D", "R": "1E11111E141211",
    "S": "0F10100E01011E", "T": "1F040404040404", "U": "1111111111110E",
    "V": "11111111110A04", "W": "1111111515150A", "X": "11110A040A1111",
    "Y": "11110A04040404", "Z": "1F01020408101F",
    "0": "0E11131519110E", "1": "040C040404040E", "2": "0E11010204081F",
    "3": "1F02040201110E", "4": "02060A121F0202", "5": "1F101E0101110E",
    "6": "0608101E11110E", "7": "1F010204080808", "8": "0E11110E11110E",
    "9": "0E11110F01020C", ".": "00000000000C0C", ",": "00000000000C0C0408",
    "-": "0000001F000000", ":": "000C0C000C0C00", " ": "",
}

Rect = tuple[int, int, int, int]


def _latin_rects(char: str, dx: int) -> list[Rect]:
    if char not in _PIXELS:
        raise ValueError(f"no pixel glyph for {char!r}; add one to _PIXELS")
    rects = []
    for row, bits in enumerate(bytes.fromhex(_PIXELS[char])):
        top = (7 - row) * PIXEL
        col = 0
        while col < 5:
            start = col
            while col < 5 and bits & (16 >> col):
                col += 1
            if col > start:
                rects.append((dx + start * PIXEL, top - PIXEL, dx + col * PIXEL, top))
            col += 1
    return rects


def _box_rects(seed: int, width: int) -> list[Rect]:
    """An outlined box with a per-glyph pattern, so placeholders differ visibly."""
    right = width - 50
    rects = [(50, 0, right, 50), (50, 650, right, 700),
             (50, 50, 100, 650), (right - 50, 50, right, 650)]
    rects += [(150, 100 + i * 100, right - 100, 150 + i * 100)
              for i in range(5) if seed >> i & 1]
    return rects


class Glyph:
    def __init__(self, text: str, advance: int, rects: list[Rect],
                 name: str, cmap: int | None) -> None:
        self.text, self.advance, self.rects = text, advance, rects
        self.name, self.cmap = name, cmap


class SynthFont:
    """Glyph ids are handed out on demand; `text` is what ToUnicode will say."""

    def __init__(self, name: str) -> None:
        self.name = name
        self.glyphs: dict[int, Glyph] = {
            0: Glyph("", 600, _box_rects(0, 600), ".notdef", None)}

    def _add(self, glyph: Glyph, gid: int | None) -> int:
        gid = max(self.glyphs) + 1 if gid is None else gid
        if gid in self.glyphs:
            raise ValueError(f"glyph id {gid} is taken")
        self.glyphs[gid] = glyph
        return gid

    def latin(self, text: str, gid: int | None = None, name: str | None = None,
              unicode_text: str | None = None) -> int:
        """A pixel glyph; several letters make one ligature glyph."""
        step = 600 if len(text) == 1 else 500
        rects = [r for i, c in enumerate(text) for r in _latin_rects(c, 50 + i * step)]
        single = ord(text) if len(text) == 1 else None
        return self._add(Glyph(unicode_text or text, step * len(text), rects,
                               name or f"g{ord(text[0]):04X}", single), gid)

    def box(self, text: str, advance: int = 600) -> int:
        """A placeholder glyph for non-Latin text; advance 0 makes a mark."""
        seed = len(self.glyphs)
        if advance:
            rects = _box_rects(seed, advance)
        else:
            rects = [(-400, 750, -200, 800), (-400, 850, -400 + 50 * (1 + seed % 4), 900)]
        return self._add(Glyph(text, advance, rects, f"g{seed}", None), None)

    # -- TrueType ---------------------------------------------------------

    def _glyf(self, glyph: Glyph) -> bytes:
        if not glyph.rects:
            return b""
        points = [p for x0, y0, x1, y1 in glyph.rects
                  for p in ((x0, y0), (x0, y1), (x1, y1), (x1, y0))]
        xs, ys = [p[0] for p in points], [p[1] for p in points]
        data = struct.pack(">5h", len(glyph.rects), min(xs), min(ys), max(xs), max(ys))
        data += b"".join(struct.pack(">H", i * 4 + 3) for i in range(len(glyph.rects)))
        data += struct.pack(">H", 0) + b"\x01" * len(points)
        for axis in (xs, ys):
            previous = 0
            for value in axis:
                data += struct.pack(">h", value - previous)
                previous = value
        return data + b"\0" * (-len(data) % 4)

    def _cmap(self) -> bytes:
        pairs = sorted((g.cmap, gid) for gid, g in self.glyphs.items() if g.cmap)
        segments = [(c, c, (gid - c) & 0xFFFF) for c, gid in pairs] + [(0xFFFF, 0xFFFF, 1)]
        n = len(segments)
        power = 1
        while power * 2 <= n:
            power *= 2
        search = power * 2
        body = struct.pack(">4H", n * 2, search, power.bit_length() - 1, n * 2 - search)
        body += b"".join(struct.pack(">H", s[1]) for s in segments) + b"\0\0"
        body += b"".join(struct.pack(">H", s[0]) for s in segments)
        body += b"".join(struct.pack(">H", s[2]) for s in segments)
        body += b"\0\0" * n
        subtable = struct.pack(">3H", 4, len(body) + 6, 0) + body
        return struct.pack(">4HI", 0, 1, 3, 1, 12) + subtable

    def _post(self, names: bool) -> bytes:
        head = struct.pack(">IIhhIIIII", 0x00020000 if names else 0x00030000,
                           0, -100, 50, 0, 0, 0, 0, 0)
        if not names:
            return head
        order = [self.glyphs[g].name if g in self.glyphs else ".notdef"
                 for g in range(max(self.glyphs) + 1)]
        # Indices from 258 refer to the custom strings that follow.
        index = struct.pack(">H", len(order))
        index += b"".join(struct.pack(">H", 258 + i) for i in range(len(order)))
        return head + index + b"".join(bytes([len(n)]) + n.encode() for n in order)

    def truetype(self, cmap: bool, names: bool) -> bytes:
        count = max(self.glyphs) + 1
        blank = Glyph("", 600, [], ".notdef", None)
        ordered = [self.glyphs.get(g, blank) for g in range(count)]
        outlines = [self._glyf(g) for g in ordered]
        loca, position = [0], 0
        for outline in outlines:
            position += len(outline)
            loca.append(position)
        rects = [r for g in ordered for r in g.rects]
        box = (min(r[0] for r in rects), min(r[1] for r in rects),
               max(r[2] for r in rects), max(r[3] for r in rects))
        most = max(len(g.rects) for g in ordered)
        tables = {
            b"glyf": b"".join(outlines),
            b"head": struct.pack(">IIIIHHqq4hHHhhh", 0x00010000, 0x00010000, 0, 0x5F0F3CF5,
                                 3, UNITS, 0, 0, *box, 0, 8, 2, 1, 0),
            b"hhea": struct.pack(">I3hH3h3h4hhH", 0x00010000, 900, -200, 0,
                                 max(g.advance for g in ordered), box[0], 0, box[2],
                                 1, 0, 0, 0, 0, 0, 0, 0, count),
            b"hmtx": b"".join(struct.pack(">Hh", g.advance,
                                          min((r[0] for r in g.rects), default=0))
                              for g in ordered),
            b"loca": b"".join(struct.pack(">I", v) for v in loca),
            b"maxp": struct.pack(">I14H", 0x00010000, count, most * 4, most,
                                 0, 0, 2, 0, 0, 0, 0, 0, 0, 0, 0),
            b"post": self._post(names),
        }
        if cmap:
            tables[b"cmap"] = self._cmap()

        def checksum(data: bytes) -> int:
            data += b"\0" * (-len(data) % 4)
            return sum(struct.unpack(f">{len(data) // 4}I", data)) & 0xFFFFFFFF

        n = len(tables)
        power = 1
        while power * 2 <= n:
            power *= 2
        directory = struct.pack(">I4H", 0x00010000, n, power * 16,
                                power.bit_length() - 1, (n - power) * 16)
        offset, blob, head_at = 12 + 16 * n, b"", 0
        for tag in sorted(tables):
            data = tables[tag]
            if tag == b"head":
                head_at = offset + len(blob)
            directory += tag + struct.pack(">3I", checksum(data), offset + len(blob), len(data))
            blob += data + b"\0" * (-len(data) % 4)
        font = bytearray(directory + blob)
        adjustment = (0xB1B0AFBA - checksum(bytes(font))) & 0xFFFFFFFF
        struct.pack_into(">I", font, head_at + 8, adjustment)
        return bytes(font)

    # -- PDF embedding ----------------------------------------------------

    def _descriptor(self, pdf: PDF, cmap: bool, names: bool, flags: int) -> int:
        data = self.truetype(cmap, names)
        program = pdf.add_stream(data, f"/Length1 {len(data)}")
        return pdf.add(
            f"<< /Type /FontDescriptor /FontName /TORTUR+{self.name} /Flags {flags} "
            "/FontBBox [-400 -200 1600 900] /ItalicAngle 0 /Ascent 900 /Descent -200 "
            f"/CapHeight 700 /StemV 100 /FontFile2 {program} 0 R >>")

    def _to_unicode(self, pdf: PDF) -> int:
        rows = [f"<{gid:04X}> <{g.text.encode('utf-16-be').hex().upper()}>"
                for gid, g in sorted(self.glyphs.items()) if g.text]
        # A bfchar block may hold at most 100 entries.
        blocks = []
        for i in range(0, len(rows), 100):
            chunk = rows[i:i + 100]
            blocks += [f"{len(chunk)} beginbfchar", *chunk, "endbfchar"]
        return pdf.add_stream("\n".join([
            "/CIDInit /ProcSet findresource begin", "12 dict begin", "begincmap",
            "/CIDSystemInfo << /Registry (Adobe) /Ordering (UCS) /Supplement 0 >> def",
            "/CMapName /Adobe-Identity-UCS def", "/CMapType 2 def",
            "1 begincodespacerange", "<0000> <FFFF>", "endcodespacerange",
            *blocks, "endcmap", "CMapName currentdict /CMap defineresource pop",
            "end", "end"]).encode("ascii"))

    def embed_composite(self, pdf: PDF, to_unicode: bool = True, cmap: bool = False) -> str:
        """Type0 / Identity-H font: character codes are 2-byte glyph ids."""
        widths = " ".join(f"{gid} [{g.advance}]" for gid, g in sorted(self.glyphs.items()))
        descendant = pdf.add(
            f"<< /Type /Font /Subtype /CIDFontType2 /BaseFont /TORTUR+{self.name} "
            "/CIDSystemInfo << /Registry (Adobe) /Ordering (Identity) /Supplement 0 >> "
            f"/FontDescriptor {self._descriptor(pdf, cmap, False, 4)} 0 R /DW 600 "
            f"/W [{widths}] /CIDToGIDMap /Identity >>")
        mapping = f"/ToUnicode {self._to_unicode(pdf)} 0 R " if to_unicode else ""
        pdf.register_font(self.name, pdf.add(
            f"<< /Type /Font /Subtype /Type0 /BaseFont /TORTUR+{self.name} "
            f"/Encoding /Identity-H {mapping}/DescendantFonts [{descendant} 0 R] >>"))
        return self.name

    def embed_simple_by_name(self, pdf: PDF) -> str:
        """One-byte font whose only link to Unicode is its glyph names."""
        last = max(self.glyphs)
        names = " ".join("/" + self.glyphs[g].name for g in range(1, last + 1))
        widths = " ".join(str(self.glyphs[g].advance) for g in range(1, last + 1))
        pdf.register_font(self.name, pdf.add(
            f"<< /Type /Font /Subtype /TrueType /BaseFont /TORTUR+{self.name} "
            f"/FirstChar 1 /LastChar {last} /Widths [{widths}] "
            f"/FontDescriptor {self._descriptor(pdf, True, True, 32)} 0 R "
            "/Encoding << /Type /Encoding /BaseEncoding /WinAnsiEncoding "
            f"/Differences [1 {names}] >> >>"))
        return self.name

    def width(self, gids: list[int], size: float) -> float:
        return sum(self.glyphs[g].advance for g in gids) * size / UNITS


def hex_codes(gids: list[int], digits: int = 4) -> str:
    return "<" + "".join(f"{g:0{digits}X}" for g in gids) + ">"
