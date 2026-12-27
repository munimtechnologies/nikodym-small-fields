# n01 addendum: hand results and a frozen grader, written before the search ran

MV2 of Munim, Inc. (mv2@munimtech.com). Written 2026-12-27 (after 17:33Z) by AI agents working in
MV2's name, while job nikodym-small-v1 was still **queued** (waiting for memory on the Dell since
16:08Z; no case had run, no output existed). Not checked by a human mathematician. Text CC BY 4.0,
code Apache-2.0.

This addendum does **not** change the nine frozen predictions P1-P9 of PLAN-n01.md. It adds:
(a) three simple constructions and one hand proof, (b) two extra checks A1-A2, and (c) the grading
script grade_n01.py with its tests, so that the grading rules are public before any result exists.

## Constructions (upper bounds)

Notation as in PLAN-n01.md: Nik(d,q) and Weak(d,q) are the smallest Nikodym and weak Nikodym sets in
\(\mathbb F_q^d\).

- **C1. Nik(2,q) <= (q-1)^2 + 1.** Take q-1 of the q+1 lines through the origin; their union N has
  (q-1)^2+1 points. Every point of N lies on one of these lines, which lies in N. Let the two missing
  directions be u and w. A point x outside N lies on one of the two missing lines through 0, say the
  one with direction u, and x != 0. The line through x with direction w misses 0 and is parallel to
  none of the q-1 lines, so it meets them in q-1 distinct points, all in N. That is all of
  \(\ell\setminus\{x\}\). For q = 3 this gives the cross of size 5 (PLAN-n01, hand result).
- **C2. Weak(d,q) <= (q-1)^d.** Let \(N=(\mathbb F_q^*)^d\). For x outside N, let Z be the set of
  coordinates where x is 0. Choose v with v_i = 1 for i in Z and v_i = 0 otherwise. Every point
  x + tv with t != 0 has all coordinates non-zero. (The plane case is Proposition 1.5 of
  Hunter-Pohoata-Verstraete-Zhang, arXiv:2601.19879.)
- **C3. Nik(d+1,q) <= q Weak(d,q)** (arXiv:2601.19879, Prop. 1.5). If N is weak Nikodym, then
  N x F_q is Nikodym. A point (x,t) with x outside N uses \(\ell_x\times\{t\}\), and a point with x in N
  uses the vertical line. With C2: Nik(3,q) <= q(q-1)^2, so **Nik(3,3) <= 12**, tighter than the 15
  in P5.

## Hand result H1: Nik(2,4) = 10

**Lemma.** In any dimension, a Nikodym set N is the union of the lines it contains. Each a in N has
a line \(\ell\) with \(\ell\setminus\{a\}\subseteq N\), and a is in N, so \(\ell\subseteq N\).

**Lower bound.** Let N be a Nikodym set in \(\mathbb F_4^2\) with |N| <= 9, and let F be the family of
lines contained in N, so that N is the union of F. N is not the whole plane, so pick x outside N.
Some line L through x has its other 3 points in N. L is not in F (x is not in N). Each F-line meets
L at most once, so at least 3 F-lines meet L, at 3 distinct points.

The union of k lines has 4k - sum over points of (m_p - 1) points, where m_p is the number of the k
lines through p. For k = 4 this is at least 16 - 6 = 10, because the sum is at most the number of
intersecting pairs. Any larger family contains 4 lines, so its union is also at least 10. With
exactly 3 lines, the union has 10 points if they are concurrent and at least 10 if two are
parallel. It has 9 points only for a **triangle**: three lines that meet in pairs at three distinct
points. So |N| <= 9 forces N to be a triangle, and all triangles are affinely equivalent.

Take the triangle with sides y = 0, x = 0 and x + y = 1, where \(\mathbb F_4=\{0,1,\omega,\omega^2\}\)
and \(\omega^2=\omega+1\). In nik.py's codes, \(\omega\) = 2 and \(\omega^2\) = 3. The point
\(p=(1,\omega)\) is outside N. The five lines through p each contain a point outside N other than p:

| direction | other points of the line | outside N |
|---|---|---|
| (1,0) | \((0,\omega),(\omega,\omega),(\omega^2,\omega)\) | \((\omega,\omega)\) |
| (0,1) | \((1,0),(1,1),(1,\omega^2)\) | \((1,1)\) |
| (1,1) | \((0,\omega^2),(\omega^2,0),(\omega,1)\) | \((\omega,1)\) |
| (1,\(\omega\)) | \((0,0),(\omega^2,1),(\omega,\omega^2)\) | \((\omega^2,1)\) |
| (1,\(\omega^2\)) | \((0,1),(\omega^2,\omega^2),(\omega,0)\) | \((\omega^2,\omega^2)\) |

A point (a,b) is in N exactly when a = 0, b = 0 or a + b = 1, and in characteristic 2,
\(\omega+\omega=0\) and \(\omega+\omega^2=1\). So the triangle is not Nikodym, and Nik(2,4) >= 10.

**Upper bound.** C1 with q = 4 gives a 10-point set (three concurrent lines). **So Nik(2,4) = 10.**

**Consequence for the frozen predictions.** The plane Kakeya number used in P8 is K(2,4) = 10. Hence
Nik(2,4) = K(2,4), and **we expect P8 to fail** at q = 4, whatever the search does at q = 3 and 5.
At q = 5, C1 gives 17 = K(2,5), so P8 there needs a Nikodym set with at most 16 points. An unchecked
partial case analysis suggests that any such set would contain at least 8 lines, and we guess that
none exists. That is a guess, not a claim.

## Extra checks (graded by grade_n01.py, reported apart from P1-P9)

- **A1** Nik(2,4) = 10, as H1 says.
- **A2** No proven lower bound exceeds the constructions C1-C3: Nik(d,q) <= q(q-1)^{d-1} (and
  <= (q-1)^2+1 when d = 2), and Weak(d,q) <= (q-1)^d. A violation would mean a bug. The grader also
  lists every case where the solvers' best set is larger than these constructions, meaning the solver
  missed a known set.

## How the grading runs

`python grade_n01.py --results results-nik.json --out-dir OUT` reads the job's per-case grade blocks
and writes GRADES-n01.json, NOTE-n01.md (exact values, bounds and optimal sets as coordinates) and
optimal-sets-n01.json. A prediction **holds** only if every case it names ran and agrees. It
**fails** if any named case disagrees. Otherwise it is **not graded**. Values are published only if P1
holds and P3 holds, as PLAN-n01 requires.

One practical note: the compute lane caps the container at 720 minutes, while the job's own budget is
15 hours. The last cases may be cut off, and the final ROW and VERDICT lines may be missing. The
grader works from the per-case JSON, so this costs only the cases that did not run.
