# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 MV2 of Munim, Inc. (mv2@munimtech.com)
# Made with AI agents working in MV2's name.
"""Unit tests for grade_n01.py on hand-made result files (no solver needed)."""
import json
import os
import shutil
import tempfile
import unittest

import grade_n01 as G


def case(d, q, kind, exact, lower=None, upper=None, conflict=False, members=None):
    if exact is not None:
        lower = exact if lower is None else lower
        upper = exact if upper is None else upper
    rec = {"d": d, "q": q, "kind": kind, "points": q ** d,
           "grade": {"exact": exact, "lower": lower, "upper": upper, "conflict": conflict,
                     "proven_by": ["cpsat", "highs"] if exact is not None else [], "n": q ** d}}
    if members is not None:
        rec["cpsat"] = {"value": len(members), "set": list(members), "verified": True,
                        "status": "OPTIMAL"}
    return rec


def controls():
    out = []
    for (d, q) in G.FROZEN_CASES:
        if d == 1 or q == 2:
            for kind in G.KINDS:
                out.append(case(d, q, kind, G.expected_control(d, q, kind)))
    return out


# Nik(2,3): the cross {(0,0),(1,0),(2,0),(0,1),(0,2)} = indices 0,3,6,1,2.
CROSS = [0, 1, 2, 3, 6]
# Weak(2,3): {(0,0),(0,1),(1,0),(1,1)} = indices 0,1,3,4.
SQUARE = [0, 1, 3, 4]


def full():
    cs = controls()
    cs.append(case(2, 3, "nik", 5, members=CROSS))
    cs.append(case(2, 3, "weak", 4, members=SQUARE))
    cs.append(case(2, 4, "nik", 10))
    cs.append(case(2, 4, "weak", 7))
    cs.append(case(2, 5, "nik", None, lower=15, upper=17))
    return {"job": "nikodym-small-v1", "started": "s", "cases": cs}


class Basics(unittest.TestCase):
    def test_kakeya(self):
        self.assertEqual([G.kakeya2(q) for q in (3, 4, 5)], [7, 10, 17])

    def test_coords(self):
        self.assertEqual(G.coords(3, 2, 3), (1, 0))
        self.assertEqual(G.coords(5, 2, 3), (1, 2))
        self.assertEqual(G.coords(0, 3, 4), (0, 0, 0))
        self.assertEqual(G.coords(63, 3, 4), (3, 3, 3))

    def test_labels(self):
        self.assertEqual(G.elem_label(3, 4), "x+1")
        self.assertEqual(G.elem_label(5, 9), "x+2")
        self.assertEqual(G.elem_label(6, 9), "2x")
        self.assertEqual(G.elem_label(4, 8), "x^2")
        self.assertEqual(G.elem_label(0, 4), "0")
        self.assertEqual(G.elem_label(2, 5), "2")

    def test_bounds(self):
        self.assertEqual(G.nik_bound(2, 3), 5)
        self.assertEqual(G.weak_bound(2, 3), 4)
        self.assertEqual(G.nik_bound(2, 4), 10)
        self.assertEqual(G.nik_bound(3, 3), 12)
        self.assertEqual(G.nik_bound(1, 5), 5)
        self.assertEqual(G.weak_bound(1, 5), 4)
        self.assertEqual(G.nik_bound(4, 2), 2)
        self.assertEqual(G.weak_bound(5, 2), 1)


