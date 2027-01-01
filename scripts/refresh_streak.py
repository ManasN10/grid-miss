"""Count the days in a row that the scheduled refresh reached the public page.

Reads the daily workflow's runs with the `gh` command and keeps the ones whose
deploy job succeeded. Writes docs/results/refreshes.json.
"""

import datetime as dt
import json
import subprocess
from typing import Any

from gridmiss import config

REPO = "repos/ManasN10/grid-miss"
NEEDED = 14


def api(path: str) -> Any:
    return json.loads(subprocess.check_output(["gh", "api", f"{REPO}/{path}"]))


def longest_streak(days: list[str]) -> list[str]:
    best: list[str] = []
    run: list[str] = []
    for day in sorted(set(days)):
        after = run and dt.date.fromisoformat(day) - dt.date.fromisoformat(run[-1])
        run = [*run, day] if after == dt.timedelta(days=1) else [day]
        best = max(best, run, key=len)
    return best


def main() -> None:
    runs = api("actions/workflows/daily.yml/runs?event=schedule&per_page=100")["workflow_runs"]
    deployed = []
    for r in runs:
        jobs = api(f"actions/runs/{r['id']}/jobs")["jobs"]
        deployed += [
            {"run": r["id"], "deployed_at": j["completed_at"]}
            for j in jobs
            if j["name"] == "deploy" and j["conclusion"] == "success"
        ]
    deployed.sort(key=lambda d: d["deployed_at"])
    streak = longest_streak([d["deployed_at"][:10] for d in deployed])
    out = {
        "needed": NEEDED,
        "days_in_a_row": len(streak),
        "first_day": streak[0] if streak else "",
        "last_day": streak[-1] if streak else "",
        "deploys": deployed,
    }
    (config.ROOT / "docs" / "results" / "refreshes.json").write_text(
        json.dumps(out, indent=1) + "\n"
    )
    print(json.dumps({k: v for k, v in out.items() if k != "deploys"}))


if __name__ == "__main__":
    main()
