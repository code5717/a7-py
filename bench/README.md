# A7 benchmarks

The [benchmark harness](../scripts/bench_perf.py) builds ReleaseFast binaries
under `build/bench/`, times them, and compares them with a per-host baseline
called a pin. Run it from the repository root after the
[quick start](../README.md#quick-start).

## Run the suite

```bash
uv run python scripts/bench_perf.py
```

The default run reports medians and checks stdout against available pin hashes.
It still reports medians for workloads without a pin. Timing threshold
violations appear in the report, and the default run can pass with them.

```bash
uv run python scripts/bench_perf.py --pin
uv run python scripts/bench_perf.py --gate
```

`--pin` rewrites the host pin after a successful run. Use a
controller-confirmed idle window for pinning. `--gate` exits 1 before building
if the host pin is missing, unreadable, malformed, or incomplete. Every workload
needs a positive finite median and a nonempty output hash string. With a usable
pin, `--gate` exits 1 if any median exceeds 1.15 times its pinned median.
Combining `--pin` and `--gate` exits 2 before building or changing the pin.

## Timing and CPU affinity

`--runs N` sets the number of runs per binary and defaults to seven. Pin and
gate modes require at least five samples. The harness drops the fastest and
slowest samples when it has five or more; this symmetric trimming preserves the
median. It computes the coefficient of variation (CV) across all samples and
rejects pin and gate measurements above 0.10. Default runs warn on high
variation and still report the measurements.

`--taskset CPU` must select one CPU in the inherited affinity mask. Pin and gate
modes select the lowest allowed CPU when omitted. Missing taskset or an invalid
requested CPU fails before native work. The harness prints the selected CPU and
records it with the sample count and CV in new pins. Older complete pins remain
readable without these fields. Check host idleness separately from CPU affinity
and CV. L38 sets a separate 1.10 C-relative limit on runtime and live memory.

## Host pins

`pins/<hostname>.json` holds one entry per workload.

| Field | Meaning |
| --- | --- |
| `release` | Pinned median in seconds, measured with ReleaseFast |
| `output_sha256` | Pinned stdout hash |
| `zig` | Zig version that produced the pin |
| `runs` | Number of samples per binary |
| `cpu` | CPU selected for timing |
| `cv` | Coefficient of variation across all samples |

The harness checks for stable stdout across runs. When it has a pinned hash, a
mismatch fails the run. Each pin applies to its host. The tracked
[`pins/cx89.json`](pins/cx89.json) covers ten of the suite's 17 workloads and
records Zig `0.16.0` (stale against the required Zig `0.17.1`). It also lacks
entries for the seven memory workloads below, so `--gate` rejects it before
building.

## Memory workloads

The October 8 L67 promotion added three workloads, each with 10,000,000
iterations:

| Workload | Operation | Expected result line |
| --- | --- | --- |
| `mem_shared` | Write through one reference and read through its alias | `result: 49999995000000` |
| `mem_returned` | Return a heap allocation from a helper, read it and delete it | `result: 50000005000000` |
| `mem_cleanup` | Count explicit-deletion paths and paths that omit deletion | `result: 9999900 100` |

`mem_cleanup` intentionally takes 100 paths without `del`. Its counters describe
control flow; they do not measure physical frees, retained bytes or automatic
cleanup. Native correctness across Debug, ReleaseSafe and ReleaseFast does not
establish optimized work retention or L38's C-relative time and memory limits.
The [promotion record](../docs/audits/2026-10-08-l67-promotion.md) links the
native correctness evidence and its source identity.

The October 16 promotion adds four unchanged public-input workloads for host
regression checks. The harness sends `A\n` to each and requires stdout to be
exactly the result line below followed by a newline, with empty stderr. Extra
output, a different numeric result or `input failed` fails validation, even
without a host pin.

| Workload | Original count | Operation | Expected result line for A |
| --- | --- | --- | --- |
| `mem_cache` | 100,000,000 requests | Replace entries in three named heap slots | `result: 6616666665 49999999 50000001` |
| `mem_copy` | 50,000,000 rounds | Copy 64 words, mutate the source and check the snapshot | `result: 942376503` |
| `mem_text` | 1,000,000 rounds | Mutate and scan a 4,096-byte heap buffer | `result: 98811553` |
| `mem_cyclic` | 30,000,000 rounds | Update two heap records linked by integer peer IDs | `result: 757942091` |

The [promotion record](../docs/audits/2026-10-16-l67-promotion.md) verified
24 exact outputs across Debug, ReleaseSafe, and ReleaseFast using the original
counts and both `A\n` and `B\n`. The host harness uses only `A\n`; the B-seed
evidence is a separate correctness check. Inspection of the eight optimized
binaries traces allocation pointers, payload operations, loop bounds, and
successful release paths. Dynamic allocator counts, failure paths, and memory
costs remain unmeasured.

Cache uses three named slots, text scans a buffer without retained parser
output, and the integer-ID cycle has no reference cycle or cyclic ownership. All
four use explicit `new` and `del`. Their promotion does not qualify an
automatic-memory mechanism or L38's C-relative runtime and live-memory limits.
Optimized binaries use `smp_allocator` while Debug builds use `page_allocator`,
so profile differences do not supply a performance comparison.

A timing gate for the expanded suite requires a new pin covering all 17
workloads.
