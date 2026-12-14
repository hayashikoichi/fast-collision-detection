from pathlib import Path

src = Path("probe_group.py").read_text()
start = src.index("    def discover(")
a = src.index("(", start) + 1
src = src[:a] + "diag: wp.array2d[int], " + src[a:]
src = src.replace(
    "        self._query_vt_kernel = ms_warp_query_vt_kernel",
    "        self.diag = wp.zeros((self.edge_count, 6), dtype=int, device=self.device)\n        self._query_vt_kernel = ms_warp_query_vt_kernel",
)
a = src.index(
    "                [positions, self.edge_vertices, self.rings, self.spatial_boxes,"
)
src = src[:a] + src[a:].replace(
    "[positions, self.edge_vertices,", "[self.diag, positions, self.edge_vertices,", 1
)


def before(s, marker, idx, val=1):
    a = s.index(marker, s.index("    def discover("))
    pad = s[s.rindex("\n", 0, a) + 1 : a]
    assert not pad.strip()
    return s[:a] + f"diag[tid, {idx}] = diag[tid, {idx}] + {val}\n" + pad + s[a:]


src = before(src, "# The bound only shrinks", 0)
src = before(
    src, "# The bound only shrinks", 1, "wp.min(32, boxes.leaf_lo.shape[0] - first)"
)
src = before(
    src,
    "if (boxes.group_max[group] <= owner or\n                                    box_distance_squared",
    2,
)
src = before(src, "for leaf in range(group * 8", 3)
src = before(src, "leaf_dist = box_distance_squared", 4)
src = before(src, "slot, mask = pop_first", 5)
Path("probe_counter.py").write_text(src)
import csv

from run12 import *

with open("groupcounts.csv", "w") as out:
    for i in (7, 8, 12, 6):
        name, x, f, r, frames, _ = scene(i)
        a = make("L", x, f, r, 4, i)
        d = make("counter", x, f, r, 4, i)
        rec = []
        for j, y in enumerate(frames):
            gpu = wp.array(y, dtype=wp.vec3, device="cuda")
            d.diag.zero_()
            a.encode(gpu)
            d.encode(gpu)
            assert equal(a, d) and all(
                np.array_equal(xx, yy) for xx, yy in zip(ordered(a), ordered(d))
            ), (i, j)
            if j >= 5:
                assert d.state.numpy()[2] == 1
                rec.append(d.diag.numpy().copy())
        m = np.stack(rec)
        row = {"i": i, "name": name, "frames": len(rec), "edges": d.edge_count}
        for q, field in enumerate(
            (
                "blocks_hit",
                "raw_leaf_slots",
                "groups",
                "passed_groups",
                "filtered_leaf_slots",
                "passed_leaves",
            )
        ):
            v = m[:, :, q]
            row[field] = v.mean()
            row[field + "_warpmax"] = (
                np.pad(v, ((0, 0), (0, (-d.edge_count) % 32)))
                .reshape(-1, 32)
                .max(1)
                .mean()
            )
        if i == 7:
            w = csv.DictWriter(out, fieldnames=row.keys())
            w.writeheader()
        w.writerow(row)
        out.flush()
        print(name, m.mean(axis=(0, 1)))
