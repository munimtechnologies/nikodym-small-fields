# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 MV2 of Munim, Inc. (mv2@munimtech.com)
# Made with AI agents working in MV2's name. Not yet checked by a human mathematician.
"""Exact smallest Nikodym sets in F_q^d for small d and q (n01, MV2's mathematics field).

A Nikodym set N in F_q^d: for EVERY point x there is a line l through x with l minus {x}
inside N. A weak Nikodym set: the same, but only for points x outside N.
Nik(d,q) / Weak(d,q) = the smallest size. (Definitions as in Tao, arXiv:2511.07721, and
Chao-Yu, arXiv:2601.20851.)

Three independent ways to touch the geometry, so that one bug cannot fake an answer:
  A  lines as x + t*v with v a normalised direction (first nonzero coordinate 1)   -> CP-SAT
  B  lines as the closure {x + t*(y-x)} of a pair of points, deduplicated            -> HiGHS MIP
  C  a direct checker that walks over every second point y of every point x           -> verify
plus an exhaustive bitmask search for the tiny cases (brute).

Symmetry fixing (valid because affine maps preserve the property):
  Nikodym: N is non-empty; a point a of N has a line l with l-{a} in N, so l is inside N;
           an affine map sends a to 0 and l's direction to e1. So WLOG N contains the axis
           {t*e1}.
  weak:    N is non-empty for q >= 2 (else no x has l-{x} inside N); WLOG 0 is in N.
"""
import itertools
import math
import time

PRIMES = (2, 3, 5, 7, 11, 13)
# monic irreducible polynomials, coefficients from x^0 up to x^k
IRRED = {4: (2, (1, 1, 1)), 8: (2, (1, 1, 0, 1)), 9: (3, (1, 0, 1)), 16: (2, (1, 1, 0, 0, 1))}


