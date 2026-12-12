"""The turntable never circles: every move goes to an absolute X inside one fixed range (swings out and back), pockets
stay mapped to the right stations from the absolute angle, moves finish in the +X direction (backlash overshoot)."""
import random
import re

import pytest

from conftest import wait_for
from cocktail.carousel import InterlockError
from test_carousel import homed, make


def g1_targets(fm):
    return [float(re.match(r"G1 X(\S+)", c).group(1)) for c in fm.history if c.startswith("G1 X")]


def in_range(m, x, slack=0.0):
    lo, hi = m.tt.travel_limits()
    return lo - slack - 1e-6 <= x <= hi + slack + 1e-6


def test_x_stays_in_range_over_many_cycles(tmp_path):
    m = make(tmp_path, speed=40.0, start=True)
    wait_for(lambda: m.state == "idle" and m.tt.homed, timeout=15)
    fm = m.hw.fake_marlin
    targets = []
    orig_go = m.tt._go
    m.tt._go = lambda target, speed: (targets.append(target), orig_go(target, speed))[1]     # every absolute target
    ids = []
    for i, drink in enumerate(("gimlet", "kamikaze", "gimlet", "kamikaze", "gimlet", "kamikaze", "gimlet", "kamikaze")):
        ids.append(m.place_order(f"Guest{i}", drink)["id"])
    wait_for(lambda: all(m.store.get_order(i)["status"] == "done" for i in ids), timeout=240)
    m.stop()
    ts = targets
    assert len(ts) >= 10
    assert any(b < a for a, b in zip(ts, ts[1:]))          # it really did swing back (not round)
    lo, hi = m.tt.travel_limits()
    # every commanded target lies in the fixed range (a -X move may dip below it by the overshoot, then returns)
    assert all(lo - m.tt.overshoot - 1e-6 <= t <= hi + 1e-6 for t in ts), (min(ts), max(ts))
    assert max(ts) <= m.tt.stop_angle(5) + 1e-6          # nothing ever went past the last stop
    assert -m.tt.overshoot - 1e-6 <= min(ts)             # ... or more than the overshoot below stop 0
    assert max(ts) - min(ts) < 360.0                     # never a full turn of travel in one range
    assert in_range(m, fm.pos["X"])


def test_slot_mapping_follows_the_absolute_angle(tmp_path):
    m = homed(tmp_path)
    fm, w, tt = m.hw.fake_marlin, m.hw.world, m.tt
    rnd, idx = random.Random(7), 0
    for _ in range(150):
        k = rnd.randrange(1, 6)
        tt.advance(k)
        idx = (idx + k) % 6
        w.sync()
        assert tt.index == idx == tt.index_from_x() == w.index
        assert fm.pos["X"] == pytest.approx(tt.stop_angle(idx), abs=0.01)   # the absolute X of that stop, always
        assert in_range(m, tt.x) and in_range(m, fm.pos["X"])
        for slot in range(6):                                                # pocket <-> station mapping is consistent
            assert tt.slot_at(tt.station_of(slot)) == slot
        assert tt.slot_at("load") == w.slot_at("load") and tt.slot_at("pour") == w.slot_at("pour")
    m.stop()


def test_pocket_order_is_kept_when_the_table_reverses(tmp_path):
    m = homed(tmp_path)
    tt = m.tt
    puck_at_load = tt.slot_at("load")
    tt.advance(3)                       # out to the far side ...
    p_out = tt.slot_at("pour")
    assert p_out == puck_at_load        # the puck that was at load is now under the pour station
    tt.advance(2)                       # 3 + 2 = 5 stops on
    tt.advance(1)                       # 6 = back where we started: it swings back (-300 deg) instead of wrapping
    assert tt.slot_at("load") == puck_at_load and tt.index == 0 and tt.x == pytest.approx(tt.stop_angle(0))
    m.stop()


