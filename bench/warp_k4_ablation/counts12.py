from generate12 import *

p = Path(__file__).resolve().parents[2] / "python"


def add(s, line, code):
    a = s.index(line)
    indent = s[s.rindex("\n", 0, a) + 1 : a]
    assert not indent.strip()
    return s[:a] + code + "\n" + indent + s[a:]


def bump(i, val="1"):
    return f"diag[tid, {i}] = diag[tid, {i}] + {val}"


h = ev.replace(
    "def ms_eval_tri(", "def diag_tri(diag: wp.array2d[int], tid: int, offset: int,"
)
h = add(h, "if dists[3] <=", bump("9 + offset"))
h = add(h, "return insert_contact", bump("12 + offset"))
h = add(h, "d2 = triangle_distance_squared", bump("offset"))
h = add(h, "return insert_contact", bump(3))
h = add(h, "if box_distance_squared(tri_lo", bump("15 + offset"))
h = add(h, "fv = slot_faces", bump("18 + offset"))
t = vt.replace(
    "    positions: wp.array[wp.vec3],",
    "    diag: wp.array2d[int],\n    positions: wp.array[wp.vec3],",
)
for idx in (0, 1, 2):
    t = t.replace("ms_eval_tri(", f"diag_tri(diag, tid, {idx}, ", 1)
t = add(t, "if box_distance_squared(super_lo", bump(4))
t = add(t, "meshlets = box_mask", bump(5, "wp.min(32, meshlet_lo.shape[0] - sb*32)"))
t = add(t, "faces = box_mask", bump(6, "wp.min(32, tri_lo.shape[0] - start_face)"))
t = add(t, "while faces !=", bump(7, "int(wp.bit_count(faces))"))
t = add(t, "while faces !=", bump(8, "int(wp.bit_count(faces)) // 2"))
c = cls.replace(
    "self._query_vt_kernel = ms_warp_query_vt_kernel",
    "self._query_vt_kernel = diag_kernel\n        self.diag = wp.zeros((self.total_q,21),dtype=int,device=self.device)",
).replace(
    "            [positions, self.query_pos, self.prev_disc_pos",
    "            [self.diag, positions, self.query_pos, self.prev_disc_pos",
)
Path("diagL.py").write_text(
    prefix + h + t.replace("def ms_warp_query_vt_kernel", "def diag_kernel") + c
)
v = (p / "bvh8_warp.py").read_text()
f = (p / "fast_collision_warp.py").read_text()
a = f.index("@wp.func\ndef evaluate_triangle")
h = f[a : f.index("\n\n\n", a)].replace(
    "def evaluate_triangle(",
    "def diag_tri(diag: wp.array2d[int], tid: int, offset: int, ",
)
h = add(h, "if distances[3]", bump("9 + offset"))
h = add(h, "return insert_contact", bump("12 + offset"))
h = add(h, "distance = triangle_distance_squared", bump("offset"))
h = add(h, "return insert_contact", bump(3))
v = v.replace(
    "def make_query(", "from fast_collision_warp import *\n" + h + "\n\ndef make_query("
)
v = v.replace(
    "evaluate_triangle(source, p, first, cand,",
    "diag_tri(unused, tid, 0, source, p, first, cand,",
).replace(
    "evaluate_triangle(source, p, first, candidate,",
    "diag_tri(unused, tid, 2, source, p, first, candidate,",
)
v = v.replace(
    "                        if box_distance_squared(tree.lower",
    "                        if wp.static(not ee):\n                            unused[tid, 4] = unused[tid, 4] + 1\n                        if box_distance_squared(tree.lower",
)
v = v.replace(
    "                candidate = tree.order[index]",
    "                if wp.static(not ee):\n                    unused[tid, 7] = unused[tid, 7] + 1\n                candidate = tree.order[index]",
)
v = v.replace(
    "    def reset(self):",
    "        self.diag = wp.zeros((len(rest_positions),21),dtype=int,device=self.device)\n\n    def reset(self):",
).replace("targets, self.unused,", "targets, self.diag,")
Path("diagV.py").write_text(v)
