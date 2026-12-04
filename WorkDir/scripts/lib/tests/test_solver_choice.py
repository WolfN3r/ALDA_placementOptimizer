"""
--solver reaches every MILP of a run, not only the ILP placer (plan klayout_plugin/P01; user 2026-12-04:
"--solver highs runs highs solver everywhere"). Before: SA/PSO/... runs had no SolverParams, so their
pin ILP used "auto" and ran on Gurobi on a licensed machine.
"""
import milp
import solver_picker
from pipeline import OptimizationPipeline, build_default_registry
from sa_optimizer import SAConfig, SimulatedAnnealingOptimizer
import test_placement_engine as T


def _record_solves(monkeypatch):
    calls = []
    real_highs = milp._solve_highs

    def highs(*a, **k):
        calls.append("highs")
        return real_highs(*a, **k)

    def gurobi(*a, **k):
        calls.append("gurobi")
        raise AssertionError("Gurobi must not run with --solver highs")

    monkeypatch.setattr(milp, "gurobi_licensed", lambda: True)   # "auto" would pick Gurobi
    monkeypatch.setattr(milp, "_solve_highs", highs)
    monkeypatch.setattr(milp, "_solve_gurobi", gurobi)
    return calls


def test_sa_run_pin_ilp_uses_the_chosen_backend(monkeypatch):
    calls = _record_solves(monkeypatch)
    topo_cls = next(t for t, o in build_default_registry().supported_pairs()
                    if o is SimulatedAnnealingOptimizer)
    res = OptimizationPipeline(topo_cls, SimulatedAnnealingOptimizer, sa_config=SAConfig(max_iterations=300),
                               solver_backend="highs").run(T._blocks(), T.NETS)
    assert res.status == "success", res.error_message
    assert calls and set(calls) == {"highs"}


def test_solver_picker_passes_the_backend_to_every_pipeline(monkeypatch):
    seen = []

    class _Capture:
        def __init__(self, *a, solver_backend=None, **k):
            seen.append(solver_backend)

        def run(self, *a, **k):
            return None

    monkeypatch.setattr(solver_picker, "OptimizationPipeline", _Capture)
    picker = solver_picker.SolverPicker(solver_backend="highs")
    for t_cls, o_cls in build_default_registry().supported_pairs():
        picker._run_one(t_cls, o_cls, {}, [], "random")
    assert seen and set(seen) == {"highs"}
