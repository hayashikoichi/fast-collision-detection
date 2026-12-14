import csv
import itertools
import json
import sys
from pathlib import Path
from statistics import mean, median


def us(row, t):
    return 1000 * median(row["samples"][t])


def pairs(ds):
    return [mean(x) for x in zip(ds[::2], ds[1::2])]


def report(name):
    with open(name + ".jsonl") as f:
        rows = list(map(json.loads, f))
    data = []
    for i, it in itertools.groupby(rows, lambda r: r["i"]):
        r = list(it)
        assert [x["j"] for x in r] == list(range(8))
        assert all(x["matched"] > 0 for x in r)
        assert all(
            list(a["samples"]) == list(b["samples"])[::-1]
            for a, b in zip(r[::2], r[1::2])
        )

        def calc(tag, r=r):
            return [us(x, tag) for x in r]

        def diff(tag, ref):
            return [a - b for a, b in zip(calc(tag), calc(ref))]

        for t in sorted(r[0]["samples"]):
            d = diff(t, "L")
            data.append(
                {
                    "scene": r[0]["name"],
                    "i": i,
                    "tag": t,
                    "n": len(r),
                    "us": mean(calc(t)),
                    "delta": mean(d),
                    "minpair": min(pairs(d)),
                    "maxpair": max(pairs(d)),
                    "wins": sum(v < 0 for v in d),
                    "vsV": mean(diff(t, "V")),
                }
            )
        if "group" in r[0]["samples"]:
            for t, b in [
                ("group", "refit"),
                ("both", "group"),
                ("group", "dyn"),
                ("group", "flat"),
                ("group", "passall"),
                ("glate", "group"),
                ("gvr", "group"),
            ]:
                if not {t, b} <= set(r[0]["samples"]):
                    continue
                d = diff(t, b)
                print(
                    i,
                    t,
                    "-",
                    b,
                    *(round(y, 2) for y in (mean(d), min(pairs(d)), max(pairs(d)))),
                )
    if data:
        with open(Path(name).name + ".csv", "x") as f:
            w = csv.DictWriter(f, fieldnames=data[0])
            w.writeheader()
            w.writerows(data)
        for a in data:
            print(
                a["i"],
                a["tag"],
                *[
                    round(a[k], 2)
                    for k in ("us", "delta", "minpair", "maxpair", "wins", "vsV")
                ],
            )


for p in sys.argv[1:]:
    report(p.removesuffix(".jsonl"))
