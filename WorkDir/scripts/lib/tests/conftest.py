"""
Test bootstrap: scripts/lib modules are flat files imported by bare name
(e.g. `import cost_evaluator`), not a package — mirrors the sys.path setup
already used by scripts/101_placementOptimizer.py.

Tests marked `corpus` (the long #Netlists placement run) are deselected unless
selected with `-m corpus`.
"""
import json
import sys
from pathlib import Path

import pytest

LIB_DIR = Path(__file__).resolve().parents[1]
if str(LIB_DIR) not in sys.path:
    sys.path.insert(0, str(LIB_DIR))


@pytest.fixture(scope="module")
def nodes():
    """(netlist, mode) -> (blocks, nets, sym_groups) as 101 hands them to the ILP."""
    import importlib.util
    from functools import lru_cache
    scripts = Path(__file__).resolve().parents[2]

    def load(f):
        spec = importlib.util.spec_from_file_location("w_" + f[:3], scripts / f)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    g013, o101 = (load(f) for f in ("013_deviceGenerator.py", "101_placementOptimizer.py"))
    o101.WARMUP_N_RUNS, o101.RUN_MODE = 0, ""
    o101.TOPOLOGY, o101.OPTIMIZER = "SequencePairTopology", "SimulatedAnnealingOptimizer"

    @lru_cache(maxsize=None)
    def build(net, mode):
        import pipeline
        path = str(next((scripts.parent / "#Netlists").glob(net + "_*.sp")))
        data = g013.run(path, 1, "sky130" if net.startswith("sky") else "gpdk090", (), mode)
        got = {}

        class Stop(Exception):
            pass

        def capture(self, blocks, nets, **k):
            got["x"] = (blocks, nets, self._sym_groups)
            raise Stop
        mp = pytest.MonkeyPatch()
        mp.setattr(pipeline.OptimizationPipeline, "run", capture)
        try:
            o101.optimize(json.loads(json.dumps(data)))
        except Stop:
            pass
        finally:
            mp.undo()
        return got["x"]
    return build


@pytest.fixture(params=["highs", "gurobi"])
def backend(request):
    """MILP backend; the Gurobi case is skipped without gurobipy or a full licence."""
    import milp
    if request.param == "gurobi" and not milp.gurobi_licensed():
        pytest.skip("no gurobipy or no full Gurobi licence")
    return request.param


def pytest_configure(config):
    config.addinivalue_line("markers", "corpus: rest of the #Netlists placement corpus (slow); run with -m corpus")


def pytest_collection_modifyitems(config, items):
    if "corpus" in (config.getoption("-m") or ""):
        return
    slow = [i for i in items if "corpus" in i.keywords]
    if slow:
        config.hook.pytest_deselected(items=slow)
        items[:] = [i for i in items if "corpus" not in i.keywords]
