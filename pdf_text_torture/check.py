"""A strict structural check for simple PDFs (classic xref, no object streams).

It is a self-check on our own writer, not a general PDF validator.
"""

from __future__ import annotations

import re


def problems(data: bytes) -> list[str]:
    found: list[str] = []
    if not data.startswith(b"%PDF-1."):
        found.append("missing %PDF header")
    tail = re.search(rb"startxref\n(\d+)\n%%EOF\n\Z", data)
    if not tail:
        return [*found, "missing startxref/%%EOF"]
    start = int(tail[1])
    head = re.match(rb"xref\n0 (\d+)\n", data[start:])
    if not head:
        return [*found, "startxref does not point at an xref table"]
    size = int(head[1])
    table = start + head.end()
    if data[table:table + 20] != b"0000000000 65535 f \n":
        found.append("bad free-list entry")

    trailer = data[table + 20 * size:tail.start()]
    if not trailer.startswith(b"trailer\n"):
        return [*found, "xref entry count does not match its header"]
    if not re.search(rb"/Size %d\b" % size, trailer):
        found.append("trailer /Size does not match xref")

    offsets = []
    for number in range(1, size):
        entry = re.fullmatch(rb"(\d{10}) 00000 n \n", data[table + 20 * number:
                                                          table + 20 * number + 20])
        if not entry:
            return [*found, f"malformed xref entry {number}"]
        offsets.append(int(entry[1]))

    bodies: dict[int, bytes] = {}
    for number, (offset, end) in enumerate(zip(offsets, [*offsets[1:], start]), 1):
        opening = b"%d 0 obj\n" % number
        chunk = data[offset:end]
        if not chunk.startswith(opening) or not chunk.endswith(b"\nendobj\n"):
            found.append(f"xref entry {number} does not delimit object {number}")
            continue
        bodies[number] = chunk[len(opening):-len(b"\nendobj\n")]

    dictionaries = {}
    for number, body in bodies.items():
        dictionary, marker, stream = body.partition(b"\nstream\n")
        dictionaries[number] = dictionary
        if marker:
            length = re.search(rb"/Length (\d+)", dictionary)
            if not length or stream[int(length[1]):] != b"\nendstream":
                found.append(f"object {number}: wrong stream /Length")
        if dictionary.count(b"<<") != dictionary.count(b">>"):
            found.append(f"object {number}: unbalanced dictionary")
    for number, dictionary in [*dictionaries.items(), (0, trailer)]:
        for target in re.findall(rb"(\d+) 0 R", dictionary):
            if int(target) not in bodies:
                found.append(f"object {number}: dangling reference to {int(target)}")

    root = re.search(rb"/Root (\d+) 0 R", trailer)
    catalog = dictionaries.get(int(root[1]), b"") if root else b""
    pages = re.search(rb"/Pages (\d+) 0 R", catalog)
    tree = dictionaries.get(int(pages[1]), b"") if pages else b""
    count = re.search(rb"/Count (\d+)", tree)
    actual = sum(b"/Type /Page " in d for d in dictionaries.values())
    if not count or int(count[1]) != actual or not actual:
        found.append("page tree /Count does not match the pages present")
    return found