class GF(object):
    """The finite field with q elements; elements are 0..q-1 (base-p digits of a polynomial)."""

    def __init__(self, q):
        if q in PRIMES:
            p, poly = q, None
            k = 1
        elif q in IRRED:
            p, poly = IRRED[q]
            k = len(poly) - 1
        else:
            raise ValueError("unsupported q=%r" % (q,))
        self.q, self.p, self.k = q, p, k

        def digits(a):
            return [(a // p ** i) % p for i in range(k)]

        def num(ds):
            return sum(d * p ** i for i, d in enumerate(ds))

        def pmul(a, b):
            da, db = digits(a), digits(b)
            prod = [0] * (2 * k - 1)
            for i, x in enumerate(da):
                for j, y in enumerate(db):
                    prod[i + j] = (prod[i + j] + x * y) % p
            for deg in range(2 * k - 2, k - 1, -1):    # x^k = -(poly[0] + ... + poly[k-1] x^(k-1))
                c = prod[deg]
                if c:
                    prod[deg] = 0
                    for i in range(k):
                        prod[deg - k + i] = (prod[deg - k + i] - c * poly[i]) % p
            return num(prod[:k])

        self.add = [[num([(x + y) % p for x, y in zip(digits(a), digits(b))]) for b in range(q)]
                    for a in range(q)]
        self.mul = [[pmul(a, b) for b in range(q)] for a in range(q)]
        self.neg = [[b for b in range(q) if self.add[a][b] == 0][0] for a in range(q)]
        self.inv = [None] + [[b for b in range(q) if self.mul[a][b] == 1][0] for a in range(1, q)]
        self.sub = [[self.add[a][self.neg[b]] for b in range(q)] for a in range(q)]


class Space(object):
    """F_q^d with points as tuples, indexed in itertools.product order."""

    def __init__(self, d, q):
        self.d, self.q = d, q
        self.F = GF(q)
        self.pts = list(itertools.product(range(q), repeat=d))
        self.index = dict((p, i) for i, p in enumerate(self.pts))
        self.n = len(self.pts)
        self.zero = tuple([0] * d)
        self.axis = [self.index[tuple([t] + [0] * (d - 1))] for t in range(q)]

    # ---- encoding A: normalised directions ------------------------------
    def directions(self):
        out = []
        for v in itertools.product(range(self.q), repeat=self.d):
            nz = [c for c in v if c]
            if nz and nz[0] == 1:
                out.append(v)
        return out

    def ray(self, x, v):
        """Indices of l - {x} for the line l = x + F*v (t = 1..q-1)."""
        F = self.F
        return [self.index[tuple(F.add[x[i]][F.mul[t][v[i]]] for i in range(self.d))]
                for t in range(1, self.q)]

    def rays_a(self):
        """rays_a()[i] = list over directions of the index lists of l - {pts[i]}."""
        dirs = self.directions()
        return [[self.ray(x, v) for v in dirs] for x in self.pts]

    # ---- encoding B: closures of point pairs ----------------------------
    def lines_b(self):
        F, d, q = self.F, self.d, self.q
        seen = set()
        for a in range(self.n):
            x = self.pts[a]
            for b in range(a + 1, self.n):
                y = self.pts[b]
                diff = tuple(F.sub[y[i]][x[i]] for i in range(d))
                line = frozenset(self.index[tuple(F.add[x[i]][F.mul[t][diff[i]]]
                                                  for i in range(d))] for t in range(q))
                seen.add(line)
        return sorted(sorted(l) for l in seen)

    def expected_lines(self):
        d, q = self.d, self.q
        return q ** (d - 1) * (q ** d - 1) // (q - 1)


# ---- checker C ------------------------------------------------------------
def is_nikodym(sp, members, weak=False):
    """Direct check from the definition: for each x (outside N if weak) some y != x with
    every point x + t*(y-x), t != 0, in N."""
    F, d, q = sp.F, sp.d, sp.q
    N = set(members)
    for xi, x in enumerate(sp.pts):
        if weak and xi in N:
            continue
        ok = False
        for yi, y in enumerate(sp.pts):
            if yi == xi:
                continue
            diff = [F.sub[y[i]][x[i]] for i in range(d)]
            good = True
            for t in range(1, q):
                p = tuple(F.add[x[i]][F.mul[t][diff[i]]] for i in range(d))
                if sp.index[p] not in N:
                    good = False
                    break
            if good:
                ok = True
                break
        if not ok:
            return False
    return True


# ---- brute force (bitmasks) ------------------------------------------------
def brute(sp, weak=False, seconds=600.0):
    """Smallest (weak) Nikodym set by trying every set containing the fixed points, by
    increasing size. Returns dict(value, set, finished, last_size_cleared, seconds)."""
    t0 = time.time()
    masks = []
    for rays in sp.rays_a():
        masks.append([sum(1 << j for j in r) for r in rays])
    fixed = [sp.index[sp.zero]] if weak else list(sp.axis)
    fmask = sum(1 << j for j in fixed)
    free = [i for i in range(sp.n) if i not in fixed]
    cleared = len(fixed) - 1

    def ok(mask):
        for xi in range(sp.n):
            if weak and (mask >> xi) & 1:
                continue
            for m in masks[xi]:
                if mask & m == m:
                    break
            else:
                return False
        return True

    count = 0
    for extra in range(0, len(free) + 1):
        for comb in itertools.combinations(free, extra):
            count += 1
            if count % 4096 == 0 and time.time() - t0 > seconds:
                return {"value": None, "set": None, "finished": False,
                        "last_size_cleared": cleared, "seconds": round(time.time() - t0, 1)}
            mask = fmask
            for j in comb:
                mask |= 1 << j
            if ok(mask):
                members = [i for i in range(sp.n) if (mask >> i) & 1]
                return {"value": len(members), "set": members, "finished": True,
                        "last_size_cleared": cleared, "seconds": round(time.time() - t0, 1)}
        cleared = len(fixed) + extra
    return {"value": None, "set": None, "finished": True, "last_size_cleared": cleared,
            "seconds": round(time.time() - t0, 1)}


# ---- solver A: CP-SAT, minimise |N| ------------------------------------------
def solve_cpsat(sp, weak=False, seconds=60.0, workers=4):
    from ortools.sat.python import cp_model
    t0 = time.time()
    m = cp_model.CpModel()
    n = [m.NewBoolVar("n%d" % i) for i in range(sp.n)]
    rays = sp.rays_a()
    for xi in range(sp.n):
        ys = []
        for r in rays[xi]:
            y = m.NewBoolVar("")
            for j in r:
                m.AddImplication(y, n[j])
            ys.append(y)
        if weak:
            m.AddBoolOr(ys + [n[xi]])
        else:
            m.AddBoolOr(ys)
    fixed = [sp.index[sp.zero]] if weak else list(sp.axis)
    for j in fixed:
        m.Add(n[j] == 1)
    m.Minimize(sum(n))
    s = cp_model.CpSolver()
    s.parameters.max_time_in_seconds = float(seconds)
    try:
        s.parameters.num_workers = int(workers)
    except (AttributeError, ValueError):
        s.parameters.num_search_workers = int(workers)
    st = s.Solve(m)
    name = s.StatusName(st)
    out = {"solver": "cp-sat", "status": name, "seconds": round(time.time() - t0, 1),
           "value": None, "bound": None, "set": None}
    if name in ("OPTIMAL", "FEASIBLE"):
        members = [i for i in range(sp.n) if s.Value(n[i])]
        out["value"] = len(members)
        out["set"] = members
        out["bound"] = int(math.ceil(s.BestObjectiveBound() - 1e-6))
        if name == "OPTIMAL":
            out["bound"] = out["value"]
    elif name == "INFEASIBLE":
        out["bound"] = None
    out["proven"] = out["value"] is not None and out["bound"] == out["value"]
    return out


# ---- solver B: HiGHS MIP on encoding B, maximise the complement ----------------
def solve_highs(sp, weak=False, seconds=60.0):
    """Variables s_p (p NOT in N) and z_{x,L} (x uses line L). Maximise sum s.
    sum_L z_{x,L} >= 1        (Nikodym)   or  >= 1 - (1 - s_x) = s_x  (weak: only x outside N)
    z_{x,L} + s_p <= 1        for p in L, p != x."""
    import highspy
    t0 = time.time()
    path = lp_file_b(sp, weak, "/tmp/nik-b-%d-%d-%s.lp" % (sp.d, sp.q, "w" if weak else "n"))
    h = highspy.Highs()
    h.setOptionValue("output_flag", False)
    h.setOptionValue("time_limit", float(seconds))
    h.setOptionValue("mip_rel_gap", 0.0)
    h.readModel(path)
    h.run()
    status = h.modelStatusToString(h.getModelStatus())
    info = h.getInfo()
    out = {"solver": "highs", "status": status, "seconds": round(time.time() - t0, 1),
           "value": None, "bound": None, "set": None, "lines": sp.lines_count_b}
    try:
        names = list(h.getLp().col_names_)
        sol = h.getSolution()
        col = list(sol.col_value) if sol.value_valid else []
    except Exception as exc:
        names, col = [], []
        out["error"] = repr(exc)[-300:]
    if col and names:
        val = dict(zip(names, col))
        comp = [i for i in range(sp.n) if val.get("s%d" % i, 0.0) > 0.5]
        cset = set(comp)
        members = [i for i in range(sp.n) if i not in cset]
        out["set"] = members
        out["value"] = len(members)
        out["complement"] = len(comp)
    dual = getattr(info, "mip_dual_bound", None)
    if dual is not None and math.isfinite(dual) and abs(dual) < 1e9:
        # an upper bound on the complement is a lower bound on |N|
        out["bound"] = sp.n - int(math.floor(dual + 1e-6))
    if out["bound"] is None and status == "Optimal" and out["value"] is not None:
        out["bound"] = out["value"]          # mip_rel_gap = 0, so Optimal means proven
    out["proven"] = out["value"] is not None and out["bound"] == out["value"]
    return out


def lp_file_b(sp, weak, path):
    """Write the encoding-B model in CPLEX LP format (read by HiGHS)."""
    lines = sp.lines_b()
    sp.lines_count_b = len(lines)
    through = [[] for _ in range(sp.n)]
    for li, L in enumerate(lines):
        for x in L:
            through[x].append(li)
    fixed = set([sp.index[sp.zero]] if weak else sp.axis)
    w = []
    w.append("\\ Nikodym complement model, encoding B, d=%d q=%d weak=%s" % (sp.d, sp.q, weak))
    w.append("Maximize")
    terms = ["s%d" % i for i in range(sp.n)]
    w.append(" obj: " + terms[0])
    for k in range(1, len(terms), 12):
        w.append(" + " + " + ".join(terms[k:k + 12]))
    w.append("Subject To")
    zs = []
    for x in range(sp.n):
        zx = ["z%d_%d" % (x, li) for li in through[x]]
        zs.extend(zx)
        rows = []
        for k in range(0, len(zx), 12):
            rows.append(" + ".join(zx[k:k + 12]))
        body = "\n + ".join(rows)
        if weak:
            w.append(" a%d: %s - s%d >= 0" % (x, body, x))
        else:
            w.append(" a%d: %s >= 1" % (x, body))
        for li in through[x]:
            for p in lines[li]:
                if p != x:
                    w.append(" b%d_%d_%d: z%d_%d + s%d <= 1" % (x, li, p, x, li, p))
    w.append("Bounds")
    for i in range(sp.n):
        if i in fixed:
            w.append(" s%d = 0" % i)
        else:
            w.append(" 0 <= s%d <= 1" % i)
    w.append("Binary")
    allv = ["s%d" % i for i in range(sp.n) if i not in fixed] + zs
    for k in range(0, len(allv), 12):
        w.append(" " + " ".join(allv[k:k + 12]))
    w.append("End")
    with open(path, "w") as fh:
        fh.write("\n".join(w) + "\n")
    return path
