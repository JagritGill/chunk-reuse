# Working on chunk-reuse

Purpose: compare declared 2D chunk layouts without reading any array payload.
Read [README](README.md), [architecture](docs/architecture.md) and
[research/provenance](docs/related-work.md) before changes.

Map: `chunk_reuse/input.py` validates and loads bounded JSON;
`core.py` maps rectangles and accounts for first touches; `report.py` formats;
`__main__.py` owns CLI exits. `tests/` includes an independent cell-enumeration
oracle and real subprocess tests. `scripts/` checks examples and release files.

Verified on the development Mac with Python 3.13.5 and 3.15.0:

```sh
python3 -B -m chunk_reuse examples/columns.json
python3 -B -m chunk_reuse examples/columns.json --json
python3 -B -W error::ResourceWarning -m unittest discover -s tests -v
python3 -B scripts/check_examples.py
python3 -B scripts/check_release.py
git diff --check
```

No package installation is required. No static type checker or full linter is
configured; syntax parsing in the release scan is not type checking.
Use `python3.13` instead of `python3` for the second installed interpreter.
The loader supports macOS/Linux POSIX flags, not Windows. The test suite has
16 tests, including 1,407 exhaustive workloads across six layouts and 200 seeded
models. The example script checks eight CLI cases plus README output/API.

Invariants: half-open in-bounds rectangles; empty query touches no chunks;
full nominal chunk byte cost even at array edges; first-touch counts are a
union, cold counts are a sum; duplicates retain their cold cost but add no new
chunks. Never enumerate a huge grid. Input order controls per-query first-touch
attribution, not final union totals. Exact integers only; no bool-as-int coercion.

Pitfalls: distinct chunk bytes are not actual RAM, compressed I/O or minimum
cache capacity. No eviction model, no prefetch, no speedup promise. The CLI gate
must use the named layout and explicit metric, with inclusive thresholds.

Preserve owner edits and scope changes to this repository. No installs, network
calls, arbitrary file discovery, actual stores, hardware or external reviewers
belong in the program. Keep examples synthetic. Test boundary and malformed
input through the real CLI; compare geometry changes against the independent
enumeration oracle. Review inventory, source provenance and secret/private-data
patterns; scans are heuristic. Do not claim unrun checks or bypass approvals.
For handoff, record changed files, commands/results, exact commit and remaining
limits. Publication requires appropriate authorization and exact-commit CI
verification; local tests alone do not establish remote success.
