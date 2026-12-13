"""
Write WorkDir/pdk/<pdk>/devices_<pdk>.json: for every device of szaboga1's pCell model, the PDK pCell
that draws it, its selector and fixed values, its parameters (role, range, default, step, in µm) and
its terminals in netlist order.

Input:  szaboga1's per-PDK folder (pce_model_<pdk>.json, pcell_<pdk>.toml) and the PDK's own pCell
        library, loaded with the pip `klayout` module; the PDK tells which pCell owns a sky130 type.
Output: devices_<pdk>.json next to this script, in <pdk>/.
Structure taken from szaboga1/ACDRC_ALDA @ 416457b (github.com/szaboga1, szaboga1@fel.cvut.cz),
Apache-2.0; see <pdk>/SOURCE.txt.

Usage: .venv/bin/python WorkDir/pdk/make_devices_json.py <szaboga1 PDKs dir> sky130A gf180mcuD
"""
# =============================================================================
# IMPORTS
# =============================================================================
from __future__ import annotations

import argparse
import fnmatch
import importlib
import json
import os
import sys
import tomllib
from pathlib import Path

import klayout.db as pya

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "lib"))
from log_setup import get_logger

# =============================================================================
# CONSTANTS
# =============================================================================
DEBUG = False
OUT_DIR = Path(__file__).resolve().parent
UM_PER_M = 1e6
DIGITS = 6                      # µm values rounded to 1 pm, below every PDK grid
SOURCE = "szaboga1/ACDRC_ALDA @ 416457b"

logger = get_logger(__name__, DEBUG)

# =============================================================================
# ALGORITHM
# =============================================================================


def _um(v):
    return None if v is None else round(v * UM_PER_M, DIGITS)


def _first_line(lines: list, device: str, param: str):
    for line in lines:
        if fnmatch.fnmatchcase(device, line[0]) and fnmatch.fnmatchcase(param, line[1]):
            return line
    return None


def load_library(pdk_dir: Path, cfg: dict) -> pya.Library:
    os.environ.update(cfg.get("environment", {}))
    sys.path.insert(0, str(pdk_dir / cfg["python_dir"]))
    lib = pya.Library.library_by_name(cfg["library"])
    if lib is None:
        pkg = importlib.import_module(cfg["package"])
        [cls] = [c for c in vars(pkg).values() if isinstance(c, type) and issubclass(c, pya.Library)]
        cls()
        lib = pya.Library.library_by_name(cfg["library"])
    return lib


def selectors(lib: pya.Library, cfg: dict, toml: dict) -> dict:
    """{device: (pcell, {selector: value})} as the PDK's pCells declare them."""
    if "devices" in cfg:                                   # gf180mcuD: one line per device
        return {name: (cell, sel) for name, cell, sel in cfg["devices"]}
    out: dict = {}                                         # sky130A: a family's `type` choices
    ly, key = lib.layout(), cfg["device_parameter"]
    for fam in cfg["families"]:
        for p in ly.pcell_declaration(fam).get_parameters():
            if p.name == key:
                for choice in p.choice_values():
                    out[choice] = (fam, {key: choice})
    return out


def pcell_param_names(lib: pya.Library, cell: str) -> set:
    return {p.name for p in lib.layout().pcell_declaration(cell).get_parameters()}


def device_entry(name: str, ix: dict, pools: dict, sel: tuple, toml: dict, lib) -> dict:
    cell, selector = sel
    lines = toml["parameters"]["lines"]
    renames = {(r[0], r[2]): r[1] for r in toml.get("renames", {}).get("lines", [])}
    names = pcell_param_names(lib, cell)
    swaps = {r["swap"] for t in toml.get("terminals", []) for r in t["rules"] if "swap" in r}
    fixed = {}
    for pname in sorted(names):
        line = _first_line(lines, name, pname)
        if line and line[2] == "fixed":
            fixed[pname] = line[3]
    params = []
    for q in pools["params"][ix["params"]]:
        pcell_name = next((pn for (pat, mn), pn in renames.items()
                           if mn == q["name"] and fnmatch.fnmatchcase(name, pat)), q["name"])
        model_only = q["name"] in swaps         # swaps the S/D terminal names, not drawn by the pcell
        if pcell_name not in names and not model_only:
            raise ValueError(f"{name}: model parameter {q['name']!r} is no parameter of pcell {cell!r}")
        length = q["kind"] == "length"
        entry = {"name": q["name"], "role": q["role"], "type": q["type"],
                 "default": _um(q["default"]) if length else q["default"]}
        if model_only:
            entry["swaps_terminals"] = True
        elif pcell_name != q["name"]:
            entry["pcell_name"] = pcell_name
        if "range" in q:
            entry["range"] = [_um(v) for v in q["range"]] if length else q["range"]
        if q.get("step") is not None:
            entry["step"] = _um(q["step"]) if length else q["step"]
        if "values" in q:
            entry["values"] = q["values"]
        params.append(entry)
    return {"pcell": cell, "selector": selector, "fixed": fixed, "params": params,
            "terminals": pools["terminals"][ix["terminals"]]}


def build(src: Path, pdk: str) -> dict:
    model = json.loads((src / pdk / f"pce_model_{pdk}.json").read_text())
    toml = tomllib.loads((src / pdk / f"pcell_{pdk}.toml").read_text())
    cfg = toml["pcells"]
    lib = load_library(src / pdk, cfg)
    sel = selectors(lib, cfg, toml)
    devices = {}
    for fam in model["families"]:
        for name, ix in fam["devices"].items():
            if name not in sel:
                raise ValueError(f"{pdk}: model device {name!r} is no pcell choice of the PDK")
            devices[name] = device_entry(name, ix, model["pools"], sel[name], toml, lib)
    logger.info("%s: %d devices", pdk, len(devices))
    return {"pdk": pdk, "source": SOURCE, "units": "um",
            "library": cfg["library"], "front_end": cfg["front_end"],
            "python_dir": cfg["python_dir"], "package": cfg["package"],
            "environment": cfg.get("environment", {}), "devices": devices}

# =============================================================================
# ENTRY POINT
# =============================================================================


def main_standalone():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("source", type=Path, help="szaboga1's PDKs folder (pce_model, pcell toml, libs.tech)")
    ap.add_argument("pdks", nargs="+")
    args = ap.parse_args()
    for pdk in args.pdks:
        out = OUT_DIR / pdk / f"devices_{pdk}.json"
        out.write_text(json.dumps(build(args.source, pdk), indent=1) + "\n")
        logger.info("wrote %s", out)


if __name__ == "__main__":
    main_standalone()
