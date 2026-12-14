from generate12 import *

g = Path("probe_group.py").read_text()
i = g.index("                            if (boxes.group_max[group] <= owner")
j = g.index("                            for leaf in range(group * 8", i)
assert g[i:j].count("continue") == 1
Path("probe_flat.py").write_text(g[:i] + g[j:])
f = g[:i] + g[i:j].replace("> limit):", "> limit) and state[3] == 0:") + g[j:]
assert f != g
Path("probe_passall.py").write_text(f)
s = Path("probe_dyn.py").read_text()
a = s.index("                            hit = (boxes.leaf_max[leaf] > owner and")
b = s.index("                            mask |=", a)
s = (
    s[:a]
    + """                            leaf_dist = box_distance_squared(boxes.leaf_lo[leaf], boxes.leaf_hi[leaf], lo, hi)
                            hit = boxes.leaf_max[leaf] > owner and leaf_dist <= limit
"""
    + s[b:]
)
Path("probe_first.py").write_text(s)
