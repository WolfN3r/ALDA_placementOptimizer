"""
Pick the PDK of a netlist from its device model names
(.claude/plans/pdk_auto_detect.md).

models_in(path)                      -> {model: [(subckt, inst), ...]}
subckts_in(path)                     -> [.subckt names, lowercase, in file order]
detect(models, pdk_root, pdk="")     -> (pdk name, report), ValueError if no single PDK fits
check_blocks(data, models, drop)     -> ValueError on `error` blocks, or (drop) a warning
                                        and data["dropped_devices"]

A PDK is every <root>/<name>/pdk.json of the search path (its `devices`) plus gpdk090, the default,
matched by lib/backend_gpdk090's model tables. Models are read as it reads them: an M line's model is
its 6th token, other lines take the last positional token, a token naming a .subckt
of the file is a call; an R/C line that is no call is a gpdk090 passive.
"""
from __future__ import annotations

import functools
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from log_setup import get_logger
from pcell import pdk_dirs, pdk_tree
from backend_gpdk090 import _CAPACITOR_MODELS, _MODEL_MAP, _RESISTOR_MODELS
from spice_parser import _logical_lines, _read_subckts

# =============================================================================
# CONSTANTS
# =============================================================================
DEBUG = False

GPDK090 = "gpdk090"
_R_LINE, _C_LINE = "<R line>", "<C line>"     # 011 places any R/C line as res_poly / cap_mom

logger = get_logger(__name__, DEBUG)

# =============================================================================
# ALGORITHM
# =============================================================================

@functools.cache
def _gpdk090_models() -> frozenset:
    return frozenset(_MODEL_MAP) | _RESISTOR_MODELS | _CAPACITOR_MODELS | {_R_LINE, _C_LINE}


def models_in(path) -> dict:
    subckts, _ = _read_subckts(_logical_lines(Path(path)))
    models: dict = {}
    for name, (_, _, _, body) in subckts.items():
        for tok in body:
            pos = [t for t in tok[1:] if "=" not in t]
            last = pos[-1].lower() if pos else ""
            if last in subckts:
                continue
            letter = tok[0][0].lower()
            if letter == "m" and len(tok) > 5:
                model = tok[5].lower()
            elif letter in "rc":
                model = _R_LINE if letter == "r" else _C_LINE
            else:
                model = last
            models.setdefault(model, []).append((name, tok[0]))
    return models


def subckts_in(path) -> list:
    return list(_read_subckts(_logical_lines(Path(path)))[0])


def detect(models: dict, pdk_root, pdk: str = "") -> tuple:
    """pdk_root: one folder or a search path (list, first folder wins per name)."""
    roots = [pdk_root] if isinstance(pdk_root, (str, Path)) else pdk_root
    known = {GPDK090: _gpdk090_models()}
    for name, folder in pdk_dirs(roots).items():
        known[name] = {m.lower() for m in pdk_tree.load(folder / "pdk.json")["devices"]}
    if pdk and pdk not in known:
        raise ValueError(f"--pdk {pdk}: no folder {pdk}/pdk.json in {', '.join(map(str, roots))}; "
                         f"PDKs: {', '.join(known)}")

    if pdk:
        fits = [pdk]
    elif not models:
        fits = [GPDK090]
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
