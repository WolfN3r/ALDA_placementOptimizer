"""
gpdk090 values G3-G6 of .claude/plans/pdk_rules_per_pdk.md (Phases 1 and 3), written before
the implementation. User 2026-12-02: G5 option (a), G6 option (A).

Sources of expected values (never the code under test):
  [FAKE]  the fake pdk.json below: block_gap a|a 1.0, a|b 2.5; structure_gap c|c 0.7
          -> worst gap of the PDK = max(1.0, 2.5, 0.7) = 2.5 (plan D1)
  [SKY]   pdk/sky130/pdk.json: grid 0.005, tracks pitch 0.28
  [PIN]   pin_optimizer.py: _PIN_HALF 0.12; slot offset = pitch / 2 (user 2026-12-02, option A);
          chip power rail width 1.0 (_CHIP_RAIL_W, not in pdk.json)
  Hand calc of the slots: bbox y 0..1, pins 0.12..0.88, offset 0.14, pitch 0.28
          -> 0.14, 0.42, 0.70 (0.98 > 0.88)
"""
import pytest

import pdk_fallback
import pin_optimizer
import spacing

FAKE_PDK = {"block_gap": {"a|a": {"min": 1.0}, "a|b": {"min": 2.5}},
            "structure_gap": {"c|c": {"min": 0.7}}}


@pytest.fixture
def fresh(monkeypatch):
    """Empty fallback list and spacing caches."""
    monkeypatch.setattr(pdk_fallback, "fallbacks", [])
    monkeypatch.setattr(spacing, "_lut_cache", {})
    monkeypatch.setattr(spacing, "_pdk_cache", {"fake": FAKE_PDK})


# G4: a pair missing from block_gap/structure_gap -> worst gap of that PDK + one warning, no crash
def test_g4_missing_pair_uses_worst_gap_of_pdk(fresh):
    a, b = {"block_id": 1, "spacing_key": "fake:b"}, {"block_id": 2, "spacing_key": "fake:c"}
    assert spacing.compute_block_spacing(a, b) == (2.5, 2.5)                # [FAKE]
    assert spacing.compute_block_spacing(a, b) == (2.5, 2.5)
    assert [(f["kind"], f["item"], f["value"]) for f in pdk_fallback.fallbacks] == [
        ("block_gap", "fake:b|c", 2.5)]


# 6e: a block without a PDK spacing_key is an error, not a gpdk090 fallback (user 2026-12-17)
def test_block_without_pdk_key_raises(fresh):
    with pytest.raises(ValueError):
        spacing.compute_block_spacing({"device_type": "nmos1v"}, {"spacing_key": "fake:a"})
    with pytest.raises(ValueError):
        spacing.is_wpe_pair({"device_type": "nmos1v"}, {"spacing_key": "fake:a"})


# G5 (a): the grid of a pdk.json PDK comes from its pdk.json, without the gpdk090 tech file
def test_g5_grid_from_pdk_json():
    assert spacing.pdk_grid("sky130A") == 0.005                             # [SKY] "pdk": "sky130A"



# G6 (A): blocks with a sky130 spacing_key take their pin slots from sky130 tracks
def test_g6_pin_slots_from_pdk_tracks(monkeypatch):
    monkeypatch.setattr(pdk_fallback, "fallbacks", [])
    placed = {"0": {"main_bbox": {"x_min": 0.0, "y_min": 0.0, "x_max": 2.0, "y_max": 1.0},
                    "pins": {"P1": {"x": 0.0, "y": 0.5}}}}
    blocks = {"0": {"spacing_key": "sky130A:n_ring"}}
    out = pin_optimizer.optimize_pin_positions(placed, [], blocks)
    r = out["0"]["pins"]["P1"]
    assert round((r["y_min"] + r["y_max"]) / 2, 6) in (0.14, 0.42, 0.70)    # [SKY] [PIN] hand calc
    assert [(f["kind"], f["item"], f["value"]) for f in pdk_fallback.fallbacks] == [
        ("routing", "power rail width", 1.0)]                               # [PIN]
