"""
gpdk090 back end of the one-pass generator (013_deviceGenerator.py): devices from the netlist
(011's parser, moved as is), blocks from WorkDir/myPDK (011's block generator), group variants
from matching_engine.gpdk090_group_variants (rectangles, no PCells). Removed when gpdk090
becomes a pdk.json (single_pass_device_generation.md D2).

Back-end interface (same in every back-end module):
  Backend(pdk_name, params_paths)
  .read(path, instances)                      -> (top_ports, devices, hierarchy_map)
  .blocks(devices, top_ports, hierarchy_map, seed)
                                              -> (blocks, netlist, symmetry_constraints)
  .structures(groups, blocks, sym_constraints, top_ports, placement_config)
                                              -> (groups, ids of groups it cannot build)
  .generation_params, .technology, .extras(instances)   -> output keys of this back end
  .resume(data)                               state .read() keeps, taken from a run's output
                                              (021 rebuilds groups per round without a netlist)
"""
from __future__ import annotations

import importlib.util
import json
import re
import sys
from collections import OrderedDict
from pathlib import Path
from typing import NamedTuple

sys.path.insert(0, str(Path(__file__).parent))
from log_setup       import get_logger
from matching_engine import gpdk090_group_variants

# =============================================================================
# CONSTANTS
# =============================================================================
DEBUG = False

_PDK_DIR = Path(__file__).parents[2] / "myPDK"
_GEN011 = Path(__file__).parents[1] / "011_netlisBlocksGenerator.py"

_MODEL_MAP: dict = {
    "nmos_rvt": "nmos_rvt", "nmos_lvt": "nmos_lvt", "nmos_hvt": "nmos_hvt",
    "pmos_rvt": "pmos_rvt", "pmos_lvt": "pmos_lvt", "pmos_hvt": "pmos_hvt",
    "nmos":     "nmos_rvt", "pmos":     "pmos_rvt",
    "nfet":     "nmos_rvt", "pfet":     "pmos_rvt",
    "nch":      "nmos_rvt", "pch":      "pmos_rvt",
    "nch_rvt":  "nmos_rvt", "pch_rvt":  "pmos_rvt",
    "nch_lvt":  "nmos_lvt", "pch_lvt":  "pmos_lvt",
    "nch_hvt":  "nmos_hvt", "pch_hvt":  "pmos_hvt",
    "nch_mac":       "nmos_rvt", "pch_mac":       "pmos_rvt",
    "nch_lvt_mac":   "nmos_lvt", "pch_lvt_mac":   "pmos_lvt",
    "nch_25ud18mac": "nmos_hvt", "pch_25ud18mac": "pmos_hvt",
    "svt_nmos": "nmos_rvt", "svt_pmos": "pmos_rvt",
    "lvt_nmos": "nmos_lvt", "lvt_pmos": "pmos_lvt",
    "hvt_nmos": "nmos_hvt", "hvt_pmos": "pmos_hvt",
}

# Known PDK resistor / capacitor subcircuit type names (lowercase)
_RESISTOR_MODELS: frozenset = frozenset({
    "rppolywo", "rppolywo_m", "rppoly", "rpoly", "rpolyh", "rppolyw", "rppo",
    "poly_res",
})
_CAPACITOR_MODELS: frozenset = frozenset({
    "cfmom", "cfmom_2t", "mimcap", "nwcap", "mim", "mimcap2", "cfmom2",
    "moscap", "gatecap",
})

# Module-level cache: loaded lazily to avoid circular imports at startup
# --- Parameter resolution ------------------------------------------------
_PARAM_ASSIGN_RE = re.compile(r'([A-Za-z_][A-Za-z0-9_<>]*)\s*=\s*(\S+)')

# SPICE-standard whole-subcircuit replication key. Confirmed the ONLY
# spelling actually used on a locally-defined-subckt call anywhere in the
# corpus ("multi="/"mult=" only ever appear on passive PDK-primitive lines,
# a completely different code path — see _expand_body). Kept as an explicit
# set (not a single literal comparison) so a future netlist spelling it
# "multi="/"mult=" on a LOCAL subckt call is at least logged, not silently
# missed the way "m=" itself was for two review rounds.
_INSTANCE_MULTIPLIER_KEYS: frozenset = frozenset({"m"})

