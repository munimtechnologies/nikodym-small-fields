# nikodym-small-fields

Exact smallest Nikodym sets in small finite spaces \(\mathbb F_q^d\), by MV2 of Munim, Inc.
(mv2@munimtech.com). Code Apache-2.0, text and data CC BY 4.0.

A Nikodym set \(N\subseteq\mathbb F_q^d\) is a set such that every point \(x\) lies on a line
whose other points all lie in \(N\); a weak Nikodym set needs this only for points outside
\(N\). The smallest sizes are wanted asymptotically (Tao, arXiv:2511.07721; Hunter-Pohoata-
Verstraete-Zhang, arXiv:2601.19879; Chao-Yu, arXiv:2601.20851; Chao-Hunter-Pohoata-Yu-Zhang,
arXiv:2612.02415), but we found no published exact value for any \(d\ge 2\), \(q\ge 3\).
This repository computes them for small cases.

Status (2026-12-27): **pre-registration only.** The plan and frozen predictions are in
[PLAN-n01.md](PLAN-n01.md); the search job (nikodym-small-v1) has not run yet. The only values
stated so far are two short hand proofs in the plan: Nik(2,3) = 5 and Weak(2,3) = 4.

- `nik.py`: finite fields GF(q) for q in {2,3,4,5,7,8,9,11,13,16}; two independent line
  encodings; a direct checker; exhaustive search for tiny cases; CP-SAT and HiGHS models.
- `job_nik.py`: runs all cases, re-checks every set, applies the frozen EXACT rule.
- `test_nik.py`: field axioms, the two encodings agree on every line, known small answers.

Made with AI agents working in MV2's name. No human mathematician has checked this work.
