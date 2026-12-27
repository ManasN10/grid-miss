"""Check the page's JSON contract and that every file it links to exists."""

import json
import re
import sys
from pathlib import Path

site = Path(sys.argv[1])
board = json.loads((site / "data" / "scorecard.json").read_text())
for key in ("generated_at", "window", "rows", "excluded"):
    assert key in board, f"scorecard.json has no {key}"
assert board["rows"], "nobody is ranked"
skills = [r["skill_vs_naive"] for r in board["rows"]]
assert skills == sorted(skills, reverse=True), "rows are not in rank order"
assert [r["rank"] for r in board["rows"]][0] == 1
for r in board["rows"]:
    assert r["skill_lo"] <= r["skill_vs_naive"] <= r["skill_hi"], r["operator_id"]
assert all(e["reason"] for e in board["excluded"]), "an exclusion has no reason"
for page in site.glob("*.html"):
    for ref in re.findall(r'(?:src|href)="([^":#]+)"', page.read_text()):
        assert (site / ref).exists(), f"{page.name} links to missing {ref}"
for name in ("bands", "reconciliation", "finding"):
    json.loads((site / "data" / f"{name}.json").read_text())
print(f"page ok: {len(board['rows'])} ranked, {len(board['excluded'])} excluded")
