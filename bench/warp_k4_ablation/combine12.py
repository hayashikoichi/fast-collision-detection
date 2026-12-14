from pathlib import Path

group = Path("probe_group.py").read_text()
for label in ("late", "vr"):
    v = Path("probe_" + label + ".py").read_text()
    p = v[: v.index("class WarpMeshletCollisionDetector")]
    f = group[group.index("def _make_spatial_ee_kernel") :].replace(
        "self._query_vt_kernel = ms_warp_query_vt_kernel",
        "self._query_vt_kernel = probe_vt",
    )
    Path("probe_g" + label + ".py").write_text(p + f)
