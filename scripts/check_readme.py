"""Every number the README marks must match a result file, and the note must come last.

Numbers are marked like <!--n:finding.specs.main.cdd.estimate:.2f-->-0.03<!--/n-->.
The path starts with a file name in docs/results/ or site/data/. Run with --write
to fill the numbers in.
"""

import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
MARK = re.compile(r"<!--n:([\w.]+):([^>]*?)-->(.*?)<!--/n-->")
DOCS = [ROOT / "README.md", ROOT / "docs" / "finding.md", ROOT / "docs" / "RESULTS.md"]


def lookup(path: str) -> Any:
    name, *keys = path.split(".")
    for folder in ("docs/results", "site/data"):
        file = ROOT / folder / f"{name}.json"
        if file.exists():
            node: Any = json.loads(file.read_text())
            for k in keys:
                node = node[int(k)] if isinstance(node, list) else node[k]
            return node
    raise FileNotFoundError(name)


def main() -> None:
    write = "--write" in sys.argv
    wrong, count = [], 0
    for doc in DOCS:

        def fill(m: re.Match[str], doc: Path = doc) -> str:
            nonlocal count
            count += 1
            value = format(lookup(m[1]), m[2]).replace("-", "\u2212" if m[2] else "-")
            if value != m[3]:
                wrong.append(f"{doc.name}: {m[1]} is {value}, not {m[3]}")
            return f"<!--n:{m[1]}:{m[2]}-->{value}<!--/n-->"

        text = MARK.sub(fill, doc.read_text())
        if write:
            doc.write_text(text)
    if wrong and not write:
        sys.exit("\n".join(wrong))
    tail = (ROOT / "README.md").read_text().rstrip().split("\n")
    if tail[-3:-1] != ["## AI assistance", ""] or not tail[-1].strip():
        sys.exit("README.md must end with the heading '## AI assistance' and one line")
    print(f"README and docs: {count} numbers match their files")


if __name__ == "__main__":
    main()
