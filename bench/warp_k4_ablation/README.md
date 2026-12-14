# Exploratory Warp Meshlet ablations at K=4

Research archive for [#236](https://github.com/LuckyIYI/fast-collision-detection/issues/236).
The source under python/ remains at 7e39d8e from
[#254](https://github.com/LuckyIYI/fast-collision-detection/pull/254).
These probes were selected after examining the same T4 workloads.
They have no production dispatch and no full-suite quality qualification.

## What to keep for follow-up

The table gives mean **change in total GPU microseconds per step** relative to L.
Negative numbers mean less time. Each entry shows the original run and a separate
rerun of the packaged scripts on the same Tesla T4 with Warp 1.20.0.

| Probe and data | Scene | Original | Repeat |
|---|---|---:|---:|
| EE subgroup pruning, edge/group | 8K Fast Flick | −61.30 | −61.49 |
| EE subgroup pruning, edge/group | 8K Tight Twist | −131.00 | −136.74 |
| Per-owner output reservation, edge/atomic | 8K Fast Flick | −1.95 | −2.19 |
| Per-owner output reservation, edge/atomic | 8K Tight Twist | +1.96 | +4.06 |
| Remember adjacent IDs, cache/skipbase | 32K Single-Layer Fold | −15.36 | −9.27 |
| Remember adjacent IDs, cache/skipbase | 32K Two-Layer Shear | +3.68 | +8.62 |

**EE.** The group variant partitions a 256-edge block into groups of 64.
On Fast Flick the mean number of candidate leaf slots per edge falls from
119.64 to 28.47. A flat loop with the same grouping and no subgroup rejection
isolates part of the gain. In the original mechanism comparison, adding
rejection saves 26.86 microseconds relative to flat. The larger change against
L also includes the loop and refit changes. Atomic reservation alone has mixed
results. Do not add deltas across different experiments.

**VT.** On 32K Fold, 3.39 of 3.46 adjacent-face distance evaluations per
query repeat later in the scan (98.15%). This percentage uses the adjacent
evaluations as denominator. Remembering up to six IDs saves under 1% of
step time here and costs time on Shear. On Shear only 0.51 repeat, while
1.22 enter the list during adjacency evaluation versus 0.0094 on Fold.
This argues against unconditionally dropping adjacency work. The later
box check is worth testing independently.

A next experiment should compare subgroup pruning to its flat control on
all 13 inputs, recheck oracle recall, invalid pairs and bloat at both K,
and include unseen trajectories before promoting any change.

## Recompute without CUDA

Run from the repository root. Each report writes CSVs into a fresh directory.

```sh
src="$PWD/bench/warp_k4_ablation"
for data in "$src" "$src/repeat"; do
    (cd "$(mktemp -d)" && pwd && python3 "$src/paired.py" "$data"/*.jsonl)
done
```

Each JSONL record contains three GPU ms/step samples per method. The benchmark
uses CUDA graphs, excludes the first five steps and takes the median of three
replays. Eight rounds give four pairs with reversed order. Output columns
give the mean in microseconds, delta against L, minimum and maximum paired
delta, number of rounds faster than L, and delta against V. The tiny runs
and scene selection make these exploratory comparisons.

| File stem | Variants |
|---|---|
| All | L is the pinned spatial path, V is Warp BVH8 |
| edge | dyn uses a runtime leaf loop, refit builds subgroup boxes, group adds subgroup traversal, atomic reserves output per nonempty edge, both combines group and atomic |
| mechanism | first evaluates distance before the ID test, flat omits the subgroup test, passall forces groups through the test, group performs rejection |
| vert, virt | late delays the updated box test until after distance and adjacency filtering, real specializes for real vertices, out changes VT reservation, vr combines the three. virt covers virtual samples |
| joint, coarse | glate and gvr combine group with late and vr respectively. coarse excludes the real-only path |
| cache | skipbase and skiplate skip already evaluated adjacent IDs for L and late respectively |

## Regenerate probes and rerun on CUDA

From the root of this branch, build the shared suite bridge using the standard
CUDA and Warp prerequisites. Run the harness with assertions enabled.

```sh
bash scripts/score_warp.sh --top-k 4 --backends meshlet-warp --meshlet-spatial --current-frame
PATH="$PWD/.venv/bin:$PATH" bash bench/warp_k4_ablation/run.sh
```

The harness checks the pinned source digest and writes generated Python modules
and results into a fresh temporary directory. Each probe uses the original
Suite v3 inputs. Before timing, it checks VT and EE order within owners,
history, reverse hints, state, discovery positions, radius and pair validity
against L on its selected trajectories. V is an independent timing control.

The separate instrumented passes report VT work in logic.csv, duplicate
distance calculations in duplicates.csv and candidate leaf slots in
groupcounts.csv. All three files matched on rerun. Counts exclude the first
five steps. Logical counts do not measure executed instructions, spills or
occupancy. Columns ending in warpmax average maxima over groups of 32 queries.
