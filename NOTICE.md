# Attribution and provenance

Original project files are licensed under [MIT](LICENSE). This project was
independently implemented with AI assistance; no adoption, benchmark or exclusive
invention claim is made. Examples and tests contain synthetic data only.

Established integer-grid mapping, rectangle unions and chunk caching concepts
inform the implementation. [Research sources and comparisons](docs/related-work.md)
credit Zarr, HDF5/h5py, Rechunker and the Chunk Window Planner proposal. None of
their implementation, fixtures, documentation or assets is incorporated. No
previous portfolio project's substantive implementation was copied.

Runtime: Python standard library, under the
[Python license](https://docs.python.org/3/license.html). No third-party runtime
dependency is bundled or installed. Python and those referenced projects retain
their own licenses; this MIT license does not relicense them.

CI uses [actions/checkout](https://github.com/actions/checkout) and
[actions/setup-python](https://github.com/actions/setup-python), both MIT-licensed,
through immutable revisions. Pins and routine release conventions follow a
previously verified portfolio workflow. These actions run only in CI and are not
vendored here. Their current execution result must be checked for the exact
release commit, rather than inferred from local tests.
