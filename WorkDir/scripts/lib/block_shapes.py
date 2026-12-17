"""
Block shape and pin helpers of the back ends (from 001_L1blocksGenerator): grid snapping, centre
pins, power pin to the rail edge, 90° rotation.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from log_setup import get_logger

# =============================================================================
# CONSTANTS
# =============================================================================
DEBUG = False


# Minimum centre-to-centre distance between any two pins on the same bbox edge.
# 0.5 um pin square + 0.12 um M1 min_spacing (removed 90 nm generic tech).
# TODO(OPEN-072): from the run's PDK.
_PIN_MIN_PITCH = 0.62

logger = get_logger(__name__, DEBUG)

# =============================================================================
# ALGORITHM
# =============================================================================

def snap_to_grid(value: float, grid: float) -> float:
    return round(round(value / grid) * grid, 6)


def center_pin_positions(num_pins: int, W: float, H: float, grid: float) -> dict:
    """Return num_pins positions all at the bbox centre. Will be adjusted later."""
    cx = snap_to_grid(W / 2, grid)
    cy = snap_to_grid(H / 2, grid)
    return {f"P{i}": {"x": cx, "y": cy} for i in range(num_pins)}


def rotate_variant_90cw(v: dict, grid: float) -> dict:
    """Return a 90 CW rotated copy: bbox W x H becomes H x W, pins re-centred."""
    bb = v["main_bbox"]
    W, H     = bb["x_max"], bb["y_max"]
    W_new, H_new = H, W
    num_pins = len(v["pin_positions"])
    ar_new   = round(W_new / H_new, 3) if H_new > 0 else 0
    return {
        "layout": {
            "rows": v["layout"]["cols"],
            "cols": v["layout"]["rows"],
            "aspect_ratio": ar_new,
        },
        "main_bbox": {"x_min": 0.0, "y_min": 0.0, "x_max": W_new, "y_max": H_new},
        "pin_positions": center_pin_positions(num_pins, W_new, H_new, grid),
        "is_used": False,
        "rotation_deg": 90,
    }


def _shift_power_pin(pins: dict, moved_key: str, W: float, H: float, grid: float) -> None:
    """Push any pin within _PIN_MIN_PITCH of the power pin away along its edge."""
    pwr = pins[moved_key]
    for key, pos in list(pins.items()):
        if key == moved_key:
            continue
        dx   = pos["x"] - pwr["x"]
        dy   = pos["y"] - pwr["y"]
        dist = math.sqrt(dx * dx + dy * dy)
        if dist < _PIN_MIN_PITCH - grid:
            on_horizontal = pwr["y"] == 0.0 or abs(pwr["y"] - H) < grid
            if on_horizontal:
                direction = 1 if pos["x"] >= pwr["x"] else -1
                nx = snap_to_grid(pwr["x"] + direction * _PIN_MIN_PITCH, grid)
                pins[key] = {"x": max(0.0, min(snap_to_grid(W, grid), nx)), "y": pos["y"]}
            else:
                direction = 1 if pos["y"] >= pwr["y"] else -1
                ny = snap_to_grid(pwr["y"] + direction * _PIN_MIN_PITCH, grid)
                pins[key] = {"x": pos["x"], "y": max(0.0, min(snap_to_grid(H, grid), ny))}


def wmi_adjust_power_pin_positions(blocks: list, grid: float) -> None:
    """Move P0 of VDD blocks to top edge, VSS blocks to bottom edge."""
    for block in blocks:
        if "error" in block:
            continue
        rail = block.get("power_rail")
        if rail is None:
            continue
        for variant in block.get("variants", []):
            pins = variant.get("pin_positions", {})
            if "P0" not in pins:
                continue
            bb  = variant["main_bbox"]
            W   = snap_to_grid(bb["x_max"] - bb["x_min"], grid)
            H   = snap_to_grid(bb["y_max"] - bb["y_min"], grid)
            p0x = pins["P0"]["x"]
            pins["P0"] = {"x": p0x, "y": H if rail == "VDD" else 0.0}
            _shift_power_pin(pins, "P0", W, H, grid)
