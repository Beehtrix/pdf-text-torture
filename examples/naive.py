"""A deliberately bad extractor: prints literal strings in stream order.

Needs nothing but Python, so you can try the runner before wiring up a real tool.
"""

import re
import sys

data = open(sys.argv[1], "rb").read()
for block in re.findall(rb"^BT .*? ET$", data, re.S | re.M):
    pieces = re.findall(rb"\(((?:\\.|[^\\()])*)\)", block)
    print(re.sub(rb"\\(.)", rb"\1", b"".join(pieces)).decode("cp1252"))
