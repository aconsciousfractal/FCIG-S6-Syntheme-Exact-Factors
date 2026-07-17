# Claim level crosswalk

Level column uses the official PAPP taxonomy
(`Gate-Disciplined-Computational-Mathematics/docs/CLAIM_LEVELS.md`); added
2026-07-17 (ledger A-1).

This is an additive companion index. It does not alter any existing claim text,
IDs, verifier pointers, or scope caveats in `docs/CLAIM_BOUNDARY.md`,
`README.md`, `README_REVIEWER.md`, or the paper. Each row below quotes an
existing claim and assigns the official CL code that fits its evidence kind.
The published tag `v1.0.0` is unchanged.

Official levels used here: **CL3** certified finite result (exact finite
enumeration + manifest + checker) · **CL4** theorem import (external result used
by reference) · **CL2** finite replay (bounded computation with replay path) ·
**CLN** bounded negative (no-hit under stated bounds) · **CLM** metadata (labels,
scope boundaries, provenance tags). Where the evidence kind was ambiguous the
weaker level was chosen (PAPP "weakest sufficient" rule): the results are
deliberately bounded to one displayed row (finite certificate scope), not
promoted to a general theorem (`CL3` is not promoted to theorem, per the
taxonomy's forbidden-promotion note).

## Proved in this package (`docs/CLAIM_BOUNDARY.md`, "Proved in this package")

| Claim (verbatim) | Level | Rationale |
|---|---|---|
| "The displayed poset has 15 linear extensions and a unique cover-graph perfect matching `01\|25\|34`." | **CL3** | Exact finite structural fact; reconstructed by the standard-library replay and pinned by `MANIFEST_SHA256.txt`. Finite certificate scope. |
| "The inverse-matching map is a bijection from the row to the 15 synthemes, so the row is a complete left transversal for its order-48 stabilizer." | **CL3** | Exact finite bijection over 15 items, computer-verified against the locked inventory; certificate scope, not a general transversal theorem. |
| "The fixed row has exactly 105 exact left factors in two left-translation orbits of sizes 15 and 90; the normalized section has sizes 1 and 6." | **CL3** | Main result: uncapped exact-cover enumeration (`105 = 15 + 90`) closed by the completeness argument, exact counts, manifest, and checker. Certified finite result, bounded to the fixed row. |
| "The two representatives have the displayed stabilizers and block-graph profiles, and the R037 row follows by the explicit opposite/relabeling map." | **CL3** | Finite computed stabilizers/profiles plus an explicit transport map, all regenerated deterministically by the replay. Certificate scope. |

## Classical or earlier work (`docs/CLAIM_BOUNDARY.md`, "Classical or earlier work")

| Claim (verbatim) | Level | Rationale |
|---|---|---|
| "Perfect-matching stabilizers, cosets, group subset factorizations, Cayley graphs, and exact-cover search are cited background." | **CL4** | External results used by reference, not re-proved here (theorem import). |
| "Exactness of the displayed non-subgroup representative is credited to the author's earlier Type-A package." | **CL4** | Result imported by citation from prior work; credited, not re-derived (theorem import). |

## Not claimed (`docs/CLAIM_BOUNDARY.md`, "Not claimed")

Scope boundaries. These are negative-scope metadata, not results; each is **CLM**
(metadata / boundary). None asserts an all-`S6` or general-theorem claim.

| Boundary statement (verbatim) | Level |
|---|---|
| "No classification of all six-element posets or all factorizations of `S6`." | **CLM** |
| "No general Coxeter, weak-order, or length-additive factorization theorem." | **CLM** |
| "No claim involving `phi`, duad dictionaries, or the outer automorphism of `S6`." | **CLM** |
| "No unqualified priority or \"first known\" statement." | **CLM** |

## Supplementary index (companion documents and reproducibility)

| Item | Source | Level | Rationale |
|---|---|---|---|
| Reproducibility replay path (`validation=40/40`, seven solutions in 1253 uncapped nodes). | `README.md`, `REPRODUCE.md`, `scripts/replay_exact_factors.py` | **CL2** | Bounded computation with an explicit standard-library replay path; supports the CL3 certified counts. |
| Scoped novelty audit: "a targeted search did not locate the exact statements". | `docs/NOVELTY_AUDIT.md` | **CLN** | Bounded negative — negative search evidence under stated search bounds; explicitly not a global-priority proof. |
| Nine SHA-256 provenance digests ("archival identifiers, not ... load-bearing evidence"). | `docs/SOURCE_PROVENANCE.md` | **CLM** | Metadata / source tags, not results. |
| Source and artifact integrity manifest. | `MANIFEST_SHA256.txt` | **CLM** | Metadata / integrity registry. |

## Reference

- Official taxonomy: `Gate-Disciplined-Computational-Mathematics/docs/CLAIM_LEVELS.md`.
- Bespoke-to-CL crosswalk: `HAN/FRAMEWORK/04-SOFTWARE/PAPP/papers/CLAIM_TAXONOMY_CROSSWALK.md`.
