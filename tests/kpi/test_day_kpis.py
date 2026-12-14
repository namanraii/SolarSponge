import numpy as np
import pytest

from solarsponge.config import load_config
from solarsponge.kpi.metrics import bootstrap_ci, compute_day_kpis, kwh


def _kpis(s, *, surplus, c0, cx, flex, absorbed, shiftable_kwh):
    return compute_day_kpis(s, surplus, c0, cx, flex, absorbed, shiftable_kwh, 0, 1.0, False, "clear")


def test_kwh_integrates_power_over_slot_length():
    assert kwh(np.array([4.0, 4.0, 2.0]), 0.25) == pytest.approx(2.5)


def test_curtailment_avoided_kwh_pct_efficiency_and_saving():
    s = load_config()
    T, dt = s.time.slots_per_day, s.time.dt_h
    surplus = np.full(T, 50.0)
    c0 = np.full(T, 10.0)
    cx = np.full(T, 4.0)
    flex = np.full(T, 40.0)
    absorbed = np.full(T, 6.0)
    k = _kpis(s, surplus=surplus, c0=c0, cx=cx, flex=flex, absorbed=absorbed, shiftable_kwh=6.0 * T * dt * 2)

    assert k.curtailed_s0_kwh == pytest.approx(10.0 * T * dt)
    assert k.curtailed_sx_kwh == pytest.approx(4.0 * T * dt)
    assert k.curtailment_avoided_kwh == pytest.approx(6.0 * T * dt)
    assert k.curtailment_avoided_pct == pytest.approx(60.0)
    assert k.absorption_efficiency == pytest.approx(0.5)
    assert k.wasted_load_kwh == 0.0  # flex never exceeds surplus
    assert k.farmer_saving_inr == pytest.approx(6.0 * T * dt * s.economics.farmer_tariff_discount_per_kwh_inr)


def test_avoided_never_negative_when_scenario_curtails_more():
    s = load_config()
    T = s.time.slots_per_day
    zeros = np.zeros(T)
    k = _kpis(
        s,
        surplus=zeros,
        c0=np.full(T, 1.0),
        cx=np.full(T, 3.0),
        flex=zeros,
        absorbed=zeros,
        shiftable_kwh=0.0,
    )
    assert k.curtailment_avoided_kwh == 0.0
    assert k.curtailment_avoided_pct == 0.0


def test_zero_baseline_and_zero_shiftable_do_not_divide_by_zero():
    s = load_config()
    zeros = np.zeros(s.time.slots_per_day)
    k = _kpis(s, surplus=zeros, c0=zeros, cx=zeros, flex=zeros, absorbed=zeros, shiftable_kwh=0.0)
    assert k.curtailment_avoided_pct == 0.0
    assert k.absorption_efficiency == 0.0


def test_wasted_load_counts_only_flex_above_surplus():
    s = load_config()
    dt = s.time.dt_h
    surplus = np.array([10.0, 10.0, 0.0])
    flex = np.array([4.0, 15.0, 3.0])  # excess: 0, 5, 3
    zeros = np.zeros(3)
    k = _kpis(s, surplus=surplus, c0=zeros, cx=zeros, flex=flex, absorbed=zeros, shiftable_kwh=0.0)
    assert k.wasted_load_kwh == pytest.approx(8.0 * dt)


def test_bootstrap_ci_empty_and_constant_inputs():
    assert bootstrap_ci([]) == (0.0, 0.0, 0.0)
    assert bootstrap_ci([3.0, 3.0, 3.0]) == pytest.approx((3.0, 3.0, 3.0))


def test_bootstrap_ci_brackets_mean_and_is_seeded():
    values = [1.0, 2.0, 3.0, 4.0, 10.0]
    mean, lo, hi = bootstrap_ci(values, n=500)
    assert mean == pytest.approx(4.0)
    assert min(values) <= lo <= mean <= hi <= max(values)
    assert bootstrap_ci(values, n=500) == (mean, lo, hi)
