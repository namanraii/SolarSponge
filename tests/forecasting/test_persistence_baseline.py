import numpy as np

from solarsponge.config import load_config
from solarsponge.forecasting.service import ForecastService, build_history


def test_baseline_load_forecast_is_yesterday_not_today():
    s = load_config()
    days = build_history(s, 3)
    svc = ForecastService(s)
    svc.history = days[:2]  # baseline path (no trained model)
    today = days[2]
    assert not np.allclose(today.baseline_load_kw, days[1].baseline_load_kw)

    bundle = svc.predict_day(today)

    assert bundle.backend == "b1_clearsky"
    assert np.allclose(bundle.load["p50"], days[1].baseline_load_kw)
    assert not np.allclose(bundle.load["p50"], today.baseline_load_kw)


def test_baseline_forecast_does_not_read_todays_actuals():
    s = load_config()
    days = build_history(s, 3)
    svc = ForecastService(s)
    svc.history = days[:2]
    today = days[2]
    first = svc.predict_day(today)

    # Perturb today's actuals: a forecast issued at day start must not change.
    today.baseline_load_kw = today.baseline_load_kw * 3.0 + 50.0
    today.pv_kw = today.pv_kw * 0.1
    second = svc.predict_day(today)

    for q in ("p10", "p50", "p90"):
        assert np.allclose(first.load[q], second.load[q])
        assert np.allclose(first.pv[q], second.pv[q])
