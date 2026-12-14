"""Trajectory comparison. L always refers to 7e39d8e, V always refers to Warp BVH8."""

import hashlib
import importlib
import json
import random
import statistics as st
import sys
from pathlib import Path

import meshlet_knn_warp as m
from bench_warp import (
    ReferenceSuite,
    WarpBVH8CollisionDetector,
    check_pairs,
    np,
    pair_keys,
    wp,
)

if not __debug__:
    raise RuntimeError("Enable Python assertions for trajectory checks")
wp.init()
suite = ReferenceSuite()
scene = suite.scene


def obj(t, x, f, r, k, i):
    if t == "V":
        return WarpBVH8CollisionDetector(x, f, r, top_k=k)
    module = m if t == "L" else importlib.import_module(t)
    return module.WarpMeshletCollisionDetector(x, f, r, top_k=k, spatial_discovery=True)


def equal(a, b):
    if hasattr(b, "prev_ids"):
        return all(
            np.array_equal(p.numpy(), q.numpy()) for p, q in zip(a.prev_ids, b.prev_ids)
        )
    return all(
        np.array_equal(getattr(a, z).numpy(), getattr(b, z).numpy())
        for z in ("ee_prev", "vt_prev", "ee_rev", "state")
    )


def setup(obj, frames, skip):
    for frame in frames:
        obj.encode(frame)
    wp.synchronize()
    obj.reset()
    with wp.ScopedCapture() as warm:
        for frame in frames[:skip]:
            obj.encode(frame)
    with wp.ScopedCapture() as graph:
        for frame in frames[skip:]:
            obj.encode(frame)
    for _ in range(5):
        obj.reset()
        wp.capture_launch(warm.graph)
        wp.capture_launch(graph.graph)
    wp.synchronize()
    a = wp.Event(enable_timing=True)
    b = wp.Event(enable_timing=True)

    def sample():
        times = []
        for _ in range(3):
            obj.reset()
            wp.capture_launch(warm.graph)
            wp.record_event(a)
            wp.capture_launch(graph.graph)
            wp.record_event(b)
            wp.synchronize()
            times.append(wp.get_event_elapsed_time(a, b) / (len(frames) - skip))
        return times

    return sample


assert (
    hashlib.sha256(Path(m.__file__).read_bytes()).hexdigest()
    == "1cec862c80eb418122a92e72420cf683d25d58dbcace6581a54eabe37234a449"
)


def make(t, x, f, r, k, i):
    assert k == 4
    if t in ("L", "V"):
        return obj(t, x, f, r, k, i)
    d = obj("probe_" + t, x, f, r, k, i)
    if t in ("real", "vr", "gvr"):
        assert d.virt_count == 0
    if t in ("gvr", "glate", "dyn", "refit", "atomic", "group", "both"):
        assert not d.spatial_group_count
    return d


def ordered(d):
    return [pair_keys(p[np.argsort(p[:, 0], kind="stable")]) for p in d.pairs()]


def check(i, k, tags, steps, out, seed):
    name, x, f, r, frames, _ = scene(i)
    gpu = [wp.array(y, dtype=wp.vec3, device="cuda") for y in frames]
    ds = {t: make(t, x, f, r, k, i) for t in tags}
    a = ds["L"]
    for j, y in enumerate(gpu):
        a.encode(y)
        expected = ordered(a)
        for t, d in ds.items():
            if t in ("L", "V"):
                continue
            d.encode(y)
            for what in (
                "vt_prev",
                "ee_prev",
                "ee_rev",
                "state",
                "prev_disc_pos",
                "last_radius",
            ):
                assert np.array_equal(
                    getattr(a, what).numpy(), getattr(d, what).numpy()
                ), (i, k, j, t, what)
            assert all(np.array_equal(z, q) for z, q in zip(ordered(d), expected)), (
                i,
                j,
                t,
                "order",
            )
            assert not check_pairs(*d.pairs(), f, d.edges, len(x), k)
    for d in ds.values():
        d.reset()
    print("match", i, k, name, len(frames), a.virt_count, flush=True)
    timers = {t: setup(o, gpu, 5) for t, o in ds.items()}
    rng = random.Random(seed + i + k)
    vals = {t: [] for t in ds}
    for j in range(steps):
        if j % 2 == 0:
            order = list(ds)
            rng.shuffle(order)
        else:
            order = order[::-1]
        samples = {t: timers[t]() for t in order}
        for t, v in samples.items():
            vals[t].append(st.median(v))
        print(
            json.dumps(
                {
                    "name": name,
                    "k": k,
                    "i": i,
                    "j": j,
                    "samples": samples,
                    "matched": len(frames),
                }
            ),
            file=out,
            flush=True,
        )
    print(
        "us",
        i,
        k,
        name,
        {t: round(1000 * st.mean(v), 3) for t, v in vals.items()},
        flush=True,
    )


if __name__ == "__main__":
    name, steps, methods = sys.argv[1:4]
    scenes = [int(i) for i in sys.argv[4:]]
    assert scenes and int(steps) % 2 == 0
    with open(name + ".jsonl", "x") as out:
        for i in scenes:
            check(i, 4, methods.split(","), int(steps), out, 11236 + int(steps))
