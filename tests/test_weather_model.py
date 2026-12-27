import numpy as np
import pandas as pd

from gridmiss import weather_model as wm


def panel(n_ops=12, n_days=120, slope=0.2, seed=1):
    rng = np.random.default_rng(seed)
    frames = []
    for op in range(n_ops):
        hours = pd.date_range("2025-01-01", periods=n_days * 24, freq="h")
        temp = 65 + 25 * np.sin(np.arange(len(hours)) / 300 + op) + rng.normal(0, 3, len(hours))
        how = hours.day_of_week * 24 + hours.hour
        df = pd.DataFrame({"operator_id": f"op{op}", "date_local": hours.date, "hour_of_week": how})
        df["cdd"], df["hdd"] = np.maximum(0, temp - 65), np.maximum(0, 65 - temp)
        df["holiday"] = (hours.day_of_year % 30 == 1).astype(int)
        shock = np.repeat(rng.normal(0, 1, n_days), 24)
        noise = rng.normal(0, 1, len(df)) + shock
        df["ape"] = op + 0.01 * how + slope * df["cdd"] + 0.05 * df["hdd"] + noise
        frames.append(df)
    return pd.concat(frames, ignore_index=True)


def test_recovers_known_slopes():
    out = wm.fit(panel(), "ape")
    assert out["cdd"]["lo"] < 0.2 < out["cdd"]["hi"]
    assert abs(out["cdd"]["estimate"] - 0.2) < 0.02
    assert abs(out["hdd"]["estimate"] - 0.05) < 0.02
    assert out["operators"] == 12 and out["days"] == 120


def test_sweeping_equals_dummy_variables():
    df = panel(n_ops=4, n_days=21)
    y, x = df["ape"].to_numpy(), df[wm.TERMS].to_numpy(float)
    dummies = pd.get_dummies(df[["operator_id"]].assign(h=df["hour_of_week"].astype(str)))
    full, *_ = np.linalg.lstsq(np.column_stack([x, dummies.to_numpy(float)]), y, rcond=None)
    out = wm.fit(df, "ape")
    np.testing.assert_allclose([out[t]["estimate"] for t in wm.TERMS], full[:3], atol=1e-6)


def test_clustering_widens_intervals_when_days_share_shocks():
    df = panel()
    naive_se = 1.4 / np.sqrt((df["cdd"] ** 2).sum())
    assert wm.fit(df, "ape")["cdd"]["se"] > naive_se
