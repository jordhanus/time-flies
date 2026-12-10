import numpy as np
import pandas as pd

from time_flies.intervals import conformal_quantile, half_widths


def test_conformal_quantile_uses_the_finite_sample_rank():
    assert conformal_quantile(np.arange(1.0, 20.0), alpha=0.1) == 18.0  # ceil(20 * 0.9)
    assert conformal_quantile(np.arange(1.0, 6.0), alpha=0.1) == np.inf


def backtest_output(folds: int = 8) -> pd.DataFrame:
    index = pd.date_range("2017-01-02", periods=folds * 168, freq="h")
    noise = np.random.default_rng(0).normal(0, 1, len(index))
    return pd.DataFrame(
        {"fold": np.arange(len(index)) // 168, "actual": noise, "model": 0.0}, index=index
    )


def test_half_widths_cover_about_the_nominal_share():
    out = backtest_output(40)
    width = half_widths(out, "model")
    used = width.notna()
    assert 0.87 < (out["actual"].abs()[used] <= width[used]).mean() < 0.93


def test_half_widths_ignore_the_current_and_later_folds():
    out = backtest_output()
    changed = out.copy()
    changed.loc[changed["fold"] >= 5, "actual"] *= 100
    before, after = half_widths(out, "model"), half_widths(changed, "model")
    pd.testing.assert_series_equal(before[out["fold"] <= 5], after[out["fold"] <= 5])
