"""
pcell.set_pdk_roots must reach worker processes (ILP warmups run in spawned processes).

Regression OPEN-059: with the PDK only in a --pdk-root folder every ILP warmup failed
("load_pdk: no sky130/pdk.json in …/WorkDir/pdk") and exhaustive runs dropped from 9 to 5;
cause: PDK_ROOTS is a module global, a spawned worker re-imports pcell with the default
search path. Expected value by construction: the folder set in the parent is the first root.
"""
import multiprocessing as mp
import os

import pcell

ENV_ROOTS = "ALDA_PDK_ROOTS"     # pcell.ENV_ROOTS (literal, so the test fails the same way without it)


def _child_roots(_):
    import pcell as child_pcell
    return [str(r) for r in child_pcell.PDK_ROOTS]


def test_spawned_worker_sees_pdk_roots(tmp_path):
    (tmp_path / "userpdk" / "pdk.json").parent.mkdir()
    (tmp_path / "userpdk" / "pdk.json").write_text("{}", encoding="utf-8")
    saved_roots, saved_env = list(pcell.PDK_ROOTS), os.environ.get(ENV_ROOTS)
    try:
        pcell.set_pdk_roots([tmp_path])
        with mp.get_context("spawn").Pool(1) as pool:
            roots = pool.map(_child_roots, [0])[0]
        assert roots[0] == str(tmp_path.resolve())
        assert roots == [str(r) for r in pcell.PDK_ROOTS]
    finally:
        pcell.PDK_ROOTS[:] = saved_roots
        if saved_env is None:
            os.environ.pop(ENV_ROOTS, None)
        else:
            os.environ[ENV_ROOTS] = saved_env