def test_backlash_overshoot_on_reverse_moves_only(tmp_path):
    m = homed(tmp_path)
    fm, tt = m.hw.fake_marlin, m.tt
    assert tt.overshoot == pytest.approx(2.0)
    tt.advance(3)
    fm.history.clear()
    tt.advance(2)                                   # +X: one move, no overshoot
    assert g1_targets(fm) == [pytest.approx(tt.stop_angle(5))]
    fm.history.clear()
    tt.goto(1)                                      # -X: overshoot below stop 1, then come back up to it
    t = g1_targets(fm)
    assert t == [pytest.approx(tt.stop_angle(1) - 2.0), pytest.approx(tt.stop_angle(1))]
    m.turntable_settings(backlash_overshoot_deg=3.5)
    assert m.store.get_setting("tt_backlash_overshoot_deg") == 3.5 and tt.settings()["backlash_overshoot_deg"] == 3.5
    m.home_all()
    tt.advance(2); fm.history.clear()
    tt.goto(0)
    assert g1_targets(fm) == [pytest.approx(tt.stop_angle(0) - 3.5), pytest.approx(tt.stop_angle(0))]
    m.turntable_settings(backlash_overshoot_deg=0)
    m.home_all(); tt.advance(2); fm.history.clear(); tt.goto(0)
    assert len(g1_targets(fm)) == 1
    m.stop()


def test_every_move_ends_going_forward(tmp_path):
    m = homed(tmp_path)
    fm, tt = m.hw.fake_marlin, m.tt
    rnd = random.Random(3)
    for _ in range(40):
        fm.history.clear()
        tt.goto(rnd.randrange(6))
        t = g1_targets(fm)
        assert len(t) in (0, 1, 2)
        if len(t) == 2:
            assert t[1] > t[0]                      # the last leg is +X
    m.stop()


def test_degree_jogs_are_clamped_to_the_range(tmp_path):
    m = homed(tmp_path)
    tt = m.tt
    lo, hi = tt.travel_limits()
    assert (lo, hi) == pytest.approx((-20.0, 320.0))
    tt.jog_deg(1000)                                 # cut short at the margin
    assert tt.x == pytest.approx(hi)
    with pytest.raises(InterlockError, match="end of travel"):
        tt.jog_deg(5)
    tt.jog_deg(-5000)
    assert tt.x == pytest.approx(lo) and tt.index == 0
    with pytest.raises(InterlockError, match="end of travel"):
        tt.jog_deg(-1)
    tt.goto(0)
    assert tt.aligned and tt.x == pytest.approx(tt.stop_angle(0))
    m.stop()


def test_jog_by_stops_never_wraps(tmp_path):
    m = homed(tmp_path)
    with pytest.raises(RuntimeError, match="end of travel"):
        m._jog_index(-1)                             # no stop -1: it does NOT swing round to stop 5
    assert m.tt.index == 0
    m._jog_index(2)
    assert m.tt.index == 2
    m.stop()


def test_test_lap_goes_out_and_back(tmp_path):
    m = homed(tmp_path, speed=200.0)
    seen = []
    orig = m.tt.goto
    m.tt.goto = lambda i: (seen.append(i), orig(i))[1]
    m.turntable_test(pause_s=0.0)
    wait_for(lambda: not m.maintenance, timeout=30)
    assert seen == [0, 1, 2, 3, 4, 5, 4, 3, 2, 1, 0]
    assert m.tt.index == 0 and in_range(m, m.hw.fake_marlin.pos["X"])
    m.stop()


def test_set_station_1_rebases_x_into_the_range(tmp_path):
    m = homed(tmp_path)
    tt, fm = m.tt, m.hw.fake_marlin
    tt.jog_deg(200)                                  # "station 1 is really here"
    m.turntable_set_home_here()
    assert tt.home_offset == pytest.approx(-160.0) and tt.x == pytest.approx(-160.0)    # same spot, X re-based
    assert tt.index == 0 and in_range(m, tt.x) and in_range(m, fm.pos["X"])
    tt.advance(2)
    assert tt.x == pytest.approx(tt.stop_angle(2)) and in_range(m, fm.pos["X"])
    m.stop()


def test_no_automatic_homing_added(tmp_path):
    """Homing happens only on start-up / the Home button: nothing re-homes an idle table."""
    m = make(tmp_path, speed=40.0, start=True)
    wait_for(lambda: m.state == "idle" and m.tt.homed, timeout=15)
    fm = m.hw.fake_marlin
    n = sum(1 for c in fm.history if c.startswith("G28"))
    import time
    time.sleep(1.5)
    assert sum(1 for c in fm.history if c.startswith("G28")) == n
    m.stop()