_SPICE_SUFFIXES: dict = {
    "f": 1e-15, "p": 1e-12, "n": 1e-9, "u": 1e-6,
    "m": 1e-3, "k": 1e3, "meg": 1e6, "g": 1e9,
}

# =============================================================================
# LOGGING
# =============================================================================
logger = get_logger(__name__, DEBUG)

# =============================================================================
# ALGORITHM
# =============================================================================

# --- 4b. SPICE parsing helpers ------------------------------------------------

def _join_continuations(lines: list) -> list:
    result: list = []
    for raw in lines:
        s = raw.rstrip("\n")
        stripped = s.lstrip()
        if stripped.startswith("+") and result:
            result[-1] = result[-1] + " " + stripped[1:].strip()
        else:
            result.append(s)
    return result


def _tokenise(line: str) -> list:
    tokens: list = []
    for t in line.split():
        for c in ("$", ";"):
            idx = t.find(c)
            if idx >= 0:
                t = t[:idx]
        if t:
            tokens.append(t)
    return tokens


def _kv_map(tokens: list) -> dict:
    """Lowercase-key map of every 'key=value' token; positional tokens ignored."""
    kv: dict = {}
    for t in tokens:
        if "=" in t:
            k, v = t.split("=", 1)
            kv[k.lower()] = v
    return kv


def _get_x_type(line: str) -> str | None:
    tokens = line.split()
    pos = [t for t in tokens[1:] if "=" not in t]
    return pos[-1].lower() if pos else None


# --- 4c. Numeric & parameter-scope resolution ----------------------------------

def _try_parse_spice_number(text: str) -> float | None:
    t = text.strip()
    try:
        return float(t)
    except ValueError:
        pass
    low = t.lower()
    for suffix in ("meg", "f", "p", "n", "u", "m", "k", "g"):   # "meg" before "m"
        if low.endswith(suffix) and len(low) > len(suffix):
            try:
                return float(t[: -len(suffix)]) * _SPICE_SUFFIXES[suffix]
            except ValueError:
                return None
    return None


def _parse_param_assignments(line: str) -> dict:
    body = line.split(None, 1)[1] if line.strip().lower().startswith(".param") else line
    for marker in ("$", ";"):
        idx = body.find(marker)
        if idx >= 0:
            body = body[:idx]
    return {m.group(1).lower(): m.group(2) for m in _PARAM_ASSIGN_RE.finditer(body)}


def _resolve_scalar(token, scope: dict, _depth: int = 0) -> float:
    if isinstance(token, float):
        return token
    name = token[1:-1] if token.startswith("{") and token.endswith("}") else token
    lit = _try_parse_spice_number(name)
    if lit is not None:
        return lit
    if _depth > 10:
        raise ValueError(f"parameter reference chain too deep (possible cycle): {name}")
    key = name.lower()
    if key in scope:
        return _resolve_scalar(scope[key], scope, _depth + 1)
    raise KeyError(f"unresolved parameter reference: {name}")


def _resolve_or_none(raw: str | None, scope: dict) -> float | None:
    """None on structural absence (decision #8/#9); propagates on a present-but-
    unresolvable token so the caller's per-device error handling can catch it."""
    if raw is None:
        return None
    return _resolve_scalar(raw, scope)


# --- 4d. Subcircuit definition parser -----------------------------------------

def _parse_all_subckts(lines: list) -> tuple:
    defs: OrderedDict   = OrderedDict()
    global_params: dict = {}
    in_sub = False
    name: str          = ""
    ports: list        = []
    body: list         = []
    local_params: dict = {}

    for line in lines:
        lo = line.lower().lstrip()
        if lo.startswith(".subckt"):
            parts = line.split()
            name  = parts[1].lower()
            ports = [p.lower() for p in parts[2:]]
            body  = []
            local_params = {}
            in_sub = True
        elif lo.startswith(".ends"):
            if in_sub and name:
                defs[name] = (ports, body, local_params)
            in_sub = False
            name = ""
        elif lo.startswith(".param"):
            params = _parse_param_assignments(line)
            if in_sub:
                local_params.update(params)
            else:
                global_params.update(params)
        elif in_sub:
            body.append(line)

    return defs, global_params


# --- 4e. Net mapper -----------------------------------------------------------

