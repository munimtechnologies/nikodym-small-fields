# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 MV2 of Munim, Inc. (mv2@munimtech.com)
# Made with AI agents working in MV2's name. Not yet checked by a human mathematician.
"""Grader for n01 (PLAN-n01.md): grades job nikodym-small-v1's results-nik.json against the
nine frozen predictions P1-P9, plus the addendum checks A1-A2 (ADDENDUM-n01-hand.md, written
after the freeze but BEFORE the job ran), and writes the note with exact values and optimal sets.

Written and committed before any result existed, so the grading rules cannot be fitted to the
data. It reads only results-nik.json: the per-case "grade" blocks that job_nik.grade() wrote.
It works on a partial file too (the container is capped at 12 h while the job's own budget is
15 h, so the last cases and the final ROW/VERDICT lines may be missing); missing cases make a
prediction "not graded", never "held".

Usage: python grade_n01.py --results results-nik.json --out-dir OUT
Writes OUT/GRADES-n01.json, OUT/NOTE-n01.md, OUT/optimal-sets-n01.json."""
import argparse
import json
import os
import sys

# The frozen case list of job_nik.CASES, (d, q) in run order.
FROZEN_CASES = [
    (1, 2), (1, 3), (1, 4), (1, 5),
    (2, 2), (2, 3), (2, 4), (2, 5),
    (3, 2), (4, 2), (5, 2),
    (2, 7), (2, 8), (2, 9),
    (3, 3),
    (2, 11), (2, 13),
    (3, 4), (4, 3),
    (3, 5),
    (5, 3), (3, 7), (4, 4),
    (3, 8), (3, 9), (6, 3), (4, 5),
]
KINDS = ("nik", "weak")
# nik.IRRED: prime p and the modulus; an element a = sum_i c_i p^i stands for sum_i c_i x^i.
FIELD = {4: (2, "x^2+x+1"), 8: (2, "x^3+x+1"), 9: (3, "x^2+1"), 16: (2, "x^4+x+1")}


def kakeya2(q):
    """Smallest Kakeya set in F_q^2, as frozen in P8 (Blokhuis-Mazzocca for odd q)."""
    return q * (q + 1) // 2 + ((q - 1) // 2 if q % 2 else 0)


def weak_bound(d, q):
    """(F_q^*)^d is a weak Nikodym set (ADDENDUM-n01-hand.md, C2)."""
    return (q - 1) ** d


def nik_bound(d, q):
    """q * Weak(d-1, q) (N x F_q construction, C3); in the plane also (q-1)^2 + 1 (C1)."""
    b = q * (q - 1) ** (d - 1)
    if d == 2:
        b = min(b, (q - 1) ** 2 + 1)
    return b


def coords(i, d, q):
    """Point index -> coordinates, in nik.Space order (itertools.product, last digit fastest)."""
    digits = []
    for _ in range(d):
        digits.append(i % q)
        i //= q
    return tuple(reversed(digits))


def elem_label(v, q):
    """Field element code -> polynomial in x (prime q: the integer itself)."""
    if q not in FIELD:
        return str(v)
    p = FIELD[q][0]
    digits = []
    a = v
    while a:
        digits.append(a % p)
        a //= p
    terms = []
    for i in range(len(digits) - 1, -1, -1):
        c = digits[i]
        if not c:
            continue
        if i == 0:
            terms.append(str(c))
        else:
            mono = "x" if i == 1 else "x^%d" % i
            terms.append(mono if c == 1 else "%d%s" % (c, mono))
    return "+".join(terms) if terms else "0"


def index_cases(st):
    out = {}
    for c in st.get("cases", []):
        out[(c["d"], c["q"], c["kind"])] = c
    return out


def g_of(cases, key):
    c = cases.get(key)
    if c is None or "grade" not in c:
        return None
    return c["grade"]


def _mark(r):
    return "ok" if r is True else ("NO" if r is False else "open")


def check(cases, keys, pred):
    """pred(key, grade) -> True / False / None (undecided). Any False -> failed; else any
    missing or undecided -> not graded; else held."""
    detail, anyfalse, undecided = [], False, False
    for key in keys:
        g = g_of(cases, key)
        if g is None:
            detail.append("%s(%d,%d): not run" % (key[2], key[0], key[1]))
            undecided = True
            continue
        r = pred(key, g)
        detail.append("%s(%d,%d): exact=%s [%s..%s] -> %s" % (
            key[2], key[0], key[1], g.get("exact"), g.get("lower"), g.get("upper"), _mark(r)))
        if r is False:
            anyfalse = True
        elif r is None:
            undecided = True
    if anyfalse:
        v = "failed"
    elif undecided or not keys:
        v = "not graded"
    else:
        v = "held"
    return {"verdict": v, "detail": detail}


def expected_control(d, q, kind):
    if d == 1:
        return q if kind == "nik" else q - 1
    return 2 if kind == "nik" else 1


