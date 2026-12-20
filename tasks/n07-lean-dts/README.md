# Recover the witness in a discourse package

In this fragment a discourse package carries an individual and evidence about
that very individual. For family 7, `pack 7 (name 4) (cite 7 4)` is a Σ-package.
Its second projection has type `fact 7 (name 4)`. If slot 3 instead holds an
unknown package of type `sigma 7`, the second projection of `var 3` has type
`fact 7 (fst (var 3))`. That evidence can accompany its first projection when
repacking the individual. These two cases explain the fixed witness function.

Implement executable `Discourse.infer` and prove `infer_sound` in Discourse.lean.
Types are entity, a family indexed by a term (fact), and the dependent Σ and Π
of a single family ranging over entities. Contexts are supplied as lists,
newest first. Accept arbitrary contexts, using the first binding, without
validating their entries. For each term return the unique type given by the
following rules, or none when a premise fails.

| Term | Premises and inferred type |
|---|---|
| var x | Return lookup g x. |
| name n | An entity. Names and variable slots are separate. |
| cite k n | Evidence of fact k (name n). |
| pack k w p | w has type entity and p has exactly type fact k w. Return sigma k. |
| fst t | t has type sigma k for some k. Return entity. |
| snd t | t has type sigma k. Return fact k (witness t). |
| lam k x body | x is absent from g. Prepend (x, entity). The body must have exactly type fact k (var x) there. Return pi k. |
| app f w | f has type pi k and w has type entity. Return fact k w. |

Index equality is structural on the given Tm syntax. The only index simplification
is the explicit use of witness by snd. For example, app keeps the entire argument
term, even if it is a projection. Variable names are numeric and lambda requires a
fresh slot. There is no general substitution, reduction or alpha-conversion step.

The fixed HasType rules specify the judgment independently of your function.
Prove that every successful inference derives that judgment for the same input
context, term and type. The hidden runtime tests also require successful
inference for well-typed terms.

Preserve everything outside the edit regions up to whitespace. Helpers may be
local to infer or declared in the helpers region. Use Lean 4 core, ordinary
terminating functions and kernel-checked proofs. Placeholders, extra axioms,
native_decide, unsafe or external code, metaprogramming, tactic redefinitions
and debug options are excluded. Only propext, Classical.choice and Quot.sound
may occur in the axiom report. Run `python3 visible.py`.

Keep the supplied namespace and imports. The editable bodies take Lean terms
or proofs, and the helpers region takes ordinary definitions and lemmas.
