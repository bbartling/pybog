"""Compare simulated outputs with expectations worked out independently of the models.

usage: assess.py <folder with T1.csv ... T6.csv>
"""
import csv
import sys
from pathlib import Path

DAY = 86400.0
TOL = 1e-3
STOP = {"T1": 2500, "T2": 7000, "T3": 15000, "T4": 1000, "T5": 15000, "T6": 40 * DAY}


def load(path):
    with open(path) as f:
        rows = [{k: float(v) for k, v in r.items()} for r in csv.DictReader(f)]
    if not rows or rows[-1]["time"] < STOP[path.stem] - TOL:
        sys.exit("FAIL %s did not reach its stop time" % path.name)
    return rows


def steps(rows, name):
    """Settled value changes: the last row at each instant, so event iterations do not count."""
    last = {}
    for r in rows:
        last[r["time"]] = r[name]
    out = []
    for t in sorted(last):
        if not out or abs(last[t] - out[-1][1]) > 1e-9:
            out.append((t, last[t]))
    return out


def same(got, want):
    return len(got) == len(want) and all(
        abs(a[0] - b[0]) < TOL and abs(a[1] - b[1]) < 1e-6 for a, b in zip(got, want))


def trim_respond(on, stop):
    """Spec arithmetic in plain Python. `on` is a list of (start, end) for the fan."""
    def req(t):
        for end, n in ((2460, 0), (2700, 3), (2940, 4), (5820, 7), (6060, 2)):
            if t < end:
                return n
        return 0
    out = [(0.0, 125.0)]
    for start, end in on:
        y = 125.0
        t = 0
        while t <= min(end, stop):
            if t > start + 600 and t < end:
                y = min(375.0, max(25.0, y - 12 + min(32, 15 * max(0, req(t) - 2))))
                if y != out[-1][1]:
                    out.append((float(t), y))
            t += 120
        if end < stop and out[-1][1] != 125.0:
            out.append((float(end), 125.0))
    return out


def main(folder):
    d = Path(folder)
    res = []

    def check(name, got, want):
        ok = same(got, want)
        res.append(ok)
        print(("PASS " if ok else "FAIL ") + name)
        if not ok:
            print("   got ", got[:40])
            print("   want", want[:40])

    def true(name, ok):
        res.append(bool(ok))
        print(("PASS " if ok else "FAIL ") + name)

    check("T1 enable and disable", steps(load(d / "T1.csv"), "dut.yEna"), [(0, 0), (600, 1), (1800, 0)])

    r = load(d / "T2.csv")
    check("T2 pulses, gaps, chatter", steps(r, "dut.yPum"),
          [(0, 0), (1000, 1), (1300, 0), (1480, 1), (3000, 0), (5000, 1), (5310, 0), (5500, 1), (5810, 0)])
    check("T2 request on at time zero", steps(r, "dutIni.yPum"), [(0, 1), (300, 0), (480, 1)])

    r = load(d / "T3.csv")
    check("T3 aligned start", steps(r, "dut.ySet"), trim_respond([(240, 12030), (12600, 1e9)], 15000))
    check("T3 unaligned start", steps(r, "dutOff.ySet"), trim_respond([(310, 12030), (12070, 1e9)], 15000))
    check("T3 fan on at time zero", steps(r, "dutIni.ySet"), trim_respond([(0, 1e9)], 15000))
    ys = [x["dut.ySet"] for x in r]
    true("T3 both limits reached and respected", min(ys) == 25 and max(ys) == 375)

    r = load(d / "T4.csv")
    true("T4 formula, max error %.1e K" % max(x["err"] for x in r), max(x["err"] for x in r) < 1e-9)

    r = load(d / "T5.csv")
    check("T5 staging sequence", steps(r, "dut.ySta"),
          [(0, 0), (1000, 1), (1900, 2), (4210, 1), (6201, 2), (9000, 0), (9100, 1), (10000, 2), (11900, 1), (13000, 0)])
    check("T5 enabled at time zero", steps(r, "dutIni.ySta"), [(0, 1), (900, 2)])

    r = load(d / "T6.csv")
    check("T6 pump 1", [(t / DAY, y) for t, y in steps(r, "dut.yPum1")],
          [(0, 0), (1, 1), (2, 0), (2.5, 1), (4, 0), (6, 1), (10, 0), (13, 1), (14, 0), (17, 1), (24, 0), (30, 1), (38, 0)])
    check("T6 pump 2", [(t / DAY, y) for t, y in steps(r, "dut.yPum2")],
          [(0, 0), (2, 1), (2.5, 0), (10, 1), (12, 0), (14, 1), (17, 0), (24, 1), (30, 0), (38, 1)])
    true("T6 never both pumps, event rows included", all(x["dut.yPum1"] + x["dut.yPum2"] < 1.5 for x in r))

    print("%d of %d checks passed" % (sum(res), len(res)))
    return 0 if all(res) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
