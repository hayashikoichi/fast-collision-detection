from pathlib import Path

s = Path("diagL.py").read_text().replace("self.total_q,21", "self.total_q,30")
a = "    diag[tid, offset] = diag[tid, offset] + 1"
assert s.count(a) == 1
s = s.replace(
    a,
    """    if offset == 1:
        diag[tid, 21 + diag[tid, 1]] = cand_slot + 1
    if offset == 2:
        found = int(0)
        for ix in range(6):
            if diag[tid, 21 + ix] == cand_slot + 1:
                found = int(1)
        diag[tid, 27] = diag[tid, 27] + found
"""
    + a,
)
Path("repeatedL.py").write_text(s)
import csv

import repeatedL

from run12 import *

with open("duplicates.csv", "w") as out:
    for i in [5, 4, 6, 2, 8, 7]:
        name, x, f, r, frames, _ = scene(i)
        a = make("L", x, f, r, 4, i)
        d = repeatedL.WarpMeshletCollisionDetector(
            x, f, r, top_k=4, spatial_discovery=True
        )
        vals = []
        for j, frame in enumerate(frames):
            y = wp.array(frame, dtype=wp.vec3, device="cuda")
            d.diag.zero_()
            a.encode(y)
            d.encode(y)
            assert equal(a, d) and all(
                np.array_equal(xx, yy) for xx, yy in zip(ordered(a), ordered(d))
            ), (name, j)
            if j >= 5:
                m = d.diag.numpy()
                assert m[:, 1].max() <= 6
                assert (m[:, 27] <= m[:, 1]).all()
                vals.append(m.mean(0))
        m = np.array(vals).mean(0)
        row = {
            "i": i,
            "scene": name,
            "steps": len(vals),
            "adj_exact": m[1],
            "adj_in": m[13],
            "scan_exact": m[2],
            "repeated": m[27],
            "repeat_pct": 100 * m[27] / m[1] if m[1] else None,
            "total_exact": m[0] + m[1] + m[2],
        }
        if i == 5:
            w = csv.DictWriter(out, fieldnames=row.keys())
            w.writeheader()
        w.writerow(row)
        out.flush()
        print(row, flush=True)
