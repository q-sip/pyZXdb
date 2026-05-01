# Welcome to Q-SIP

The purpose of this project is to implement database backends to [PyZX](https://github.com/zxcalc/pyzx).
It uses PyZX as a dependency, and tries to route and reimplement the few pieces of logic needed so that all calculations would eventually occur inside a database.
The benefit of this is increased speed of computation (if the DB is well optimized) compared to vanilla PyZX and storing multiple graphs.

**Currently supported backends**


|Backend | status | info |
|--------|--------|------------|
|Neo4j  | ✅ | not actively worked on|
|memgraph|✅ | not actively worked on|
|Postgres/age| ✅ | not actively worked on|

The main idea is that the software would be used like PyZX in the most part.
All the queries are easily available to users and researchers to try and modify to A) optimize and B) make valid in case they have any bugs.

The project is a work in progress, and any contributions are of course welcome.

## Quick start

Once the package and a database are running (see [User](user.md) for the full walkthrough):

```python
import pyzx
import pyzx_db_addon
from pyzx.utils import VertexType, EdgeType

# Route every PyZX call through Apache AGE
undo = pyzx_db_addon.force_backend("age")
try:
    g = pyzx_db_addon.create_graph("age")
    v0 = g.add_vertex(VertexType.Z, qubit=0, row=0)
    v1 = g.add_vertex(VertexType.X, qubit=0, row=1)
    g.add_edge((v0, v1), EdgeType.SIMPLE)

    g_rand = pyzx.generate.cliffordT(3, 15)
    pyzx.simplify.full_reduce(g_rand)
    print(g_rand.num_vertices(), "vertices,", g_rand.num_edges(), "edges")
finally:
    pyzx_db_addon.restore_backend(undo)
```

Swap `"age"` for `"neo4j"` or `"memgraph"` to target a different backend. A complete runnable demo lives in `example.py` at the repo root.

## Feature highlights

- **Drop-in PyZX backends.** `force_backend(...)` rebinds `pyzx.Graph` so existing code (`pyzx.generate.cliffordT`, `pyzx.simplify.full_reduce`, …) keeps working unchanged but stores its graphs in the chosen database.
- **Three database options.** Apache AGE (PostgreSQL), Neo4j, and Memgraph — pick whichever matches your stack or workload (see [Benchmarks](benchmarks.md)).
- **Persistence and querying.** Graphs survive process restarts and can be inspected, queried, or modified directly through each database's native UI (Adminer, Neo4j Browser/Neodash, Memgraph Lab).
- **Editable queries.** All Cypher / SQL queries used by the backends live as JSON in `pyzx_db_addon/zxdb/query_collections/` and `pyzx_db_addon/zxdb_age/query_collections/`, so they can be tweaked or extended without touching Python (see [Queries](queries.md)).
- **Docker-first setup.** A single `compose.yaml` brings up any combination of backends and their web UIs.

## Getting help

If you see active commits, you can submit issues for any questions related to the projects.
If there are no active commits, you will probably not get a quick answer.

## Installation overview

`pyzxdb` is not published on PyPI — install it directly from GitHub.

```bash
# straight install
pip install git+https://github.com/q-sip/pyZXdb.git

# or for development (editable + dev/test/docs extras)
git clone https://github.com/q-sip/pyZXdb.git
cd pyZXdb
pip install -e ".[test,dev,docs]"
```

Then start whichever database backends you want to use:

```bash
docker compose --profile age up -d      # Apache AGE
docker compose --profile mem up -d      # Memgraph
docker compose --profile neo4j up -d    # Neo4j
docker compose --profile all up -d      # all three at once
```

See [User](user.md) for the per-OS Docker setup, `.env` configuration, and a full end-to-end example, and [Developer](dev.md) for the contributor workflow.

## Project status / timeline

The project period ends in the end of April, 2026.