class Predictions(unittest.TestCase):
    def test_p1_states(self):
        st = full()
        self.assertEqual(G.grade_predictions(st)["P1"]["verdict"], "held")
        st2 = full()
        st2["cases"][0]["grade"]["exact"] = 99
        self.assertEqual(G.grade_predictions(st2)["P1"]["verdict"], "failed")
        st3 = full()
        del st3["cases"][0]
        self.assertEqual(G.grade_predictions(st3)["P1"]["verdict"], "not graded")

    def test_p2_p8_a1(self):
        r = G.grade_predictions(full())
        self.assertEqual(r["P2"]["verdict"], "held")
        self.assertEqual(r["P8"]["verdict"], "failed")       # 10 is not < K(2,4) = 10
        self.assertEqual(r["A1"]["verdict"], "held")
        st = full()
        st["cases"] = [c for c in st["cases"] if not (c["d"] == 2 and c["q"] == 4)]
        st["cases"].append(case(2, 4, "nik", None, lower=9, upper=10))
        st["cases"].append(case(2, 5, "nik", 16))
        st["cases"] = [c for c in st["cases"]
                       if not (c["d"] == 2 and c["q"] == 5 and c["grade"]["exact"] is None)]
        r2 = G.grade_predictions(st)
        self.assertEqual(r2["P8"]["verdict"], "not graded")  # q=4 open, q=3 and q=5 ok
        self.assertEqual(r2["A1"]["verdict"], "not graded")

    def test_p3_gate(self):
        r = G.grade_predictions(full())
        self.assertEqual(r["P3"]["verdict"], "held")
        self.assertTrue(r["gate"]["publish_values"])
        st = full()
        st["cases"][-1]["grade"]["conflict"] = True
        r2 = G.grade_predictions(st)
        self.assertEqual(r2["P3"]["verdict"], "failed")
        self.assertFalse(r2["gate"]["publish_values"])

    def test_p4_p5_p6_p7_not_run(self):
        r = G.grade_predictions(full())
        self.assertEqual(r["P4"]["verdict"], "failed")       # weak(2,5) missing, nik(2,5) inexact
        for p in ("P5", "P6", "P7"):
            self.assertEqual(r[p]["verdict"], "not graded")

    def test_p5_p6_p7_values(self):
        st = full()
        st["cases"] += [case(3, 3, "nik", 12), case(3, 4, "nik", 30),
                        case(3, 5, "nik", None, lower=50, upper=70),
                        case(3, 7, "nik", None, lower=100, upper=200)]
        r = G.grade_predictions(st)
        self.assertEqual(r["P5"]["verdict"], "held")
        self.assertEqual(r["P6"]["verdict"], "failed")
        self.assertEqual(r["P7"]["verdict"], "held")

    def test_p9(self):
        r = G.grade_predictions(full())
        self.assertEqual(r["P9"]["verdict"], "held")         # (2,3) 4<5 and (2,4) 7<10
        st = full()
        st["cases"] += [case(3, 3, "nik", 9), case(3, 3, "weak", 9)]
        self.assertEqual(G.grade_predictions(st)["P9"]["verdict"], "failed")

    def test_a2(self):
        r = G.grade_predictions(full())
        self.assertEqual(r["A2"]["verdict"], "held")
        self.assertEqual(r["A2"]["solver_above_construction"], [])
        st = full()
        st["cases"].append(case(3, 3, "weak", 9, lower=9, upper=9))
        r2 = G.grade_predictions(st)                          # 9 > (3-1)^3 = 8: a bug
        self.assertEqual(r2["A2"]["verdict"], "failed")
        st3 = full()
        st3["cases"].append(case(3, 3, "nik", None, lower=8, upper=14))
        r3 = G.grade_predictions(st3)
        self.assertEqual(r3["A2"]["verdict"], "held")
        self.assertEqual(len(r3["A2"]["solver_above_construction"]), 1)


class Output(unittest.TestCase):
    def test_table_and_note(self):
        st = full()
        rows = G.table(st)
        self.assertEqual(len(rows), 2 * len(G.FROZEN_CASES))
        r23 = [r for r in rows if r["d"] == 2 and r["q"] == 3 and r["kind"] == "nik"][0]
        self.assertEqual(r23["set"], [[0, 0], [0, 1], [0, 2], [1, 0], [2, 0]])
        self.assertEqual(r23["set_from"], "cpsat")
        r25 = [r for r in rows if r["d"] == 2 and r["q"] == 5 and r["kind"] == "nik"][0]
        self.assertEqual(r25["status"], "bounds")
        self.assertNotIn("set", r25)
        text = G.note(st, G.grade_predictions(st), rows)
        self.assertIn("| nik | 2 | 3 | 9 | 5 | 4 | cpsat, highs |", text)
        self.assertIn("{(0, 0), (0, 1), (0, 2), (1, 0), (2, 0)}", text)

    def test_note_withheld(self):
        st = full()
        st["cases"][0]["grade"]["exact"] = 99
        text = G.note(st, G.grade_predictions(st), G.table(st))
        self.assertIn("No value is claimed", text)
        self.assertNotIn("## Exact values", text)

    def test_main_end_to_end(self):
        d = tempfile.mkdtemp()
        try:
            path = os.path.join(d, "results-nik.json")
            with open(path, "w") as fh:
                json.dump(full(), fh)
            self.assertEqual(G.main(["--results", path, "--out-dir", os.path.join(d, "o")]), 0)
            with open(os.path.join(d, "o", "GRADES-n01.json")) as fh:
                g = json.load(fh)
            self.assertEqual(g["predictions"]["P2"]["verdict"], "held")
            with open(os.path.join(d, "o", "optimal-sets-n01.json")) as fh:
                sets = json.load(fh)
            self.assertEqual(len(sets), 2)
        finally:
            shutil.rmtree(d)


if __name__ == "__main__":
    unittest.main()
