# Readings from a small CCG chart

Implement `parse :: Lexicon -> Cat -> [String] -> [Meaning]` in Chart.hs.
Preserve Grammar.hs verbatim. Use GHC with base and containers. Run
`runghc Test.hs`. Lexicon and tokens are arguments on every call.

The parser keeps a CKY chart of contiguous nonempty spans. Seed each token
with **all** entries for its exact spelling across all matching lexicon rows.
An entry `Entry c s` has category c and meaning `Lex s`. Unknown tokens have
no entries. Consider every binary split of larger spans. Here F x y is x/y
and B x y is x\\y. Categories match by structural equality. L and R below
denote the meanings of the left and right operands.

| Rule | Adjacent categories | Result | Meaning |
|---|---|---|---|
| Forward application | F x y, y | x | Call L R |
| Backward application | y, B x y | x | Call R L |
| Forward composition | F x y, F y z | F x z | Compose L R |

A lexical entry with exactly category NP (Atom "NP") also licenses one
forward type raise to F s (B s np), meaning Raise L, where s = Atom "S"
and np = Atom "NP". Only a lexical singleton can be raised. A raised item
is eligible **only** as the left operand of forward composition. It cannot
be returned as a completed reading.

To select a normal form, a result whose **last** rule is forward composition
cannot be the left operand of forward application or forward composition.
It may be a right operand or the left operand of backward application.
Every application resets this restriction. It depends on the last rule even
when the meaning contains an earlier Compose. Apart from these two
restrictions, apply the three binary rules freely.

Return the meanings for exactly the requested category covering the entire
input. Empty input or absence of a reading gives []. Collapse structurally
equal meanings, keep structurally different ones, and use ascending derived
Ord on Meaning (constructor order, then fields). Perform no semantic rewrites.
For example, the readings for NP 太郎 followed by S\\NP 来た include
Call (Lex "arrived") (Lex "taro") for goal S. A raised application would
duplicate the grammatical analysis and is excluded by the rule above.

Use span sharing so even sentences with many dead splits terminate within
the harness timeout. Test inputs have at most 32 tokens.
