"""Tests for the 15-minute slot grid helpers in solarsponge.timeutil."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta, timezone

import pytest

from solarsponge.config import TimeCfg
from solarsponge.timeutil import (
    day_start_utc,
    floor_slot,
    hhmm_to_slot,
    slot_index,
    slot_times,
    slot_to_hhmm,
)

CFG = TimeCfg()  # 15-minute slots, 24 h horizon, Asia/Kolkata display zone


def test_slots_per_day_and_dt():
    assert CFG.slots_per_day == 96
    assert CFG.dt_h == pytest.approx(0.25)


def test_slot_index_uses_ist_not_utc():
    # 00:00 UTC is 05:30 IST -> slot 22 (05:30 // 15 min)
    ts = datetime(2026, 3, 1, 0, 0, tzinfo=UTC)
    assert slot_index(ts, CFG) == 22
    # 18:29 UTC is 23:59 IST -> last slot of the day
    assert slot_index(datetime(2026, 3, 1, 18, 29, tzinfo=UTC), CFG) == 95
    # 18:30 UTC is midnight IST -> slot 0 of the next local day
    assert slot_index(datetime(2026, 3, 1, 18, 30, tzinfo=UTC), CFG) == 0


@pytest.mark.parametrize(
    ("hhmm", "slot"),
    [("00:00", 0), ("00:14", 0), ("00:15", 1), ("12:00", 48), ("23:45", 95), ("24:00", 95)],
)
def test_hhmm_to_slot(hhmm, slot):
    assert hhmm_to_slot(hhmm, CFG) == slot


def test_slot_to_hhmm_round_trips_every_slot():
    for slot in range(CFG.slots_per_day):
        assert hhmm_to_slot(slot_to_hhmm(slot, CFG), CFG) == slot
    assert slot_to_hhmm(0, CFG) == "00:00"
    assert slot_to_hhmm(95, CFG) == "23:45"


def test_day_start_utc_is_ist_midnight():
    # 20:00 UTC on 1 Mar is 01:30 IST on 2 Mar -> local day starts 18:30 UTC on 1 Mar
    ts = datetime(2026, 3, 1, 20, 0, tzinfo=UTC)
    start = day_start_utc(ts, CFG)
    assert start == datetime(2026, 3, 1, 18, 30, tzinfo=UTC)
    assert start.tzinfo is not None and start.utcoffset() == timedelta(0)
    assert slot_index(start, CFG) == 0


def test_slot_times_cover_one_day_on_the_grid():
    start = datetime(2026, 3, 1, 18, 30, tzinfo=UTC)
    times = slot_times(start, CFG)
    assert len(times) == 96
    assert times[0] == start
    assert times[-1] == start + timedelta(hours=23, minutes=45)
    assert all(b - a == timedelta(minutes=15) for a, b in zip(times, times[1:], strict=False))
    assert [slot_index(t, CFG) for t in times] == list(range(96))


def test_floor_slot_drops_partial_slot_and_converts_to_utc():
    ts = datetime(2026, 3, 1, 10, 44, 59, 123456, tzinfo=UTC)
    assert floor_slot(ts, CFG) == datetime(2026, 3, 1, 10, 30, tzinfo=UTC)
    # an IST-aware input is normalised to UTC before flooring
    ist = timezone(timedelta(hours=5, minutes=30))
    floored = floor_slot(datetime(2026, 3, 1, 16, 7, tzinfo=ist), CFG)
    assert floored == datetime(2026, 3, 1, 10, 30, tzinfo=UTC)
    assert floored.utcoffset() == timedelta(0)
    # already on the grid -> unchanged
    on_grid = datetime(2026, 3, 1, 10, 45, tzinfo=UTC)
    assert floor_slot(on_grid, CFG) == on_grid
