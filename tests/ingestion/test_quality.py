"""Tests for the ingestion data-quality rules."""

import numpy as np

from solarsponge.ingestion.quality import (
    GHI_MAX,
    fill_short_gaps,
    resample_rule,
    validate_ghi,
)


def test_validate_ghi_clips_to_physical_range():
    out = validate_ghi([-5.0, 0.0, 800.0, 2000.0])
    np.testing.assert_allclose(out, [0.0, 0.0, 800.0, GHI_MAX])


def test_fill_short_gaps_interpolates_linearly():
    y, imputed = fill_short_gaps(np.array([0.0, np.nan, np.nan, 3.0]))
    np.testing.assert_allclose(y, [0.0, 1.0, 2.0, 3.0])
    assert imputed.tolist() == [False, True, True, False]


def test_fill_short_gaps_leaves_long_gaps_nan():
    x = np.array([1.0, np.nan, np.nan, np.nan, 5.0])
    y, imputed = fill_short_gaps(x, max_gap=2)
    assert np.isnan(y[1:4]).all()
    assert not imputed.any()


def test_fill_short_gaps_does_not_extrapolate_edges():
    x = np.array([np.nan, 2.0, 3.0, np.nan])
    y, imputed = fill_short_gaps(x)
    assert np.isnan(y[0]) and np.isnan(y[-1])
    assert not imputed.any()


def test_fill_short_gaps_does_not_mutate_input():
    x = np.array([0.0, np.nan, 2.0])
    fill_short_gaps(x)
    assert np.isnan(x[1])


def test_resample_rule_power_vs_energy():
    assert resample_rule("power") == "mean"
    assert resample_rule("energy") == "sum"