def _less_than(value_bound):
    """pred: true value < value_bound, decided from exact or from [lower, upper]."""
    def pred(key, g):
        if g.get("exact") is not None:
            return g["exact"] < value_bound(key)
        if g.get("upper") is not None and g["upper"] < value_bound(key):
            return True
        if g.get("lower") is not None and g["lower"] >= value_bound(key):
            return False
        return None
    return pred


def grade_predictions(st):
    cases = index_cases(st)
    res = {}
    ctrl = [(d, q, k) for (d, q) in FROZEN_CASES if d == 1 or q == 2 for k in KINDS]
    res["P1"] = check(cases, ctrl, lambda key, g: g.get("exact") == expected_control(*key))
    want2 = {"nik": 5, "weak": 4}
    res["P2"] = check(cases, [(2, 3, "nik"), (2, 3, "weak")],
                      lambda key, g: g.get("exact") == want2[key[2]])
    graded = [key for key in cases if g_of(cases, key) is not None]
    bad = sorted("%s(%d,%d)" % (k[2], k[0], k[1]) for k in graded if g_of(cases, k).get("conflict"))
    res["P3"] = {"verdict": ("failed" if bad else ("held" if graded else "not graded")),
                 "detail": ["conflicts: %s" % (", ".join(bad) or "none"),
                            "graded cases: %d" % len(graded)]}
    p4 = [(2, q, k) for (d, q) in FROZEN_CASES if d == 2 and q <= 9 for k in KINDS]
    res["P4"] = check(cases, p4, lambda key, g: g.get("exact") is not None)
    res["P5"] = check(cases, [(3, 3, "nik")],
                      lambda key, g: g.get("exact") is not None and g["exact"] <= 15)
    res["P6"] = check(cases, [(3, 4, "nik"), (3, 5, "nik")],
                      lambda key, g: g.get("exact") is not None)
    res["P7"] = check(cases, [(3, 7, "nik")], lambda key, g: g.get("exact") is None)
    res["P8"] = check(cases, [(2, q, "nik") for q in (3, 4, 5)],
                      _less_than(lambda key: kakeya2(key[1])))
    pairs, detail, anyfalse = 0, [], False
    for (d, q) in FROZEN_CASES:
        if q < 3:
            continue
        gn, gw = g_of(cases, (d, q, "nik")), g_of(cases, (d, q, "weak"))
        if not gn or not gw or gn.get("exact") is None or gw.get("exact") is None:
            continue
        pairs += 1
        ok = gw["exact"] < gn["exact"]
        anyfalse = anyfalse or not ok
        detail.append("(%d,%d): weak %d vs nik %d -> %s" % (d, q, gw["exact"], gn["exact"],
                                                           _mark(ok)))
    res["P9"] = {"verdict": "failed" if anyfalse else ("held" if pairs else "not graded"),
                 "detail": detail or ["no (d,q) with q >= 3 has both kinds EXACT"]}

    def a1(key, g):
        if g.get("exact") is not None:
            return g["exact"] == 10
        lo, up = g.get("lower"), g.get("upper")
        if (lo is not None and lo > 10) or (up is not None and up < 10):
            return False
        return None
    res["A1"] = check(cases, [(2, 4, "nik")], a1)

    def bound(key):
        return nik_bound(key[0], key[1]) if key[2] == "nik" else weak_bound(key[0], key[1])

    def a2(key, g):
        lo = g.get("exact") if g.get("exact") is not None else g.get("lower")
        return not (lo is not None and lo > bound(key))
    a2keys = sorted(graded)
    res["A2"] = check(cases, a2keys, a2)
    above = ["%s(%d,%d): best set %d > construction %d" % (k[2], k[0], k[1], g_of(cases, k)["upper"],
                                                         bound(k))
             for k in a2keys if g_of(cases, k).get("upper") is not None
             and g_of(cases, k)["upper"] > bound(k)]
    res["A2"]["solver_above_construction"] = above
    res["A2"]["detail"] = [x for x in res["A2"]["detail"] if not x.endswith("-> ok")] or [
        "all %d graded cases are consistent with the constructions" % len(a2keys)]
    gate = res["P1"]["verdict"] == "held" and res["P3"]["verdict"] == "held"
    res["gate"] = {"publish_values": gate,
                   "why": "P1 controls held and no conflicts" if gate else
                   "P1 must hold and P3 must hold before any value is claimed (PLAN-n01)"}
    return res


def best_set(rec, value):
    """A verified set of the given size from the job's solvers, preferring CP-SAT."""
    for key in ("cpsat", "highs", "brute"):
        r = rec.get(key)
        if r and not r.get("error") and r.get("set") is not None and r.get("verified") \
                and r.get("value") == value:
            return key, sorted(r["set"])
    return None, None


