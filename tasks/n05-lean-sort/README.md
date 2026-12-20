# Reorder cue ticks around a fixation

A display logger emits the same cue several times on some trials. For an anchor
tick, order the recorded natural-number ticks by increasing absolute distance
from the anchor. Keep every occurrence. Equal-distance ticks keep their input
order, including ticks on opposite sides of the anchor. For example, ranking
`[12, 8, 10, 9, 11, 12]` around 10 gives `[10, 9, 11, 12, 8, 12]`.

Implement the executable `Lag.rank` in Lag.lean. Choose any stable algorithm.
Prove `rank_sorted` using the given adjacent-neighbor `Sorted` predicate, and
`rank_perm` using Lean's `List.Perm`. The latter includes multiplicities. Both
theorems quantify over all anchors and lists. Stability is checked on the
executable function. Apart from whitespace, preserve the file outside the
labelled edit regions, including the fixed distance function, predicate and
theorem headers.

Use Lean 4 core. Put auxiliary definitions and lemmas in the helpers region.
Use ordinary terminating definitions and kernel-checked proofs. The grader
excludes placeholders, extra axioms, native_decide, unsafe or external code,
metaprogramming, tactic redefinitions and debug options. The only permitted
axiom dependencies are propext, Classical.choice and Quot.sound.
Run `python3 visible.py` for examples and compilation.

Keep the supplied namespace and imports. The editable bodies take Lean terms
or proofs, and the helpers region takes ordinary definitions and lemmas.
