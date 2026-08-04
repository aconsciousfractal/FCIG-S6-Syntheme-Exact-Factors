# Reviewer map

## Human spine

1. `paper/sections/02_setup.tex` proves the cover graph has the unique perfect
   matching `01|25|34` and the poset is rigid.
2. `paper/sections/03_syntheme_transversal.tex` lists all 15 linear extensions
   and proves that their inverse images of the matching are all 15 synthemes.
3. `paper/sections/05_normalized_classification.tex` separates the finite
   exact-cover enumeration from the orbit-stabilizer deduction `105=15+90`.
4. `paper/sections/A_exact_cover_completeness.tex` gives the completeness
   induction for the uncapped search.

## Computational spine

Run `python scripts/replay_exact_factors.py --verify`.  The script reconstructs the
poset row, matching stabilizer, structured non-subgroup factor, seven
normalized factors, all 336 renormalizations, both global orbits, R037
transport, Coxeter boundary, and complete block-graph profiles.

Load-bearing output: `validation=40/40`, seven solutions in 1253 uncapped
nodes, and 105 factors in two orbits.  The script uses no solver library,
random seed, time cap, node cap, or solution cap.

## Scope

The theorem is for one displayed row.  It does not classify all six-element
posets or all factorizations of `S6`, and it makes no outer-automorphism claim.
