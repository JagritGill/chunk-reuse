# Architecture and tradeoffs

`input.py` loads one bounded regular file and rejects unsupported input.
`core.py` is a deterministic pure analysis function. `report.py` formats validated
labels and integer counts; `__main__.py` handles arguments and inclusive gates.
No networking or storage-engine dependency is used.

## Geometry

For a nonempty interval `[a,b)` and chunk width `c`, touched chunk indices are
`[a // c, (b-1) // c + 1)`. Cartesian products give a rectangle in chunk-index
space. Empty queries are detected before applying this formula. Chunk cost is
constant within one candidate, including its padded edges. This is a declared
cost model, not an implementation of HDF5 or Zarr encodings.

Cold touches are rectangle areas summed across queries. First touches need the
union, not that sum. We split row-index space at all query rectangle endpoints.
Within each resulting band, coverage is a sorted disjoint set of column
intervals. In request order we insert its column interval into each covered band.
The increase in covered column length times the band's height is that query's
new chunk count. No chunk coordinates or cells are enumerated in production.

Each band is entirely inside or outside every request, so compression loses no
coverage information. Column merging includes touching intervals; this changes
neither area nor discrete chunk count. Nonnegative deltas sum to the final union.
Multiplication by the nominal chunk bytes converts counts to the two metrics.
Per-query reused count equals touched minus new; repeat bytes equal cold minus
first-touch bytes. Query permutation preserves totals but can change which query
gets first-touch credit.

With Q queries and L candidates, this intentionally simple implementation uses
at most 2Q-1 bands and O(Q) intervals per band. A conservative worst-case bound is
O(L Q^3 log Q) time and O(Q^2 + LQ) memory including output, independent of numeric
array size. Q <= 128 and L <= 8 are deliberate limits. A sweep-line tree could
improve asymptotics but adds complexity unnecessary for this bounded inspection
tool. All arithmetic uses Python integers; no floating-point ratios are needed.

## Verification design

The test oracle builds small chunks as sets of in-bounds array cells and tests
set intersections against requested cells. This independently checks coverage,
including partial edge chunks. It tracks a set of touched chunk identifiers to
check the production union ledger. Exhaustive single/pair windows include empty,
overlapping, touching, disjoint and repeated selections. Seeded cases and
transpose, scale, duplicate and permutation properties supplement the oracle.
A huge-grid test ensures numeric extents do not trigger per-cell allocation.

Subprocess tests use the real CLI for budget boundaries, parser rejection,
regular-file restrictions and deterministic reports. Synthetic sensitive strings
and invalid inventories prove the release scan can fail. No runtime feature is
claimed to be validated against a real storage engine.

## Boundaries

The byte-bounded loader uses no-follow/nonblocking open followed by a regular-file
check and a limit-plus-one read. This prevents a direct FIFO from blocking and a
final symlink from being followed. It does not resolve adversarial parent-path
races or guarantee a coherent snapshot during concurrent writes. Only use trusted
stable local model files. The program never follows any path from inside JSON.

The gate reports all candidates but evaluates exactly the named candidate and
explicit metric. It does not repair input, select a replacement or execute a
rechunk. Both conceptual cache extremes exclude compression and backend details;
no observed performance, universal ordering or actual memory guarantee follows.

See [input/output contract](../README.md), [related work](related-work.md) and
[agent guidance](../AGENTS.md).
