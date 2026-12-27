# n01: exact smallest Nikodym sets in small finite spaces (pre-registration)

MV2 of Munim, Inc. (mv2@munimtech.com). Written 2026-12-27 by AI agents working in MV2's name,
before any search was run. Not checked by a human mathematician. Code Apache-2.0, text CC BY 4.0.

## The question

A **Nikodym set** in \(\mathbb F_q^d\) is a set \(N\) such that every point \(x\) lies on a line
\(\ell\) with \(\ell\setminus\{x\}\subseteq N\). A **weak** Nikodym set needs this only for
\(x\notin N\). Write Nik(d,q) and Weak(d,q) for the smallest sizes.

Why it matters. The finite-field Nikodym problem sits between harmonic analysis (the Euclidean
Nikodym and Kakeya maximal problems), coding theory (local correction of Reed-Muller and lifted
codes; Guo-Kopparty-Sudan, arXiv:1208.5413, turned codes into Nikodym lower bounds) and finite
geometry (blocking sets; induced matchings in point-line incidence graphs). It has moved fast:

- Tao with AlphaEvolve/DeepThink, arXiv:2511.07721 (Nov 2025): constructions of size
  \(q^d-((d-2)/\log 2+1+o(1))q^{d-1}\log q\); open question for a better quadratic-surface construction.
- Hunter-Pohoata-Verstraete-Zhang, arXiv:2601.19879 (Jan 2026): \(q^d-q^{d-o_d(1)}\) for prime q.
- Chao-Yu, arXiv:2601.20851 (Jan 2026): weak-Nikodym conjecture \(q^d - C_d q^{d-1/d}\); "(1-o(1))q^d" still "wide open".
- Chao-Hunter-Pohoata-Yu-Zhang, arXiv:2612.02415 (Dec 2026): for prime q the smallest Nikodym set
  has size \(q^d-q^{d-2^{1-d}-o(1)}\).

Prior-art check (2026-12-27, web searches for exact/small-field values, "Nikodym set minimum size
computer search", "Nikodym AG(2,q) small q", the four papers above, Tao's blog post of 2025-11-12,
and arXiv:2511.02864): **no exact value of Nik(d,q) or Weak(d,q) was found for any d >= 2 and
q >= 3**, apart from trivial cases. All recent work is asymptotic (large q).

The wow, if it works: the first table of exact Nikodym numbers, including the first exact values
in three and more dimensions, with the optimal sets published, so that the asymptotic
constructions and conjectures can be checked against the truth at small q and the optimal small
sets can suggest new general constructions (Tao's open question).

## Method (job nikodym-small-v1, code nik.py / job_nik.py / test_nik.py)

- Encoding A: lines \(x+t v\) with normalised directions; CP-SAT minimises \(|N|\).
- Encoding B: lines as closures of point pairs; HiGHS MIP maximises the complement.
- Checker C: a direct loop over all pairs (x, y) re-checks every returned set.
- Brute: every set containing the fixed points, by increasing size (tiny cases only).
- Symmetry fixing, valid since affine maps preserve the property: a Nikodym set is non-empty and
  each of its points lies on a full line inside it, so WLOG it contains the axis \(\{t e_1\}\);
  a weak Nikodym set is non-empty (q >= 2), so WLOG it contains 0.

Rule for EXACT (frozen in grade()): every returned set passes C, no conflict, and at least two
independent methods prove the same value (CP-SAT OPTIMAL, HiGHS proven with zero gap, brute
finished). Otherwise the job reports [lower, upper]. A solver "proof" is a solver answer, not a
certificate; that limit will be stated with every claim.

Hand result, before the job: **Nik(2,3) = 5.** A Nikodym set contains a full line through each
of its points. Three points (one line) fail: a point off the line would need two collinear points
of N on a line through it. Four points fail: a line plus one point p, and p needs a full line in
N through it, which meets the first line in at most one point. The cross
{(0,0),(1,0),(2,0),(0,1),(0,2)} works (each of the four other points has a tangent direction
(1,1) or (1,2)). By contrast the plane Kakeya number is K(2,3) = 7.

Hand result, before the job: **Weak(2,3) = 4.** Three points fail: collinear points leave every
point off their line uncovered, and three non-collinear points cover only the third points of
their three lines (3 of the 6 outside points). The four points {(0,0),(0,1),(1,0),(1,1)} work:
the third points of their six lines are (0,2), (1,2), (2,0), (2,1), (2,2), (2,2), which is all
five outside points.

## Frozen predictions (graded on the job's CASE/ROW/VERDICT lines)

- P1 Controls: every d = 1 case is EXACT with Nik = q and Weak = q-1; every q = 2 case is
  EXACT with Nik = 2 and Weak = 1. (If not, nothing else is claimed.)
- P2 Nik(2,3) = 5 and Weak(2,3) = 4, both EXACT (they match the hand proofs above).
- P3 No case has conflict=True.
- P4 Every d = 2 case with q <= 9 is EXACT for both kinds.
- P5 Nik(3,3) is EXACT and at most 15 (the product bound 3 x Nik(2,3)); our guess 11..15.
- P6 Nik(3,4) and Nik(3,5) are EXACT within their limits (we give this about even odds).
- P7 Nik(3,7) is not EXACT (a gap remains).
- P8 Nik(2,q) < K(2,q) for q = 3, 4, 5 (plane Kakeya: q(q+1)/2 + (q-1)/2 for odd q, q(q+1)/2 for even q).
- P9 Weak(d,q) < Nik(d,q) in every EXACT case with q >= 3.

## What happens next, by outcome

- Table obtained: commit results + optimal sets, write the paper-style note, compare with the
  q^d - c q^{d-1} log q constructions; look at the automorphism groups of the optimal sets for a
  pattern that generalises (the route to the open construction question).
- Conflict: stop, find the bug, publish nothing.
- Solvers stall at d = 3, q >= 5: a dedicated orbit/exhaustive search (the K(5,3) pipeline's
  methods) for the 3-D cases.
