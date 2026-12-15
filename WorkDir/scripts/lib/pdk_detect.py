"""
Pick the PDK of a netlist from its device model names
(.claude/plans/pdk_auto_detect.md).

models_in(path)                      -> {model: [(subckt, inst), ...]}
subckts_in(path)                     -> [.subckt names, lowercase, in file order]
detect(models, pdk="")               -> (pdk name, report), ValueError if no single PDK fits
check_blocks(data, models, drop)     -> ValueError on `error` blocks, or (drop) a warning
                                        and data["dropped_devices"]

A PDK is every PDK of the pCell model (WorkDir/pdk/<name>/devices_<name>.json: sky130A, gf180mcuD;
sky130A the default), known by the netlist names lib/backend_pce reads (its devices, renames and
refusals). Models are read as lib/spice_parser reads them: a line's last positional token, a token
naming a .subckt of the file is a call.
"""
from __future__ import annotations

import functools
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from log_setup import get_logger
from backend_pce import _netlist_names, pdk_names
from spice_parser import _logical_lines, _read_subckts

# =============================================================================
# CONSTANTS
# =============================================================================
DEBUG = False

DEFAULT_PDK = "sky130A"

logger = get_logger(__name__, DEBUG)

# =============================================================================
# ALGORITHM
# =============================================================================

@functools.cache
def _known() -> dict:
    return {name: _netlist_names(name) for name in pdk_names()}


def models_in(path) -> dict:
    subckts, _ = _read_subckts(_logical_lines(Path(path)))
    models: dict = {}
    for name, (_, _, _, body) in subckts.items():
        for tok in body:
            pos = [t for t in tok[1:] if "=" not in t]
            last = pos[-1].lower() if pos else ""
            if last in subckts:
                continue
            models.setdefault(last, []).append((name, tok[0]))
    return models


def subckts_in(path) -> list:
    return list(_read_subckts(_logical_lines(Path(path)))[0])


def detect(models: dict, pdk: str = "") -> tuple:
    known = _known()
    if pdk and pdk not in known:
        raise ValueError(f"--pdk {pdk}: not a PDK of the pCell model; PDKs: {', '.join(known)}")

    if pdk:
        fits = [pdk]
    elif not models:
        fits = [DEFAULT_PDK]
    else:
        fits = [n for n, k in known.items() if set(models) <= k]
    if len(fits) == 1 and set(models) <= known[fits[0]]:
        report = f"{'given' if pdk else 'auto'}, {len(models)}/{len(models)} models"
        logger.info("PDK: %s (%s)", fits[0], report)
        return fits[0], report

    bad = [m for m in sorted(models) if m not in known[pdk]] if pdk else sorted(models)
    lines = [f"{m} ({', '.join(f'{i} in {s}' for s, i in models[m])}): "
             f"{', '.join(n for n, k in known.items() if m in k) or 'no PDK'}" for m in bad]
    head = f"models missing from {pdk}" if pdk else f"no single PDK knows all models (fits: {fits or 'none'})"
    msg = f"{head} — model (instances): PDKs that know it\n  " + "\n  ".join(lines)
    logger.error(msg)
    raise ValueError(msg)


def check_blocks(data: dict, models: dict, drop_unknown: bool) -> None:
    where = {(s, i.lower()): m for m, insts in models.items() for s, i in insts}
    bad = []
    for b in data["blocks"]:
        if "error" in b:
            prefix, _, local = b["inst"].rpartition(".")
            bad.append({"inst": b["inst"], "model": where.get((data["instances"].get(prefix), local), ""),
                        "error": b["error"]})
    if not bad:
        return
    msg = f"{len(bad)} device(s) without a valid block:\n  " + "\n  ".join(
        f"{d['inst']} ({d['model']}): {d['error']}" for d in bad)
    if not drop_unknown:
        logger.error(msg)
        raise ValueError(msg + "\n(--drop-unknown drops them)")
    logger.warning("Dropped %s", msg)
    data["dropped_devices"] = bad
