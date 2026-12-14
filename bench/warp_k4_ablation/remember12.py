from generate12 import *

for tag in ["base", "late"]:
    if tag == "base":
        v = (
            prefix
            + vt.replace("def ms_warp_query_vt_kernel", "def probe_vt")
            + cls.replace(
                "self._query_vt_kernel = ms_warp_query_vt_kernel",
                "self._query_vt_kernel = probe_vt",
            )
        )
    else:
        v = Path("probe_late.py").read_text()
    v = v.replace(
        "        for k in range(2):\n            s = ms_select4(ids, k)",
        """        left = wp.vec4i(-1)
        right = wp.vec4i(-1)
        for k in range(2):
            s = ms_select4(ids, k)""",
        1,
    )
    v = v.replace(
        "                fa = face_adj4[s]\n",
        """                fa = face_adj4[s]
                if k == 0:
                    left = fa
                else:
                    right = fa
""",
        1,
    )
    v = v.replace(
        "                    fi, faces = pop_first(faces)\n",
        """                    fi, faces = pop_first(faces)
                    check = start_face + fi
                    if (check == left[0] or check == left[1] or check == left[2]
                            or check == right[0] or check == right[1] or check == right[2]):
                        continue
""",
        1,
    )
    assert "left = fa" in v and "check = start_face" in v
    Path("probe_skip" + tag + ".py").write_text(v)