def _map_net(net: str, port_map: dict, prefix: str) -> str:
    lo = net.lower()
    if lo in port_map:
        return port_map[lo]
    return f"{prefix}{lo}" if prefix else lo


# --- 4f. Device line parsers --------------------------------------------------

def _parse_mosfet_line(line: str, port_map: dict, prefix: str, param_scope: dict) -> dict | None:
    tokens = _tokenise(line)
    if len(tokens) < 6:
        return None
    inst   = tokens[0].lower()
    drain  = _map_net(tokens[1], port_map, prefix)
    gate   = _map_net(tokens[2], port_map, prefix)
    source = _map_net(tokens[3], port_map, prefix)
    bulk   = _map_net(tokens[4], port_map, prefix)
    model  = tokens[5].lower()

    pdk_type = _MODEL_MAP.get(model)
    if pdk_type is None:
        ch = "nmos" if model.startswith("n") else "pmos"
        pdk_type = f"{ch}_rvt"
        logger.warning("Unknown MOSFET model '%s' → mapped to %s", model, pdk_type)

    kv = _kv_map(tokens)
    parsed_params = {
        "width":       _resolve_or_none(kv.get("w"), param_scope),
        "length":      _resolve_or_none(kv.get("l"), param_scope),
        "multiplier":  _resolve_or_none(kv.get("m"), param_scope) or 1.0,
        "num_fingers": _resolve_or_none(kv.get("nf"), param_scope) or 1.0,
    }

    return {
        "inst":          f"{prefix}{inst}",
        "pdk_type":      pdk_type,
        "device_group":  "LV" if pdk_type not in ("nmos_hvt", "pmos_hvt") else "HV",
        "terminals":     {"drain": drain, "gate": gate, "source": source, "bulk": bulk},
        "parsed_params": parsed_params,
    }


def _parse_passive_line(
    line: str, port_map: dict, prefix: str, pdk_type_out: str, param_scope: dict
) -> dict | None:
    tokens = _tokenise(line)
    if len(tokens) < 3:
        return None
    inst = tokens[0].lower()
    # Positional tokens (before any key=val): skip instance name, drop model/type (last one)
    pos = [t for t in tokens[1:] if "=" not in t]
    nets_raw = pos[:-1] if len(pos) > 1 else pos
    nets     = [_map_net(n, port_map, prefix) for n in nets_raw]
    if len(nets) < 2:
        return None
    terminals: dict = {"n1": nets[0], "n2": nets[1]}
    if len(nets) >= 3:
        terminals["substrate"] = nets[2]

    kv = _kv_map(tokens)
    width  = _resolve_or_none(kv.get("w", kv.get("wr")), param_scope)
    length = _resolve_or_none(kv.get("l", kv.get("lr")), param_scope)
    series = _resolve_or_none(kv.get("series"), param_scope) or 1.0
    if length is not None:
        length = length * series

    return {
        "inst":          f"{prefix}{inst}",
        "pdk_type":      pdk_type_out,
        "device_group":  "passive",
        "terminals":     terminals,
        "parsed_params": {"width": width, "length": length},
    }


def _safe_parse_passive(
    line: str, port_map: dict, prefix: str, pdk_type_out: str,
    param_scope: dict, subckt_name: str,
) -> dict | None:
    """Wraps _parse_passive_line: a present-but-unresolvable geometry token drops
    just this device (logged), never the whole subtree — same policy as MOSFETs."""
    try:
        return _parse_passive_line(line, port_map, prefix, pdk_type_out, param_scope)
    except (KeyError, ValueError) as exc:
        logger.warning("Skipping passive line in %r (%s): %s", subckt_name, line.strip(), exc)
        return None


# --- 4g. Hierarchy flattener --------------------------------------------------

class _ExpandCtx(NamedTuple):
    """File-constant + accumulator state threaded unchanged through the
    recursion, kept separate from the genuinely per-frame state
    (port_map, prefix, param_scope, cumulative_m) passed positionally."""
    subckt_defs: OrderedDict
    global_params: dict
    flat_devices: list
    hierarchy_map: dict
    instances: dict         # X-instance path -> subckt name, in netlist order


