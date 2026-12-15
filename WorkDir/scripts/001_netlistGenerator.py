#!/usr/bin/env python3
"""
Random sky130A netlist for runs without a netlist (replaces 001_L1blocksGenerator; plan
single_pass_device_generation.md D5). Building blocks the symmetry detector finds: diff pairs
(mdp<k>a/b: shared tail t<k>, gates on the ports inp<k>/inn<k>), current mirrors (mcm<k>a/b:
a is diode-connected on g<k>, sources on the rail) and single devices (ms<k>); the other drains,
gates and sources are wired at random into signal nets of >= 2 terminals. Pair probability and
net density from WorkDir/myPDK/generation_config.json; every device at its default l/w of
devices_sky130A.json, one finger (sizes come from 013's step [R], --random-sizes).

Input:   num_devices, seed
Output:  WorkDir/#Netlists/generated/r_s{seed}_n{N}.sp

Standalone:  python 001_netlistGenerator.py <num_devices> <seed>
Pipeline:    run(num_devices, seed) -> path of the written netlist (main.py, then 013)
"""

# =============================================================================
# 1. IMPORTS
# =============================================================================
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "lib"))
from log_setup import get_logger
from pdk_cells import load_devices
from pdk_detect import DEFAULT_PDK

# =============================================================================
# 2. CONSTANTS
# =============================================================================
DEBUG = False

_PDK_DIR = Path(__file__).parent.parent / "myPDK"
OUT_DIR = Path(__file__).parent.parent / "#Netlists" / "generated"

DEVICE_TYPES = ["sky130_fd_pr__nfet_01v8", "sky130_fd_pr__nfet_01v8_lvt", "sky130_fd_pr__pfet_01v8",
                "sky130_fd_pr__pfet_01v8_lvt", "sky130_fd_pr__pfet_01v8_hvt"]   # the 1.8 V FETs
PAIR_KINDS = ("dp", "cm")
VDD, VSS = "vdd", "vss"
SINGLE_SOURCE_ON_RAIL = 0.5     # probability a single device's source is its rail

# =============================================================================
# 3. LOGGING
# =============================================================================
logger = get_logger(__name__, DEBUG)

# =============================================================================
# 4. ALGORITHM
# =============================================================================

def _wire(open_terms: list, n_nets: int, rng: random.Random) -> list:
    """open_terms ((device, terminal, pair key or None)) into n_nets nets of >= 2 terminals;
    a net takes at most one terminal of each pair, so a pair's own drains never short."""
    ok = lambda net, t: t[2] is None or all(o[2] != t[2] for o in net)
    nets: list = [[] for _ in range(n_nets)]
    for t in open_terms:
        cands = [i for i, net in enumerate(nets) if len(net) < 2 and ok(net, t)] or \
                [i for i, net in enumerate(nets) if ok(net, t)]
        if cands:
            nets[rng.choice(cands)].append(t)
        else:
            nets.append([t])
    singles = [net for net in nets if len(net) == 1]
    nets = [net for net in nets if len(net) >= 2]
    for (t,) in singles:
        nets[rng.choice([i for i, net in enumerate(nets) if ok(net, t)])].append(t)
    return nets


def netlist(num_devices: int, seed: int) -> str:
    rng = random.Random(seed)
    config = json.loads((_PDK_DIR / "generation_config.json").read_text(encoding="utf-8"))
    sizes = {m: {p["name"]: p["default"] for p in load_devices(DEFAULT_PDK)["devices"][m]["params"]}
             for m in DEVICE_TYPES}
    pair_prob = config["symmetry"]["pair_probability"]

    devices: list = []      # [name, {terminal: net or None}, model]
    pairs: dict = {}        # device name -> pair key
    ports = [VDD, VSS]
    k = 0
    while len(devices) < num_devices:
        model = rng.choice(DEVICE_TYPES)
        rail = VSS if "__nfet" in model else VDD
        if num_devices - len(devices) >= 2 and rng.random() < pair_prob:
            kind = rng.choice(PAIR_KINDS)
            if kind == "dp":
                ports += [f"inp{k}", f"inn{k}"]
                pins = [{"drain": None, "gate": f"inp{k}", "source": f"t{k}"},
                        {"drain": None, "gate": f"inn{k}", "source": f"t{k}"}]
            else:
                pins = [{"drain": f"g{k}", "gate": f"g{k}", "source": rail},
                        {"drain": None, "gate": f"g{k}", "source": rail}]
            for half, p in zip("ab", pins):
                devices.append([f"m{kind}{k}{half}", dict(p, bulk=rail), model])
                pairs[devices[-1][0]] = (kind, k)
        else:
            source = rail if rng.random() < SINGLE_SOURCE_ON_RAIL else None
            devices.append([f"ms{k}", {"drain": None, "gate": None, "source": source, "bulk": rail}, model])
        k += 1

    open_terms = [(i, t, pairs.get(d[0])) for i, d in enumerate(devices) for t, net in d[1].items() if net is None]
    rng.shuffle(open_terms)
    n_nets = max(1, min(int(config["netlist"]["density"] * num_devices), len(open_terms) // 2))
    for j, net in enumerate(_wire(open_terms, n_nets, rng) if len(open_terms) >= 2 else []):
        for i, t, _ in net:
            devices[i][1][t] = f"n{j}"
    for i, t, _ in open_terms[:1] if len(open_terms) == 1 else []:
        devices[i][1][t] = "out"
        ports.append("out")

    name = f"r_s{seed}_n{num_devices}"
    lines = [f"* random {DEFAULT_PDK} netlist: {num_devices} devices, seed {seed} (001_netlistGenerator.py)",
             f".subckt {name} {' '.join(ports)}"]
    for dev, pins, model in devices:
        s = sizes[model]
        lines.append(f"X{dev} {pins['drain']} {pins['gate']} {pins['source']} {pins['bulk']} {model} "
                     f"L={s['l']} W={s['w']} nf=1 mult=1 m=1")
    lines.append(f".ends {name}")
    return "\n".join(lines) + "\n"


# =============================================================================
# 5. ENTRY POINT
# =============================================================================

def run(num_devices: int, seed: int) -> Path:
    if num_devices < 1:
        raise ValueError(f"run: num_devices must be >= 1, got {num_devices}")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / f"r_s{seed}_n{num_devices}.sp"
    path.write_text(netlist(num_devices, seed), encoding="utf-8")
    logger.info("Random netlist: %s", path)
    return path


def main_standalone() -> None:
    if len(sys.argv) != 3:
        logger.error("Usage: 001_netlistGenerator.py <num_devices> <seed>")
        sys.exit(1)
    try:
        run(int(sys.argv[1]), int(sys.argv[2]))
    except ValueError as exc:
        logger.error("%s", exc)
        sys.exit(1)


if __name__ == "__main__":
    main_standalone()
