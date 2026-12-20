"""
MILP layer (lib/milp.py) on both backends — tests approved 2026-12-04 (plan klayout_plugin/P01).

Expected values are hand calculations, given next to each model.
"""
import random
import sys
import time

import pytest

import milp


def _solve(m, backend, **kw):
    kw.setdefault("time_limit", 10.0)
    kw.setdefault("mip_gap", 0.0)
    return m.solve(backend, **kw)


def test_binary_knapsack(backend):
    # max 5a + 4b + 3c, 2a + 3b + c <= 5: {a,b} weight 5 value 9 > {a,c} 8 > {b,c} 7; all three weigh 6
    m = milp.Model("knapsack")
    a, b, c = (m.add_var(kind="B", name=n) for n in "abc")
    m.add_constr(2 * a + 3 * b + c <= 5)
    m.minimize(-(5 * a + 4 * b + 3 * c))
    res = _solve(m, backend)
    assert res.status == "optimal"
    assert res.objective == pytest.approx(-9.0, abs=1e-6)
    assert [round(res.value(v)) for v in (a, b, c)] == [1, 1, 0]


def test_expressions_equality_and_ge(backend):
    # min x + y, x + 2y >= 4, x - y == 1: x = 1 + y, 1 + 3y >= 4 -> y = 1, x = 2, objective 3
    m = milp.Model("lp")
    x = m.add_var(name="x")
    y = m.add_var(ub=10.0, name="y")
    m.add_constr(x + 2 * y >= 4, name="cover")
    m.add_constr(x - y == 1, name="link")
    m.minimize(milp.quicksum([x, y]))
    res = _solve(m, backend)
    assert res.status == "optimal"
    assert (res.value(x), res.value(y), res.objective) == pytest.approx((2.0, 1.0, 3.0), abs=1e-6)


def test_infeasible_model(backend):
    m = milp.Model("infeasible")
    x = m.add_var(kind="I", name="x")
    m.add_constr(x >= 2)
    m.add_constr(x <= 1)
    m.minimize(x)
    res = _solve(m, backend)
    assert res.status == "infeasible"
    assert res.objective is None


def test_time_limit_is_kept(backend):
    # market split (Cornuéjols & Dawande 1999): equality knapsacks that B&B cannot close quickly
    rnd = random.Random(1)
    m = milp.Model("market_split")
    xs = [m.add_var(kind="B", name=f"x{j}") for j in range(40)]
    for i in range(4):
        coef = [rnd.randint(0, 99) for _ in xs]
        m.add_constr(milp.quicksum(c * v for c, v in zip(coef, xs)) == sum(coef) // 2)
    m.minimize(milp.LinExpr())
    t = time.perf_counter()
    _solve(m, backend, time_limit=1.0)
    assert time.perf_counter() - t <= 2.0


def test_last_solution_callback_is_the_result(backend):
    rnd = random.Random(2)
    m = milp.Model("knapsack30")
    xs = [m.add_var(kind="B", name=f"x{j}") for j in range(30)]
    m.add_constr(milp.quicksum(rnd.randint(5, 30) * v for v in xs) <= 150)
    m.minimize(-milp.quicksum(rnd.randint(5, 30) * v for v in xs))
    seen = []
    res = _solve(m, backend, on_solution=lambda obj, values: seen.append((obj, values[xs[0].index])))
    assert res.status == "optimal"
    assert seen, "no solution callback"
    assert seen[-1][0] == pytest.approx(res.objective, abs=1e-6)


# ── backend choice (auto) ─────────────────────────────────────────────────────

def test_auto_is_highs_without_gurobipy(monkeypatch):
    monkeypatch.setitem(sys.modules, "gurobipy", None)     # import gurobipy -> ImportError
    milp.gurobi_licensed.cache_clear()
    try:
        assert milp.resolve_backend("auto") == "highs"
    finally:
        milp.gurobi_licensed.cache_clear()


class _TrialEnv:
    """pip's size-limited trial licence: LicenseID 0 (seen 2026-12-04 with no gurobi.lic)."""
    def __init__(self, *a, **k):
        pass

    def getParam(self, name):
        return 0

    def dispose(self):
        pass


def test_auto_is_highs_with_size_limited_licence(monkeypatch):
    gp = pytest.importorskip("gurobipy")
    monkeypatch.setattr(gp, "Env", _TrialEnv)
    milp.gurobi_licensed.cache_clear()
    try:
        assert milp.resolve_backend("auto") == "highs"
    finally:
        milp.gurobi_licensed.cache_clear()


def test_explicit_gurobi_is_never_switched_to_highs(monkeypatch):
    gp = pytest.importorskip("gurobipy")
    monkeypatch.setattr(gp, "Env", _TrialEnv)
    milp.gurobi_licensed.cache_clear()
    try:
        assert milp.resolve_backend("gurobi") == "gurobi"
    finally:
        milp.gurobi_licensed.cache_clear()


_THREADS_SCRIPT = """
import milp
m = milp.Model("knapsack")
a, b, c = (m.add_var(kind="B", name=n) for n in "abc")
m.add_constr(2 * a + 3 * b + c <= 5)
m.minimize(-(5 * a + 4 * b + 3 * c))
for t in (None, 2, 3):
    res = m.solve("highs", time_limit=10.0, mip_gap=0.0, threads=t)
    print(t, res.status, res.objective)
"""


def test_highs_threads_change_between_solves():
    """Regression OPEN-073: every ILP after a pin-optimizer solve was "infeasible" on machines whose
    CPU count differs from SolverParams.threads (CI runners); cause: HiGHS fixes its thread scheduler
    at the first solve of a process, a later solve with another `threads` value makes run() return
    kError, and _solve_highs reported that as infeasible. Own process: the scheduler is per process.
    Same knapsack as test_binary_knapsack: objective -9."""
    import subprocess
    from pathlib import Path
    p = subprocess.run([sys.executable, "-c", _THREADS_SCRIPT], capture_output=True, text=True,
                       timeout=120, cwd=Path(milp.__file__).parent)
    assert p.returncode == 0, p.stderr
    assert p.stdout.split("\n")[:3] == ["None optimal -9.0", "2 optimal -9.0", "3 optimal -9.0"]