def _expand_body(
    body_lines: list,
    subckt_name: str,
    port_map: dict,
    prefix: str,
    param_scope: dict,
    cumulative_m: float,
    ctx: _ExpandCtx,
) -> None:
    for line in body_lines:
        lo = line.lstrip().lower()
        if not lo or lo.startswith("*") or lo.startswith("."):
            continue
        fc = lo[0]
        if _get_x_type(line) in ctx.subckt_defs:
            fc = "x"  # Spectre exports name .subckt calls freely (m05 `rr1 ... RR1`)

        if fc == "m":
            try:
                dev = _parse_mosfet_line(line, port_map, prefix, param_scope)
            except (KeyError, ValueError) as exc:
                logger.warning("Skipping MOSFET line in %r (%s): %s", subckt_name, line.strip(), exc)
                dev = None
            if dev:
                dev["parsed_params"]["multiplier"] *= cumulative_m
                ctx.flat_devices.append(dev)
                ctx.hierarchy_map[dev["inst"]] = subckt_name

        elif fc == "r":
            dev = _safe_parse_passive(line, port_map, prefix, "res_poly", param_scope, subckt_name)
            if dev:
                ctx.flat_devices.append(dev)
                ctx.hierarchy_map[dev["inst"]] = subckt_name

        elif fc == "c":
            dev = _safe_parse_passive(line, port_map, prefix, "cap_mom", param_scope, subckt_name)
            if dev:
                ctx.flat_devices.append(dev)
                ctx.hierarchy_map[dev["inst"]] = subckt_name

        elif fc == "x":
            x_type = _get_x_type(line)
            if x_type is None:
                continue
            if x_type in _RESISTOR_MODELS:
                dev = _safe_parse_passive(line, port_map, prefix, "res_poly", param_scope, subckt_name)
                if dev:
                    ctx.flat_devices.append(dev)
                    ctx.hierarchy_map[dev["inst"]] = subckt_name
            elif x_type in _CAPACITOR_MODELS:
                dev = _safe_parse_passive(line, port_map, prefix, "cap_mom", param_scope, subckt_name)
                if dev:
                    ctx.flat_devices.append(dev)
                    ctx.hierarchy_map[dev["inst"]] = subckt_name
            elif x_type in ctx.subckt_defs:
                tokens    = _tokenise(line)
                inst_name = tokens[0].lower()
                pos_nets  = [
                    _map_net(t, port_map, prefix)
                    for t in tokens[1:] if "=" not in t
                ][:-1]
                override_tokens = [t for t in tokens[1:] if "=" in t]
                child_ports, child_body, child_local_params = ctx.subckt_defs[x_type]
                n = min(len(child_ports), len(pos_nets))
                if n < len(child_ports):
                    logger.warning(
                        "Port mismatch expanding '%s' (%d/%d ports)",
                        x_type, len(pos_nets), len(child_ports),
                    )
                child_port_map = dict(zip(child_ports[:n], pos_nets[:n]))
                child_scope    = {**ctx.global_params, **child_local_params}
                child_cumulative_m    = cumulative_m
                multiplier_unresolved = False

                for tok in override_tokens:
                    k, v = tok.split("=", 1)
                    k_lo = k.lower()
                    try:
                        resolved = _resolve_scalar(v, param_scope)
                    except (KeyError, ValueError) as exc:
                        if k_lo in _INSTANCE_MULTIPLIER_KEYS:
                            # Round-3 fix (decision #10): unlike an ordinary named
                            # override, nothing ever looks this up except this
                            # expansion step itself — silently continuing would mean
                            # assuming "no replication" for a value the netlist
                            # explicitly specified as something else.
                            logger.warning(
                                "Instance multiplier %s=%s on %r could not be resolved (%s) — "
                                "skipping this instance's subtree instead of guessing its "
                                "replication count", k, v, inst_name, exc)
                            multiplier_unresolved = True
                            break
                        # Round-2 fix (decision #6): an ordinary override that fails
                        # to resolve must not abort the whole subtree.
                        logger.warning(
                            "Override %s=%s on %r could not be resolved (%s) — "
                            "child keeps its own default for %s", k, v, inst_name, exc, k)
                        continue
                    child_scope[k_lo] = resolved
                    if k_lo in _INSTANCE_MULTIPLIER_KEYS:
                        child_cumulative_m *= resolved
                    elif k_lo in ("multi", "mult"):
                        # Canary (round-3 hardening): never seen on a local-subckt
                        # call in the current corpus — surface it instead of
                        # silently treating it as an ordinary unused named param.
                        logger.warning(
                            "Override %s=%s on %r looks like an instance-multiplier spelling "
                            "but isn't in _INSTANCE_MULTIPLIER_KEYS — treated as an ordinary "
                            "(likely unused) named parameter; verify this is intended", k, v, inst_name)

                if multiplier_unresolved:
                    continue  # next line in body_lines — do not expand with an unknown replication count

                ctx.instances[f"{prefix}{inst_name}"] = x_type
                _expand_body(
                    child_body, x_type, child_port_map, f"{prefix}{inst_name}.",
                    child_scope, child_cumulative_m, ctx,
                )
            else:
                logger.warning("Unknown X-instance type '%s' in '%s'", x_type, subckt_name)