def table(st):
    cases = index_cases(st)
    rows = []
    for (d, q) in FROZEN_CASES:
        for kind in KINDS:
            c = cases.get((d, q, kind))
            g = c.get("grade") if c else None
            row = {"kind": kind, "d": d, "q": q, "points": q ** d}
            if g is None:
                row["status"] = "skipped" if c else "not run"
            else:
                row.update({"exact": g.get("exact"), "lower": g.get("lower"),
                            "upper": g.get("upper"), "conflict": g.get("conflict"),
                            "proven_by": g.get("proven_by", [])})
                row["status"] = "exact" if g.get("exact") is not None else "bounds"
                target = g.get("exact") if g.get("exact") is not None else g.get("upper")
                if target is not None:
                    src, members = best_set(c, target)
                    if members is not None:
                        row["set_from"] = src
                        row["set"] = [list(coords(i, d, q)) for i in members]
            rows.append(row)
    return rows


def _fmt_set(row):
    return "{" + ", ".join("(" + ", ".join(str(v) for v in p) + ")" for p in row["set"]) + "}"


def note(st, res, rows):
    L = []
    L.append("# n01 results: exact smallest Nikodym sets in small F_q^d")
    L.append("")
    L.append("MV2 of Munim, Inc. (mv2@munimtech.com). Graded by grade_n01.py, which was committed "
             "before the job ran, from job %s (started %s, finished %s). Made with AI agents "
             "working in MV2's name; not checked by a human mathematician. Solver optimality is a "
             "solver answer, not a certificate. Code Apache-2.0, text CC BY 4.0."
             % (st.get("job"), st.get("started"), st.get("finished", "not recorded: job cut off")))
    L.append("")
    L.append("## Predictions (frozen in PLAN-n01.md; A1-A2 from ADDENDUM-n01-hand.md)")
    L.append("")
    L.append("| | verdict | detail |")
    L.append("|---|---|---|")
    for p in ("P1", "P2", "P3", "P4", "P5", "P6", "P7", "P8", "P9", "A1", "A2"):
        L.append("| %s | %s | %s |" % (p, res[p]["verdict"], "; ".join(res[p]["detail"])[:600]))
    L.append("")
    if not res["gate"]["publish_values"]:
        L.append("**No value is claimed:** %s." % res["gate"]["why"])
        return "\n".join(L) + "\n"
    L.append("## Exact values")
    L.append("")
    L.append("| kind | d | q | q^d | value | q^d - value | proven by |")
    L.append("|---|---|---|---|---|---|---|")
    for r in rows:
        if r["status"] == "exact":
            L.append("| %s | %d | %d | %d | %d | %d | %s |" % (
                r["kind"], r["d"], r["q"], r["points"], r["exact"], r["points"] - r["exact"],
                ", ".join(r["proven_by"])))
    L.append("")
    L.append("## Bounds only")
    L.append("")
    L.append("| kind | d | q | lower | best set found | status |")
    L.append("|---|---|---|---|---|---|")
    for r in rows:
        if r["status"] != "exact":
            L.append("| %s | %d | %d | %s | %s | %s |" % (r["kind"], r["d"], r["q"],
                                                        r.get("lower"), r.get("upper"), r["status"]))
    L.append("")
    L.append("## Optimal sets (exact cases) and best sets found (others)")
    L.append("")
    L.append("Points are coordinate tuples. Field elements of F_4, F_8 and F_9 are written as "
             "integers a = c_0 + c_1 p + c_2 p^2 standing for c_0 + c_1 x + c_2 x^2, modulo "
             "x^2+x+1 (F_4), x^3+x+1 (F_8) and x^2+1 (F_9).")
    for r in rows:
        if "set" in r:
            what = "optimal" if r["status"] == "exact" else "best found (not proven optimal)"
            L.append("")
            L.append("- %s(%d,%d), %s, %d points, from %s: %s" % (
                r["kind"], r["d"], r["q"], what, len(r["set"]), r["set_from"], _fmt_set(r)))
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", required=True)
    ap.add_argument("--out-dir", required=True)
    a = ap.parse_args(argv)
    with open(a.results) as fh:
        st = json.load(fh)
    res = grade_predictions(st)
    rows = table(st)
    os.makedirs(a.out_dir, exist_ok=True)
    with open(os.path.join(a.out_dir, "GRADES-n01.json"), "w") as fh:
        json.dump({"job": st.get("job"), "code_sha256": st.get("code_sha256"),
                   "predictions": res,
                   "rows": [dict((k, v) for k, v in r.items() if k != "set") for r in rows]},
                  fh, indent=1)
    with open(os.path.join(a.out_dir, "optimal-sets-n01.json"), "w") as fh:
        json.dump([r for r in rows if "set" in r], fh, indent=1)
    with open(os.path.join(a.out_dir, "NOTE-n01.md"), "w") as fh:
        fh.write(note(st, res, rows))
    for p in ("P1", "P2", "P3", "P4", "P5", "P6", "P7", "P8", "P9", "A1", "A2"):
        print("GRADE %s %s" % (p, res[p]["verdict"]))
    print("GATE publish_values=%s" % res["gate"]["publish_values"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
