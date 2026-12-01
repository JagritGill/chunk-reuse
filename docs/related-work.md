# Related work and provenance

Research completed December 1, 2026, before implementation. Searches included
`array chunk shape workload read amplification calculator tool zarr hdf5 github`,
`chunk layout optimizer multidimensional workload`, `HDF5 chunking simulator`,
`zarr chunk planner`, `chunk read amplification calculator`, and `chunk-reuse`.
The existing portfolio catalog and public repository names were also checked.
Search results are not proof of uniqueness or name availability.

## Material overlap

- [Zarr performance guidance](https://zarr.readthedocs.io/en/stable/user-guide/performance/)
  explains access-dependent chunk shapes, compromise shapes, heuristic automatic
  chunking and sharding. Those are established concepts. This project accepts
  explicit candidates instead of choosing a universal layout or handling a store.
- [HDF5 chunking guide](https://portal.hdfgroup.org/documentation/hdf5/latest/hdf5_chunking.html)
  explains how selections touch chunks and how caching can avoid repeated reads.
  Our cold-versus-retained comparison directly overlaps this established idea.
  We do not reproduce HDF5 cache eviction, hashing, partial I/O or storage costs.
- [Rechunker](https://github.com/pangeo-data/rechunker), with its
  [official documentation](https://rechunker.readthedocs.io/en/latest/), transforms
  persistent arrays into a new chunk layout. Its public README was read on the
  development Mac. Here a small JSON model is inspected without opening arrays
  or performing transformations. Rechunker was not installed or executed.
- The public [Chunk Window Planner proposal](https://gist.github.com/ejoliet/32e1487ea9dbcdce4dbf06f5566a39a7)
  is especially close conceptually: workload windows, candidate layouts and read
  amplification. It is a proposal, not a verified running comparator. Our scope
  emphasizes the difference between per-query cold reads and distinct first
  touches under unlimited retention, with a deterministic ledger and explicit
  budget semantics. We do not claim that workload-based comparison is new.
- [h5py dataset documentation](https://docs.h5py.org/en/stable/high/dataset.html)
  describes actual array access and chunked storage. This tool intentionally uses
  a narrower declared full-chunk model, not format compatibility.

## Useful angle and comparison limits

For four neighboring column queries of an 8-by-8 array, 4-by-4 chunks require
128 modeled cold bytes; 8-by-2 chunks require 64. Both have 32 first-touch bytes
with initially empty unlimited retention. The per-query ledger exposes reuse
that a cold-only total conceals. A budget gate checks one named candidate and
one explicit metric, without silently substituting a winning candidate.

This is an independently written, bounded two-dimensional geometry tool, not a
new storage algorithm or a performance benchmark. The comparison is based on
published documentation, not exhaustive feature testing. Other tools may offer
the same features. Sources were consulted for concepts; none of their source,
tests, fixtures, prose or assets was copied or translated. Some official pages
display example code; no such example was reused. Rectangle union and integer
grid arithmetic are established techniques. See [attribution](../NOTICE.md).

The implementation, synthetic examples and tests were created with AI assistance.
Only Python's standard library is required. CI action pins and routine release
conventions follow the previously verified personal portfolio workflow; no prior
project's substantive implementation was copied.
