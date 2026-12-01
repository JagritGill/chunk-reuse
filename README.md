# chunk-reuse

**Would a different array chunk layout still help once reads are reused?**

Four neighboring column queries request 32 bytes from a synthetic 8-by-8 array.
Changing square chunks to column-shaped chunks halves the modeled cold reads,
from **128 to 64 bytes**. But both layouts touch **32 distinct chunk bytes** if
every fetched chunk is retained. A cold-only comparison misses that tie.

This offline CLI compares explicit layouts and explains the difference per query.
Use it to check a layout hypothesis before measuring a real application. It never
opens array payloads, changes a store, or predicts elapsed time.

## Run

Python 3.13+ and its standard library on macOS or Linux; no installation or
service needed. The regular-file loader uses POSIX flags; Windows is not
supported. From this checkout:

```sh
python3 -B -m chunk_reuse examples/columns.json
```

```text
Requested bytes (including repeats): 32
Full nominal chunks; cold per query versus initially empty unlimited retention.
square: cold=128 first-touch=32 repeat=96 distinct-chunks=2
  c0: touched=2 new=2 reused=0
  c1: touched=2 new=0 reused=2
  c2: touched=2 new=0 reused=2
  c3: touched=2 new=0 reused=2
columns: cold=64 first-touch=32 repeat=32 distinct-chunks=2
  c0: touched=1 new=1 reused=0
  c1: touched=1 new=0 reused=1
  c2: touched=1 new=1 reused=0
  c3: touched=1 new=0 reused=1
Lowest cold_bytes: columns
Lowest first_touch_bytes: square, columns
```

Machine-readable results, a passing budget and an intentional failing budget:

```sh
python3 -B -m chunk_reuse examples/columns.json --json
python3 -B -m chunk_reuse examples/columns.json --layout columns --metric cold_bytes --max-bytes 64
python3 -B -m chunk_reuse examples/columns.json --layout square --metric cold_bytes --max-bytes 64
```

The last command exits **1**: square still costs 128, even though another candidate
fits. The gate never substitutes a different layout. Supply all three gate
options together. Thresholds are inclusive. Exit **0** means a report/no exceeded
gate, **1** an exceeded gate with a report, **2** invalid input/arguments with
stderr and no report. `--max-bytes` accepts 1..40 decimal digits, including zero.

## Input and exact semantics

See [the complete demo](examples/columns.json). The JSON root has exactly:

- `shape`: two integers in 1..10^12, row then column extent.
- `item_bytes`: integer in 1..1024, fixed logical element width.
- `layouts`: 1..8 objects with unique `id` and `chunks`, two integers in 1..10^12.
  A chunk dimension may exceed the array dimension.
- `queries`: 0..128 objects with unique `id`, `rows` and `cols`. Each interval is
  `[start, stop)` with 0 <= start <= stop <= that axis's extent. An empty interval
  makes the whole query empty. Negative indices, strides and fancy indexing
  are unsupported. Query order determines first-touch attribution.

IDs in each list are distinct ASCII `[A-Za-z][A-Za-z0-9_-]{0,31}`. Unknown fields,
duplicate JSON keys, booleans in integer fields, floats, non-finite numbers and
out-of-bounds windows are errors. Integers longer than 40 digits are rejected
before conversion. The CLI reads one UTF-8, no-BOM regular model file up to
65,536 bytes. Final symlinks, directories and FIFOs are rejected. Parent paths
must be trusted and stable; this is not a hostile-filesystem sandbox.

All chunks start on a zero-origin regular grid. Every touched chunk costs its
**full nominal** `chunk_rows * chunk_cols * item_bytes`, including edge padding.
No clipping of edge-chunk cost is performed. [The edge example](examples/edges.json)
requests the same final element twice: 4 requested bytes, 64 cold bytes and
32 first-touch bytes. [An empty workload](examples/empty.json) has zero totals.

- `cold_bytes`: sum of full touched chunks for every query independently.
- `first_touch_bytes`: cost of the union of touched chunks, equivalent to an
  initially empty unlimited-retention model. Each chunk is fetched only once.
- `repeat_bytes`: cold minus first-touch cost. Potential reuse in this model,
  not measured cache savings.
- `requested_bytes`: requested cells summed over queries; repeated requests count
  again. First-touch bytes can be smaller than this sum; it is not a unique-cell
  count or a cache amplification ratio.

JSON schema version 1 includes per-query half-open `chunk_bounds` (null when
empty), requested bytes, touches, new/reused chunks and both byte metrics. Lists
retain input order; minimum candidate lists include all ties in that order.
JSON integers are exact; consumers using binary64 numbers must preserve large
integers themselves.

## Python API

```python
import json
from chunk_reuse import analyze

with open("examples/columns.json", encoding="utf-8") as stream:
    report = analyze(json.load(stream))
assert [x["cold_bytes"] for x in report["layouts"]] == [128, 64]
```

`analyze` validates an already-decoded model, raises `ValueError` for unsupported
schema values and leaves it unchanged. Byte limits and duplicate-key rejection
belong to the CLI loader; an already-decoded dict has no original key history.

## Architecture, checks and limitations

[Architecture](docs/architecture.md) explains integer grid mapping and compressed
row bands. Runtime depends on the bounded number of queries/layouts, not the
number of cells or chunks. No huge array or chunk set is allocated.

```sh
python3 -B -W error::ResourceWarning -m unittest discover -s tests -v
python3 -B scripts/check_examples.py
python3 -B scripts/check_release.py
git diff --check
```

Tests compare against a separate enumerator on small arrays, exercise real CLI
exits and malformed input, and check release-scan negative controls. The release
script parses Python syntax and checks inventory, links and heuristic sensitive
patterns. It is not a static type checker, full linter or privacy guarantee.
No static checker is configured. CI uses standard Linux runners, Python 3.13/3.15
and pinned actions; local checks do not by themselves prove a remote CI result.

Only two-dimensional, full-chunk, equal-width, rectangular reads are modeled.
No compression, sparse/missing chunks, shard packing, finite-cache policy,
prefetch, metadata overhead, range reads, writes, concurrency or latency. Neither
byte metric is a guaranteed bound on a real backend's I/O. Retaining every chunk
would require its nominal data bytes in this abstract model, but the union is not
minimum cache capacity or actual process memory. A minimum among supplied layouts
is not a globally optimal layout. IDs, dimensions and windows appear in reports;
no anonymity is claimed. Use synthetic or approved input.

See [related work](docs/related-work.md) for substantial overlap with established
chunking guidance and the Chunk Window Planner proposal, [notices](NOTICE.md)
for provenance, [MIT license](LICENSE), and [agent handoff](AGENTS.md).
