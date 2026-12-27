# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 MV2 of Munim, Inc. (mv2@munimtech.com)
# Made with AI agents working in MV2's name. Not yet checked by a human mathematician.
"""Job nikodym-small-v1: exact smallest Nikodym and weak Nikodym sets in F_q^d for small
cases, by CP-SAT (encoding A), HiGHS (encoding B) and, for tiny cases, exhaustive search;
every returned set is re-checked by the direct checker (C). Plan and frozen predictions:
PLAN-n01.md. Rules for calling a value EXACT are in grade() below and in the plan.

Output: /out/results-nik.json (rewritten after every case) and one CASE line per case."""
import argparse
import hashlib
import json
import os
import platform
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import nik as K  # noqa: E402

# (d, q, cp-sat seconds, highs seconds or 0 to skip, brute seconds or 0 to skip)
CASES = [
    (1, 2, 30, 30, 30), (1, 3, 30, 30, 30), (1, 4, 30, 30, 30), (1, 5, 30, 30, 30),
    (2, 2, 30, 30, 30), (2, 3, 60, 60, 60), (2, 4, 60, 60, 120), (2, 5, 120, 120, 600),
    (3, 2, 30, 30, 30), (4, 2, 30, 30, 60), (5, 2, 60, 60, 0),
    (2, 7, 600, 600, 0), (2, 8, 600, 600, 0), (2, 9, 900, 900, 0),
    (3, 3, 900, 900, 1800),
    (2, 11, 1200, 900, 0), (2, 13, 1200, 900, 0),
    (3, 4, 2400, 1800, 0), (4, 3, 2400, 1800, 0),
    (3, 5, 3600, 1800, 0),
    (5, 3, 3600, 0, 0), (3, 7, 3600, 1800, 0), (4, 4, 3600, 0, 0),
    (3, 8, 3600, 0, 0), (3, 9, 3600, 0, 0), (6, 3, 3600, 0, 0), (4, 5, 3600, 0, 0),
]


