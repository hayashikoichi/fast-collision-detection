from hashlib import sha256
from pathlib import Path

src = (Path(__file__).resolve().parents[2] / "python/meshlet_knn_warp.py").read_text()
assert (
    sha256(src.encode()).hexdigest()
    == "1cec862c80eb418122a92e72420cf683d25d58dbcace6581a54eabe37234a449"
)


def section(a, b):
    i = src.index(a)
    return src[i : src.index(b, i)]


prefix = """from meshlet_knn_warp import *
from meshlet_knn_warp import _build_meshlet_warp_topology, _spatial_leaf_width, _SPATIAL_EE, _SPATIAL_VT_K8
wp.set_module_options(MS_MODULE_OPTIONS)
"""
cls = src[src.index("class WarpMeshletCollisionDetector") :]
ee = section("def _make_spatial_ee_kernel", "_SPATIAL_EE = {")


def edge(tag, group=False, compact=False, dyn=False, refit=False):
    c = cls
    if group or refit:
        c = c.replace(
            "self.top_k == 8 and not self.spatial_group_count",
            "self.top_k == 4 and not self.spatial_group_count",
        )
    f = ee
    if group:
        f = f.replace("if wp.static(k == 8):", "if wp.static(k == 4):")
    if compact:
        f = f.replace(
            "if wp.static(k == 8 and not grouped):",
            "if wp.static(k == 4 and not grouped):",
        )
    if dyn:
        a = f.index(
            "                        for slot in range(wp.static(leaves_per_block)):"
        )
        b = f.index("                    while mask", a)
        f = (
            f[:a]
            + """                        for leaf in range(first, wp.min(first + 32, boxes.leaf_lo.shape[0])):
                            hit = (boxes.leaf_max[leaf] > owner and
                                   box_distance_squared(boxes.leaf_lo[leaf], boxes.leaf_hi[leaf], lo, hi) <= limit)
                            mask |= wp.uint32(hit) << wp.uint32(leaf - first)
"""
            + f[b:]
        )
    if f != ee:
        c = c.replace(
            "_SPATIAL_EE[self.top_k, bool(self.spatial_group_count)],", "ee12,"
        )
        f += "\nee12 = _make_spatial_ee_kernel(4, False)\n"
    else:
        f = ""
    Path("probe_" + tag + ".py").write_text(prefix + f + c)


edge("dyn", dyn=True)
edge("atomic", compact=True)
edge("refit", refit=True)
edge("group", group=True)
edge("both", group=True, compact=True)
vt = section(
    "@wp.kernel\ndef ms_warp_query_vt_kernel", "@wp.kernel\ndef ms_warp_reuse_vt_kernel"
).replace(
    "@wp.kernel\n", '@wp.kernel(module="unique", module_options=MS_MODULE_OPTIONS)\n'
)
ev = section("@wp.func\ndef ms_eval_tri(", "@wp.func\ndef ms_point_segment_sq")


def vertex(tag, late=False, real=False, compact=False):
    v = vt
    h = ""
    if late:
        a = ev.index("    if use_box:")
        b = ev.index("    fv =", a)
        h = (
            (ev[:a] + ev[b:])
            .replace("def ms_eval_tri(", "def late_tri(")
            .replace(
                "    return insert_contact(", ev[a:b] + "    return insert_contact("
            )
        )
        v = v.replace(
            "ms_eval_tri(u0, u1, is_virt, p, ring0, ring1, start_face",
            "late_tri(u0, u1, is_virt, p, ring0, ring1, start_face",
        )
        assert "late_tri(" in v
    if real:
        v = v.replace("is_virt = rv >= v_count", "is_virt = False").replace(
            "ring1 = load_ring(rings, u1)", "ring1 = ring0"
        )
    if compact:
        v = (
            v[: v.index("    sizes = wp.tile")]
            + """    start = int(0)
    if emit_cnt > 0:
        start = wp.atomic_add(counts, 0, emit_cnt)
"""
            + v[v.index("    for k in range(emit_cnt)") :]
        )
    c = cls.replace(
        "self._query_vt_kernel = ms_warp_query_vt_kernel",
        "self._query_vt_kernel = probe_vt",
    )
    Path("probe_" + tag + ".py").write_text(
        prefix + h + v.replace("def ms_warp_query_vt_kernel", "def probe_vt") + c
    )


vertex("late", late=True)
vertex("real", real=True)
vertex("out", compact=True)
vertex("vr", late=True, real=True, compact=True)
