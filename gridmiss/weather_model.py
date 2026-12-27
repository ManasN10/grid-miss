"""How much the forecast error grows with heat and cold.

Absolute percentage error on cooling degrees, heating degrees and holiday, with
fixed effects for operator and for local hour of the week. Standard errors are
clustered two ways, by operator and by date, because one bad day or one odd
operator spoils many hours at once. The fixed effects are swept out by repeated
demeaning, which gives the same slopes as 200 dummy columns in far less memory.
"""

import json
import logging
from typing import Any

import duckdb
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.stats import t

from . import config
from .publish import write_json

log = logging.getLogger(__name__)
TERMS = ["cdd", "hdd", "holiday"]
SAMPLE = """
select f.operator_id, f.date_local, f.hour_of_week_local as hour_of_week,
       100 * f.abs_pct_error as ape,
       100 * abs(f.error_mw) / o.median_demand_mw as scaled_error,
       f.cdd, f.hdd, cast(f.is_us_holiday as integer) as holiday
from core.fct_forecast_hour f join core.dim_operator o using (operator_id)
where f.is_scored and o.is_ranked and f.temp_f is not null
"""


def sweep(x: np.ndarray, groups: list[np.ndarray], tol: float = 1e-10) -> np.ndarray:
    """Remove group means for every grouping at once, by alternating projections."""
    x = x.astype(float).copy()
    counts = [np.bincount(g).astype(float) for g in groups]
    for _ in range(200):
        moved = 0.0
        for g, n in zip(groups, counts, strict=True):
            for j in range(x.shape[1]):
                means = np.bincount(g, x[:, j]) / n
                x[:, j] -= means[g]
                moved = max(moved, float(np.abs(means).max()))
        if moved < tol:
            return x
    raise RuntimeError("fixed effects did not converge")


def fit(df: pd.DataFrame, outcome: str) -> dict[str, Any]:
    op = pd.factorize(df["operator_id"])[0]
    day = pd.factorize(df["date_local"])[0]
    how = pd.factorize(df["hour_of_week"])[0]
    clean = sweep(df[[outcome, *TERMS]].to_numpy(dtype=float), [op, how])
    model = sm.OLS(clean[:, 0], clean[:, 1:])
    # t critical values use the smaller cluster count minus one, the cautious choice.
    df_t = min(op.max(), day.max())
    res = model.fit(
        cov_type="cluster",
        cov_kwds={"groups": np.column_stack([op, day]), "df_correction": True},
        use_t=True,
    )
    crit = float(t.ppf(0.975, df_t))
    out: dict[str, Any] = {"n_hours": len(df), "operators": int(op.max() + 1)}
    out["days"] = int(day.max() + 1)
    for name, b, se in zip(TERMS, res.params, res.bse, strict=True):
        out[name] = {
            "estimate": float(b),
            "se": float(se),
            "lo": float(b - crit * se),
            "hi": float(b + crit * se),
            "p": float(2 * t.sf(abs(b / se), df_t)),
        }
    return out


def run() -> dict[str, Any]:
    with duckdb.connect(str(config.duckdb_path()), read_only=True) as con:
        df = con.execute(SAMPLE).df()
    capped = df.assign(ape=df["ape"].clip(upper=100))
    specs = {
        "main": fit(df, "ape"),
        "ape_capped_at_100": fit(capped, "ape"),
        "error_over_median_demand": fit(df, "scaled_error"),
        "since_2023": fit(
            capped[pd.to_datetime(capped["date_local"]) >= pd.Timestamp(2023, 1, 1)], "ape"
        ),
    }
    body = {
        "unit": "percentage points of absolute percentage error per degree F",
        "first_day": str(df["date_local"].min())[:10],
        "last_day": str(df["date_local"].max())[:10],
        "mean_ape": float(df["ape"].mean()),
        "median_ape": float(df["ape"].median()),
        "share_ape_over_100": float((df["ape"] > 100).mean()),
        "specs": specs,
    }
    write_json("finding.json", body)
    log.info("%s", json.dumps(specs["main"]))
    return body
