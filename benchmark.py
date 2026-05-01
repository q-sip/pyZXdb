"""Small benchmark suite for pyzxdb backends.

Times a few common graph operations against each available backend.
Database-backed backends (age, neo4j, memgraph) require their respective
containers to be running (see compose.yaml); they are skipped if the
connection fails.

Run with:
    python benchmark.py
    python benchmark.py --backends vanilla,age
    python benchmark.py --sizes small,medium
"""

from __future__ import annotations

import argparse
import statistics
import sys
import time
import traceback
from typing import Callable, Dict, List, Optional, Tuple

import pyzx
from pyzx.utils import EdgeType, VertexType

ALL_BACKENDS = ["vanilla", "age", "neo4j", "memgraph"]

SIZES: Dict[str, Tuple[int, int]] = {
    "small": (3, 15),
    "medium": (5, 40),
    "large": (8, 100),
}


def _time(fn: Callable[[], None], repeats: int = 3) -> Tuple[float, float]:
    """Run fn `repeats` times, return (mean_seconds, stdev_seconds)."""
    samples: List[float] = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        fn()
        samples.append(time.perf_counter() - t0)
    if len(samples) > 1:
        return statistics.mean(samples), statistics.stdev(samples)
    return samples[0], 0.0


def _make_graph(backend: str):
    if backend == "vanilla":
        return pyzx.Graph()
    import pyzx_db_addon
    return pyzx_db_addon.create_graph(backend)


def _force(backend: str):
    if backend == "vanilla":
        return []
    import pyzx_db_addon
    return pyzx_db_addon.force_backend(backend)


def _restore(backend: str, undo) -> None:
    if backend == "vanilla":
        return
    import pyzx_db_addon
    pyzx_db_addon.restore_backend(undo)


def bench_add_vertices(backend: str, n: int) -> Tuple[float, float]:
    def op() -> None:
        g = _make_graph(backend)
        for i in range(n):
            g.add_vertex(VertexType.Z, qubit=i % 4, row=i)
    return _time(op)


def bench_add_edges(backend: str, n: int) -> Tuple[float, float]:
    def op() -> None:
        g = _make_graph(backend)
        verts = [g.add_vertex(VertexType.Z, qubit=i % 4, row=i) for i in range(n)]
        for a, b in zip(verts, verts[1:]):
            g.add_edge((a, b), EdgeType.SIMPLE)
    return _time(op)


def bench_cliffordT_full_reduce(backend: str, qubits: int, gates: int) -> Tuple[float, float]:
    def op() -> None:
        g = pyzx.generate.cliffordT(qubits, gates)
        pyzx.simplify.full_reduce(g)
    return _time(op, repeats=2)


def run_backend(backend: str, sizes: List[str]) -> Optional[Dict[str, Dict[str, Tuple[float, float]]]]:
    print(f"\n=== {backend} ===", flush=True)
    try:
        undo = _force(backend)
    except Exception as e:
        print(f"  setup failed: {type(e).__name__}: {e}")
        return None

    results: Dict[str, Dict[str, Tuple[float, float]]] = {}
    try:
        for size in sizes:
            qubits, gates = SIZES[size]
            n_vertices = max(qubits * 4, gates // 2)
            results[size] = {}
            try:
                results[size]["add_vertices"] = bench_add_vertices(backend, n_vertices)
                print(f"  {size} add_vertices x{n_vertices}: {results[size]['add_vertices'][0]*1000:.2f} ms")
            except Exception as e:
                print(f"  {size} add_vertices failed: {type(e).__name__}: {e}")
            try:
                results[size]["add_edges"] = bench_add_edges(backend, n_vertices)
                print(f"  {size} add_edges x{n_vertices-1}: {results[size]['add_edges'][0]*1000:.2f} ms")
            except Exception as e:
                print(f"  {size} add_edges failed: {type(e).__name__}: {e}")
            try:
                results[size]["full_reduce"] = bench_cliffordT_full_reduce(backend, qubits, gates)
                print(f"  {size} cliffordT({qubits},{gates}) + full_reduce: {results[size]['full_reduce'][0]*1000:.2f} ms")
            except Exception as e:
                print(f"  {size} cliffordT/full_reduce failed: {type(e).__name__}: {e}")
                traceback.print_exc()
    finally:
        _restore(backend, undo)
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backends", default=",".join(ALL_BACKENDS),
                        help=f"comma-separated subset of {ALL_BACKENDS}")
    parser.add_argument("--sizes", default=",".join(SIZES.keys()),
                        help=f"comma-separated subset of {list(SIZES.keys())}")
    args = parser.parse_args()

    backends = [b.strip() for b in args.backends.split(",") if b.strip()]
    sizes = [s.strip() for s in args.sizes.split(",") if s.strip()]

    all_results: Dict[str, Optional[Dict[str, Dict[str, Tuple[float, float]]]]] = {}
    for backend in backends:
        all_results[backend] = run_backend(backend, sizes)

    print("\n--- summary (mean ms) ---")
    header = f"{'backend':<10}" + "".join(f" | {size+' '+op:<22}" for size in sizes for op in ("add_v", "add_e", "full_reduce"))
    print(header)
    for backend, res in all_results.items():
        if res is None:
            print(f"{backend:<10} | (skipped)")
            continue
        row = f"{backend:<10}"
        for size in sizes:
            for op in ("add_vertices", "add_edges", "full_reduce"):
                v = res.get(size, {}).get(op)
                row += f" | {(v[0]*1000 if v else float('nan')):>20.2f} "
        print(row)

    return 0


if __name__ == "__main__":
    sys.exit(main())
