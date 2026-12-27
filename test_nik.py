# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 MV2 of Munim, Inc. (mv2@munimtech.com)
# Made with AI agents working in MV2's name. Not yet checked by a human mathematician.
"""Tests for nik.py (job nikodym-small-v1). Pure parts run anywhere; solver parts are
skipped when ortools / highspy are not installed."""
import itertools
import unittest

import nik as K


def have(mod):
    try:
        __import__(mod)
        return True
    except Exception:
        return False


class Field(unittest.TestCase):
    def test_axioms(self):
        for q in (2, 3, 4, 5, 7, 8, 9, 11, 13, 16):
            F = K.GF(q)
            R = range(q)
            for a in R:
                self.assertEqual(F.add[a][0], a)
                self.assertEqual(F.mul[a][1], a)
                self.assertEqual(F.mul[a][0], 0)
                self.assertEqual(F.add[a][F.neg[a]], 0)
                if a:
                    self.assertEqual(F.mul[a][F.inv[a]], 1)
                for b in R:
                    self.assertEqual(F.add[a][b], F.add[b][a])
                    self.assertEqual(F.mul[a][b], F.mul[b][a])
                    if a and b:
                        self.assertNotEqual(F.mul[a][b], 0, "zero divisor q=%d" % q)
            trip = list(itertools.product(R, repeat=3)) if q <= 9 else \
                [(a, b, c) for a in R for b in R for c in (0, 1, q - 1, q // 2)]
            for a, b, c in trip:
                self.assertEqual(F.add[F.add[a][b]][c], F.add[a][F.add[b][c]])
                self.assertEqual(F.mul[F.mul[a][b]][c], F.mul[a][F.mul[b][c]])
                self.assertEqual(F.mul[a][F.add[b][c]], F.add[F.mul[a][b]][F.mul[a][c]])

    def test_cyclic(self):
        for q in (4, 8, 9, 16, 7):
            F = K.GF(q)
            found = False
            for g in range(1, q):
                x, seen = 1, set()
                for _ in range(q - 1):
                    x = F.mul[x][g]
                    seen.add(x)
                if len(seen) == q - 1:
                    found = True
                    break
            self.assertTrue(found, q)

    def test_char(self):
        for q, p in ((4, 2), (8, 2), (9, 3), (16, 2)):
            F = K.GF(q)
            for a in range(q):
                s = 0
                for _ in range(p):
                    s = F.add[s][a]
                self.assertEqual(s, 0)


class Geometry(unittest.TestCase):
    def test_directions(self):
        for d, q in ((1, 5), (2, 3), (2, 4), (3, 3), (3, 4), (4, 2)):
            sp = K.Space(d, q)
            self.assertEqual(len(sp.directions()), (q ** d - 1) // (q - 1))

    def test_a_equals_b(self):
        for d, q in ((2, 2), (2, 3), (2, 4), (2, 5), (3, 3), (3, 4), (2, 9), (2, 8), (4, 2)):
            sp = K.Space(d, q)
            la = set()
            rays = sp.rays_a()
            for xi in range(sp.n):
                for r in rays[xi]:
                    self.assertEqual(len(set(r)), q - 1)
                    self.assertNotIn(xi, r)
                    la.add(frozenset([xi] + r))
            lb = set(frozenset(l) for l in sp.lines_b())
            self.assertEqual(la, lb, (d, q))
            self.assertEqual(len(lb), sp.expected_lines(), (d, q))
            for l in lb:
                self.assertEqual(len(l), q)

    def test_axis(self):
        sp = K.Space(3, 4)
        self.assertEqual(len(set(sp.axis)), 4)
        self.assertIn(sp.index[sp.zero], sp.axis)


class Checker(unittest.TestCase):
    def test_cross_plane3(self):
        sp = K.Space(2, 3)
        cross = [sp.index[p] for p in ((0, 0), (1, 0), (2, 0), (0, 1), (0, 2))]
        self.assertTrue(K.is_nikodym(sp, cross))
        line = [sp.index[p] for p in ((0, 0), (1, 0), (2, 0))]
        self.assertFalse(K.is_nikodym(sp, line))
        self.assertTrue(K.is_nikodym(sp, range(sp.n)))
        two = [sp.index[(a, b)] for a in range(3) for b in (0, 1)]
        self.assertTrue(K.is_nikodym(sp, two))

    def test_weak_line(self):
        sp = K.Space(1, 5)
        self.assertTrue(K.is_nikodym(sp, [1, 2, 3, 4], weak=True))
        self.assertFalse(K.is_nikodym(sp, [1, 2, 3, 4], weak=False))
        self.assertFalse(K.is_nikodym(sp, [2, 3, 4], weak=True))

    def test_q2(self):
        sp = K.Space(3, 2)
        self.assertTrue(K.is_nikodym(sp, [0, 1]))
        self.assertTrue(K.is_nikodym(sp, [5], weak=True))
        self.assertFalse(K.is_nikodym(sp, [5], weak=False))


class Brute(unittest.TestCase):
    def test_controls(self):
        for q in (2, 3, 4, 5):
            sp = K.Space(1, q)
            self.assertEqual(K.brute(sp)["value"], q)
            self.assertEqual(K.brute(sp, weak=True)["value"], q - 1)
        for d in (1, 2, 3):
            sp = K.Space(d, 2)
            self.assertEqual(K.brute(sp)["value"], 2)
            self.assertEqual(K.brute(sp, weak=True)["value"], 1)

    def test_plane3(self):
        sp = K.Space(2, 3)
        r = K.brute(sp)
        self.assertEqual(r["value"], 5)        # hand proof in PLAN-n01
        self.assertTrue(K.is_nikodym(sp, r["set"]))
        rw = K.brute(sp, weak=True)
        self.assertTrue(K.is_nikodym(sp, rw["set"], weak=True))
        self.assertEqual(rw["value"], 4)       # hand proof in PLAN-n01
        square = [sp.index[p] for p in ((0, 0), (0, 1), (1, 0), (1, 1))]
        self.assertTrue(K.is_nikodym(sp, square, weak=True))
        self.assertFalse(K.is_nikodym(sp, square, weak=False))


@unittest.skipUnless(have("ortools"), "ortools not installed")
class CpSat(unittest.TestCase):
    def test_plane3(self):
        sp = K.Space(2, 3)
        r = K.solve_cpsat(sp, seconds=30, workers=2)
        self.assertEqual(r["status"], "OPTIMAL")
        self.assertEqual(r["value"], 5)
        self.assertTrue(K.is_nikodym(sp, r["set"]))

    def test_vs_brute(self):
        for d, q in ((1, 4), (2, 4), (3, 2)):
            sp = K.Space(d, q)
            for weak in (False, True):
                r = K.solve_cpsat(sp, weak=weak, seconds=30, workers=2)
                b = K.brute(sp, weak=weak)
                self.assertTrue(r["proven"])
                self.assertEqual(r["value"], b["value"], (d, q, weak))
                self.assertTrue(K.is_nikodym(sp, r["set"], weak=weak))


@unittest.skipUnless(have("highspy"), "highspy not installed")
class Highs(unittest.TestCase):
    def test_plane3(self):
        sp = K.Space(2, 3)
        r = K.solve_highs(sp, seconds=30)
        self.assertTrue(r["proven"], r)
        self.assertEqual(r["value"], 5)
        self.assertTrue(K.is_nikodym(sp, r["set"]))

    def test_vs_brute(self):
        for d, q in ((1, 4), (2, 4), (3, 2)):
            sp = K.Space(d, q)
            for weak in (False, True):
                r = K.solve_highs(sp, weak=weak, seconds=30)
                b = K.brute(sp, weak=weak)
                self.assertTrue(r["proven"], r)
                self.assertEqual(r["value"], b["value"], (d, q, weak))
                self.assertTrue(K.is_nikodym(sp, r["set"], weak=weak))


if __name__ == "__main__":
    unittest.main()
