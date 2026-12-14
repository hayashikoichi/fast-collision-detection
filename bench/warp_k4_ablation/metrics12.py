import csv

import diagL
import diagV

from run12 import *

with open("logic.csv", "w") as out:
    for i in [7, 5, 4, 6, 2, 8]:
        name, x, f, r, frames, _ = scene(i)
        for tag in ("V", "L"):
            a = make(tag, x, f, r, 4, i)
            d = (
                diagV.WarpBVH8CollisionDetector(x, f, r, top_k=4)
                if tag == "V"
                else diagL.WarpMeshletCollisionDetector(
                    x, f, r, top_k=4, spatial_discovery=True
                )
            )
            rows = []
            for j, frame in enumerate(frames):
                y = wp.array(frame, dtype=wp.vec3, device="cuda")
                d.diag.zero_()
                a.encode(y)
                d.encode(y)
                assert equal(a, d) and all(
                    np.array_equal(xx, yy) for xx, yy in zip(ordered(a), ordered(d))
                ), (name, j, tag)
                if j >= 5:
                    rows.append(d.diag.numpy().copy())
            m = np.stack(rows)
            q = m.shape[1]
            metrics = {
                "mask_recheck": m[:, :, 17],
                "mask_pass": m[:, :, 20],
                "seeds": m[:, :, 9],
                "seedin": m[:, :, 12],
                "neighbors": m[:, :, 10],
                "neighborin": m[:, :, 13],
                "history": m[:, :, 0],
                "adj": m[:, :, 1],
                "walk": m[:, :, 2],
                "exact": m[:, :, :3].sum(2),
                "insert": m[:, :, 3],
                "boxes": m[:, :, 4:7].sum(2),
                "faces": m[:, :, 7],
                "pairs": m[:, :, 8],
            }
            row = {"i": i, "tag": tag, "name": name, "frames": len(rows), "points": q}
            for k, v in metrics.items():
                row[k] = v.mean()
                row[k + "_warpmax"] = (
                    np.pad(v, ((0, 0), (0, (-q) % 32))).reshape(-1, 32).max(1).mean()
                )
            assert row["boxes"] > 0
            if i == 7 and tag == "V":
                w = csv.DictWriter(out, fieldnames=row.keys())
                w.writeheader()
            w.writerow(row)
            out.flush()
            print(i, tag, *(round(row[k], 3) for k in metrics), flush=True)