def parse_and_flatten(path: str, instances: dict | None = None) -> tuple:
    """(top_ports, flat_devices, hierarchy_map). `instances`, if given, is filled
    with {X-instance path: subckt name} in netlist order, "" -> the top subckt."""
    with open(path, encoding="utf-8", errors="replace") as fh:
        raw = fh.readlines()

    joined  = _join_continuations(raw)
    cleaned: list = []
    for line in joined:
        s = line.strip()
        if not s or s.startswith("*") or s.startswith("//"):
            continue
        for marker in ("$", ";"):
            idx = s.find(marker)
            if idx > 0:
                s = s[:idx].strip()
        if s:
            cleaned.append(s)

    subckt_defs, global_params = _parse_all_subckts(cleaned)
    if not subckt_defs:
        raise ValueError(f"No .subckt definitions found in {path}")

    top_name = list(subckt_defs.keys())[-1]
    top_ports, top_body, top_local_params = subckt_defs[top_name]
    logger.info("Top-level subckt '%s' (%d ports)", top_name, len(top_ports))

    flat_devices: list  = []
    hierarchy_map: dict = {}
    instances  = {} if instances is None else instances
    instances[""] = top_name
    ctx        = _ExpandCtx(subckt_defs, global_params, flat_devices, hierarchy_map, instances)
    root_scope = {**global_params, **top_local_params}
    _expand_body(top_body, top_name, {}, "", root_scope, 1.0, ctx)
    logger.info("Flattened to %d devices", len(flat_devices))

    return list(top_ports), flat_devices, hierarchy_map




# --- Back end --------------------------------------------------------------------

def _load_011():
    """011's block generator (wmi_generate_netlist_blocks) until 011 is removed (D1, round 3)."""
    spec = importlib.util.spec_from_file_location("g011_backend", _GEN011)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Backend:
    def __init__(self, pdk_name: str, params_paths=()):
        if params_paths:
            raise ValueError("gpdk090: --params is a pdk.json option")
        with open(_PDK_DIR / "gpdk090_tech_simple.json", encoding="utf-8") as f:
            tech_data = json.load(f)
        with open(_PDK_DIR / "gpdk090_device_rules.json", encoding="utf-8") as f:
            device_rules = json.load(f)
        self.tech_file = {**tech_data, **device_rules}
        with open(_PDK_DIR / "generation_config.json", encoding="utf-8") as f:
            self.config = json.load(f)
        self.technology = self.tech_file["technology_info"]["name"]
        self.generation_params = {"random_sizes": False}

    def read(self, path: Path, instances: dict) -> tuple:
        top_ports, devices, hierarchy_map = parse_and_flatten(str(path), instances)
        if not devices:
            raise ValueError(f"No devices found in {path.name}")
        return top_ports, devices, hierarchy_map

    def resume(self, data: dict) -> None:
        """.read() keeps no state."""

    def blocks(self, devices: list, top_ports: list, hierarchy_map: dict, seed: int) -> tuple:
        return _load_011().wmi_generate_netlist_blocks(devices, self.tech_file, self.config, seed, top_ports,
                                                       hierarchy_map)

    def structures(self, groups: list, blocks: list, sym_constraints: dict, top_ports: list,
                   placement_config: dict) -> tuple:
        """Every group is buildable: a group without matching variants is placed as its blocks."""
        return gpdk090_group_variants(groups, blocks, placement_config), []

    def extras(self, instances: dict) -> dict:
        return {"instances": instances}
