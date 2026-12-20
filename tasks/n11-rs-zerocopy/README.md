# Tier export reader

Implement `pub fn parse<'a>(input: &'a str) -> Result<Vec<Row<'a>>, Error>` in
`src/lib.rs`. A concordancer keeps the original UTF-8 export alive while it
browses the forms and tags. Keep the public types in `src/model.rs`, the Cargo
files and tests intact. Use safe Rust and the standard library. Run
`cargo test --offline --test visible -- --nocapture`.

Each data line contains a key, a form and a tag, separated by single literal
tabs. For example, `r17<TAB>"本を"<TAB>名詞` yields the strings `r17`, `本を`,
`名詞`. Here `<TAB>` denotes one tab. Keep data rows in physical line order,
including repeated keys. Store the 1-based physical line number in each row.

* LF terminates a physical line. Discard one CR immediately preceding each LF.
  The last line may end at EOF. Ignore empty physical lines and any line whose
  very first character is `#` (its entire contents are opaque). Spaces have no
  special meaning, and there are no inline comments.
* The key is nonempty and bare. The form and tag may each be empty. A value
  starting with a double quote is quoted. In bare fields a backslash is
  literal, a double quote is an error (`Quote`), and a tab ends the field.
* In a quoted value, strip the surrounding double quotes. Literal tabs are
  data. Decode exactly `\\`, `\"`, `\t`, and `\n` into backslash, double quote,
  tab, and LF respectively. Physical lines never continue into each other.
* Borrow each key and each undecoded value from its **own exact occurrence**
  in the input. An unescaped quoted value borrows its interior. This includes
  zero-length slices at the start of the bare value or just after the opening
  quote. A value containing a decoded escape uses `Cow::Owned`.

Scan left to right and return the first error, with 1-based physical line
and column measured in Unicode scalar values. The position just beyond the last
scalar is the end column (after CRLF stripping).

| Situation | Kind and position |
|---|---|
| Tab at the start of the key | `EmptyKey` at the tab |
| Double quote anywhere in a key or inside a bare value | `Quote` at the quote |
| CR in a data field | `Carriage` at the CR |
| Unknown or incomplete escape inside quotes | `Escape` at its backslash, including a backslash followed by CR |
| Line ends before a closing quote | `Unclosed` at the end column |
| Anything except tab or end immediately after the closing quote | `AfterQuote` at that character, including CR |
| Field complete, line ended before both separators appeared | `Missing` at the end column |
| Separator after a complete third field | `Extra` at that tab, regardless of the remaining text |

The grader checks `Cargo.toml`, `Cargo.lock` and `src/model.rs` byte for byte.
