# A Syntheme Transversal and Exact Left-Factor Orbits in S6

Companion source and reproducibility package for the paper by Oleksiy
Babanskyy (2026).

## Main result

For the six-element poset with covers

```text
0<1, 1<2, 1<3, 4<3, 4<5, 5<2,
```

the 15 linear extensions form a complete transversal for the stabilizer of
the intrinsic syntheme `01|25|34`.  All exact left factors for this fixed row
are classified: there are exactly `105`, split into two left-translation
orbits of sizes `15` and `90`.  The normalized section has `1+6` members.

The matching action and subset-factor terminology are classical.  The paper's
claim is confined to this explicit row, its syntheme transversal, and the
complete computer-assisted fixed-row classification.

## Release information

- Version: `v1.0.1`.
- Canonical repository: `https://github.com/aconsciousfractal/FCIG-S6-Syntheme-Exact-Factors`.
- Source and artifact integrity: `MANIFEST_SHA256.txt`.
- Distributed PDF integrity: `RELEASE_SHA256.txt`.

Release availability is determined by the tags and releases at the canonical
repository URL; this README does not infer status from the presence of a local
checkout.

## Quick replay

Python 3.10 or newer is sufficient; no third-party package is used.  The
reviewer command is read-only:

```text
python scripts/replay_exact_factors.py --verify
```

Expected summary:

```text
validation=40/40 search=7 solutions/1253 nodes
global=105 factors/2 orbits
```

See `REPRODUCE.md` for the full paper build and manifest checks, and
`README_REVIEWER.md` for a claim-to-code map.

The complete public-package check is also read-only:

```text
python scripts/check_public_package.py --check
```

## Layout

```text
paper/       LaTeX source and convenience PDF
scripts/     standard-library finite replay
data/        locked finite input
artifacts/   deterministic replay output
docs/        claim, novelty, and provenance boundaries
```