def sha(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def run_tests():
    try:
        p = subprocess.run([sys.executable, "-m", "unittest", "-v", "test_nik"], cwd=HERE,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                           timeout=3600)
        return {"ok": p.returncode == 0, "tail": p.stdout[-4000:]}
    except Exception as exc:
        return {"ok": False, "tail": repr(exc)}


def grade(rec, n):
    """Frozen rule (PLAN-n01): value v is EXACT when every returned set passed checker C,
    nothing conflicts, and at least TWO independent methods prove v (CP-SAT proven,
    HiGHS proven, brute finished). Otherwise report [lower, upper]:
    lower = largest proven lower bound, upper = smallest verified set."""
    proven, lowers, uppers = [], [], []
    conflict = False
    for key in ("cpsat", "highs", "brute"):
        r = rec.get(key)
        if not r or r.get("error"):
            continue
        if r.get("set") is not None:
            if not r.get("verified"):
                conflict = True                    # a solver returned a non-Nikodym set
            else:
                uppers.append(r["value"])
        if key == "brute":
            if r.get("finished") and r.get("value") is not None:
                proven.append(("brute", r["value"]))
                lowers.append(r["value"])
            elif r.get("last_size_cleared") is not None:
                lowers.append(r["last_size_cleared"] + 1)
        else:
            if r.get("bound") is not None:
                lowers.append(r["bound"])
            if r.get("proven"):
                proven.append((key, r["value"]))
    lower = max(lowers) if lowers else None
    upper = min(uppers) if uppers else None
    if lower is not None and upper is not None and lower > upper:
        conflict = True
    vals = set(v for _, v in proven)
    if len(vals) > 1:
        conflict = True
    exact = None
    if not conflict and len(proven) >= 2 and len(vals) == 1:
        exact = proven[0][1]
    return {"exact": exact, "lower": lower, "upper": upper, "conflict": conflict,
            "proven_by": [k for k, _ in proven], "n": n}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default="/out")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--budget-hours", type=float, default=15.0)
    ap.add_argument("--weak-factor", type=float, default=0.5)
    args = ap.parse_args(argv)
    t_start = time.time()
    deadline = t_start + 3600.0 * args.budget_hours
    os.makedirs(args.out_dir, exist_ok=True)
    st = {"job": "nikodym-small-v1", "made_with": "AI agents working in MV2's name",
          "args": vars(args),
          "code_sha256": dict((f, sha(os.path.join(HERE, f)))
                              for f in ("nik.py", "job_nik.py", "test_nik.py")),
          "machine": {"cpus": os.cpu_count(), "python": platform.python_version(),
                      "platform": platform.platform()},
          "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "cases": []}
    for mod in ("ortools", "highspy"):
        try:
            m = __import__(mod)
            st[mod] = getattr(m, "__version__", "?")
        except Exception as exc:
            st[mod] = "missing: %r" % exc
    print("CODE %s" % json.dumps(st["code_sha256"], sort_keys=True), flush=True)
    print("TOOLS ortools=%s highspy=%s" % (st["ortools"], st["highspy"]), flush=True)
    st["tests"] = run_tests()
    print("TESTS %s" % ("OK" if st["tests"]["ok"] else "FAILED"), flush=True)
    print(st["tests"]["tail"][-2500:], flush=True)
    path = os.path.join(args.out_dir, "results-nik.json")

    def save():
        with open(path + ".tmp", "w") as fh:
            json.dump(st, fh, indent=1)
        os.replace(path + ".tmp", path)

    save()
    for d, q, t_cp, t_hi, t_br in CASES:
        for weak in (False, True):
            f = args.weak_factor if weak else 1.0
            need = f * (t_cp + t_hi + t_br) + 120
            kind = "weak" if weak else "nik"
            if time.time() + need > deadline:
                print("SKIP d=%d q=%d kind=%s (budget)" % (d, q, kind), flush=True)
                st["cases"].append({"d": d, "q": q, "kind": kind, "skipped": "budget"})
                continue
            sp = K.Space(d, q)
            rec = {"d": d, "q": q, "kind": kind, "points": sp.n}
            if t_br:
                try:
                    rec["brute"] = K.brute(sp, weak=weak, seconds=f * t_br)
                except Exception as exc:
                    rec["brute"] = {"error": repr(exc)[-400:]}
            try:
                rec["cpsat"] = K.solve_cpsat(sp, weak=weak, seconds=f * t_cp,
                                             workers=args.workers)
            except Exception as exc:
                rec["cpsat"] = {"error": repr(exc)[-400:]}
            if t_hi:
                try:
                    rec["highs"] = K.solve_highs(sp, weak=weak, seconds=f * t_hi)
                except Exception as exc:
                    rec["highs"] = {"error": repr(exc)[-400:]}
            for key in ("brute", "cpsat", "highs"):
                r = rec.get(key)
                if r and r.get("set") is not None:
                    r["verified"] = K.is_nikodym(sp, r["set"], weak=weak)
            rec["grade"] = g = grade(rec, sp.n)
            st["cases"].append(rec)
            save()
            short = []
            for key in ("brute", "cpsat", "highs"):
                r = rec.get(key)
                if r is None:
                    continue
                if r.get("error"):
                    short.append("%s=ERROR" % key)
                elif key == "brute":
                    short.append("brute=%s/%s/%ss" % (r.get("value"), "fin" if r.get("finished")
                                                      else "cut@%s" % r.get("last_size_cleared"),
                                                      r.get("seconds")))
                else:
                    short.append("%s=%s[%s..%s]%s/%ss" % (key, r.get("status"), r.get("bound"),
                                                         r.get("value"),
                                                         "" if r.get("verified", True) else "!BADSET",
                                                         r.get("seconds")))
            print("CASE d=%d q=%d kind=%s n=%d %s -> exact=%s lower=%s upper=%s conflict=%s "
                  "proven_by=%s" % (d, q, kind, sp.n, " ".join(short), g["exact"], g["lower"],
                                    g["upper"], g["conflict"], ",".join(g["proven_by"])),
                  flush=True)
    conflicts = sum(1 for c in st["cases"] if c.get("grade", {}).get("conflict"))
    exact = [c for c in st["cases"] if c.get("grade", {}).get("exact") is not None]
    print("TABLE (kind d q exact lower upper q^d-upper)", flush=True)
    for c in st["cases"]:
        g = c.get("grade")
        if not g:
            continue
        up = g["upper"]
        print("ROW %s %d %d %s %s %s %s" % (c["kind"], c["d"], c["q"], g["exact"], g["lower"],
                                            up, (c["q"] ** c["d"] - up) if up is not None
                                            else None), flush=True)
    controls = all(
        c.get("grade", {}).get("exact") == (
            (c["q"] if c["kind"] == "nik" else c["q"] - 1) if c["d"] == 1 else
            (2 if c["kind"] == "nik" else 1))
        for c in st["cases"] if (c["d"] == 1 or c["q"] == 2) and "grade" in c)
    st["verdict"] = {"tests": st["tests"]["ok"], "controls_ok": controls,
                     "conflicts": conflicts, "exact_cases": len(exact),
                     "cases_run": sum(1 for c in st["cases"] if "grade" in c)}
    st["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    st["wall_seconds"] = round(time.time() - t_start, 1)
    save()
    print("VERDICT %s" % " ".join("%s=%s" % (k, st["verdict"][k]) for k in sorted(st["verdict"])),
          flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
