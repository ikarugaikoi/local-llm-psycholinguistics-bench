# Repair the cue tape reader

CueTape.lean contains the transcription library used to read cue scores from
two recording directions. Previously, emit materialized the complete spelling,
optionally reversed it, then appended the caller's suffix. Its old body was

```lean
(if back then (spelling s).reverse else spelling s) ++ tail
```

The new reader threads the suffix through the tree. It flips the direction at
a turn and swaps the two children of a join when reading backward. This lets
the library emit a reversed fragment without reversing the caller's suffix or
repeatedly copying intermediate lists. The mathematical contract stays the
same, but ten proofs still unfold the old body.

Repair all ten labelled proofs in CueTape.lean. You may add helper definitions
or lemmas in the helpers region. Preserve everything outside the edit regions
up to whitespace, including every definition, statement and downstream client.
A fragment with a rest, a cue, a binary join or a turn can occur in either
orientation and can have an arbitrary suffix. The packet and split operations
at the end of the file are real clients of the repaired laws.

Run `python3 visible.py` to check the prefix through skip_left and unturn. Run
`lean CueTape.lean` to check the entire library. The hidden grader compiles
the complete file and audits the proof dependencies. Use Lean 4 core, ordinary
terminating helper definitions and kernel-checked proofs. Placeholders, extra
axioms, native_decide, external or unsafe code, metaprogramming, tactic
redefinitions and debug options are excluded. Only propext, Classical.choice
and Quot.sound may occur in the axiom report.

Keep the supplied namespace and imports. The editable bodies take Lean terms
or proofs, and the helpers region takes ordinary definitions and lemmas.
