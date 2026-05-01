# Benchmarks

Small, runnable benchmarks comparing the four backends supported by `pyzxdb`:

- **vanilla** — stock in-memory `pyzx.Graph`
- **age** — Apache AGE on PostgreSQL
- **neo4j** — Neo4j (Cypher over Bolt)
- **memgraph** — Memgraph (Cypher over Bolt)

The goal is not absolute performance numbers — the database backends pay round-trip and persistence costs that `vanilla` does not — but to give a *rough order-of-magnitude feel* for the cost of using each backend, and to expose obvious regressions when changes are made.

## What's measured

For each backend and each size, the benchmark times three operations:

| Operation | What it does |
|---|---|
| `add_vertices` | Create an empty graph, then add *N* Z-spider vertices one at a time. |
| `add_edges` | Create an empty graph, add *N* vertices, then add a path of *N − 1* SIMPLE edges between them. |
| `full_reduce` | Generate a random `cliffordT(qubits, gates)` circuit and run `pyzx.simplify.full_reduce` on it end-to-end. |

Sizes:

| Size | qubits | gates | derived `N` (vertices/edges) |
|---|---|---|---|
| `small` | 3 | 15 | 12 |
| `medium` | 5 | 40 | 20 |
| `large` | 8 | 100 | 50 |

Each operation is repeated 2–3 times and the mean wall-clock time is reported.

## How to run

The benchmark script is `benchmark.py` at the repo root.

```bash
# vanilla only — no databases needed
python benchmark.py --backends vanilla

# only the small/medium sizes
python benchmark.py --sizes small,medium

# everything (requires docker compose --profile all up)
python benchmark.py
```

To run the database-backed benchmarks, start the corresponding containers first:

```bash
docker compose --profile all up -d
```

and export the connection environment variables expected by each backend (defaults shown below match `compose.yaml`):

```bash
export DB_HOST=localhost DB_PORT=5432
export POSTGRES_DB=postgres POSTGRES_USER=postgres POSTGRES_PASSWORD=postgres
export DB_URI_NEO4J=bolt://localhost:7688 DB_USER_NEO4J=neo4j DB_PASSWORD_NEO4J=password
export MEMGRAPH_URI=bolt://localhost:7687 DB_USER_MEMGRAPH=memgraph DB_PASSWORD_MEMGRAPH=memgraph
```

## Reference results

Single-machine run, mean wall-clock milliseconds, lower is better. These numbers are illustrative — they will vary substantially with hardware, container resource limits, and database state. They are useful as a rough baseline and to spot regressions, not as cross-system comparisons.

### `small` — cliffordT(3, 15), 12 vertices

| backend  | add_vertices (ms) | add_edges (ms) | full_reduce (ms) |
|----------|------------------:|---------------:|-----------------:|
| vanilla  |              0.02 |           0.02 |             1.13 |
| age      |             31.64 |          45.71 |          1844.58 |
| neo4j    |            454.47 |         249.43 |          5348.43 |
| memgraph |             18.26 |          27.46 |          3438.70 |

### `medium` — cliffordT(5, 40), 20 vertices

| backend  | add_vertices (ms) | add_edges (ms) | full_reduce (ms) |
|----------|------------------:|---------------:|-----------------:|
| vanilla  |              0.01 |           0.01 |             1.79 |
| age      |             35.56 |          65.31 |          7304.95 |
| neo4j    |            140.65 |         177.38 |         21773.19 |
| memgraph |             23.26 |          44.11 |         22677.18 |

### `large` — cliffordT(8, 100), 50 vertices (vanilla only)

| backend  | add_vertices (ms) | add_edges (ms) | full_reduce (ms) |
|----------|------------------:|---------------:|-----------------:|
| vanilla  |              0.02 |           0.03 |             7.07 |

The `large` size for the database backends is intentionally not pre-populated here — `full_reduce` over a graph backed by a network round-trip per primitive scales poorly, and the run time is dominated by I/O, not algorithmic work. Run it locally if you need numbers for your hardware.

## Reading the numbers

A few qualitative takeaways from the reference run above:

- The database backends are **two to four orders of magnitude slower** than vanilla on operations that PyZX expects to be O(1) in memory. This is expected: each `add_vertex` becomes a network round-trip and a write to durable storage.
- `full_reduce` amplifies that cost because it issues many small reads/writes per rewrite step. The slowdown is not a constant factor — it grows with graph size.
- Differences between AGE, Neo4j, and Memgraph reflect protocol and engine overhead more than they reflect graph-database performance ceilings. Memgraph (in-memory) wins on cheap individual operations; AGE wins on `full_reduce` here largely because of how its driver batches statements.
- These backends are useful when you need **persistence, querying, or cross-process sharing** of ZX-diagrams — not when you need raw simplification throughput.

## Reproducibility notes

- The benchmark uses `time.perf_counter` and a small number of repeats (2–3); it is not statistically rigorous. For tighter measurements, increase `repeats` in `benchmark.py` and run on an otherwise idle machine.
- Each `cliffordT(qubits, gates)` call generates a fresh random circuit, so `full_reduce` numbers across runs will not be identical even on the same hardware.
- Database state is not cleared between operations within a run; cold-start numbers (first call after container start) will be slower than the steady-state numbers shown here.
