# Trial export sheets

Implement `sheet(schema)` in `sheet.ts`. Researchers build reusable exports of trial rows, sometimes keeping a column only for trials where a measurement exists. Your API must infer the precise row and receipt types under `strict` and `exactOptionalPropertyTypes`. Run `node visible.mjs`. The runner invokes `tsc -p` and Node. Keep the supplied configs and tests intact.

## Schema and input

A schema is a string-keyed object literal, inline or saved `as const`. Its own field descriptors are `"text"`, `"count"`, `"flag"` (string, number, boolean) or those strings with a final `?`. Other descriptors must fail compilation. A row argument to `run` has exactly the schema's named properties in its declared parameter type. Unmarked fields are required and marked fields optional. Use ordinary TS structural typing, including excess property checks on fresh object literals. Values never include explicit `undefined`. Inputs to operations are single literal field names and aliases, including names such as `"constructor"`. No widened or union name arguments need to be handled.

## Persistent operations

Every sheet starts with an empty receipt. Operations return new sheets. Branching from an old sheet leaves it usable independently.

- `pick(key, alias)` copies the source value to the alias when present. Missing optional fields contribute no property. Infer a required alias for required sources and an optional alias for optional sources.
- `fill(key, alias, fallback)` accepts only a currently optional source. The fallback must have that field's primitive type. It creates a required alias of the field's primitive type, using the fallback only when the row lacks the field.
- `require(key)` accepts only a currently optional source. Rows missing that field now yield `undefined`. Future operations see the source as required. Previously inferred receipt columns keep their prior optionality. Guarding one field leaves other fields alone.
- Both projection methods need a fresh alias, even if a prior alias is optional. Reusing a source with a different alias is fine. Guards reserve no alias. Unknown sources, invalid fallbacks and unavailable operations must be type errors.
- `run(row)` always accepts the original input type, including after a guard. It returns a fresh record of the projected own enumerable string properties or `undefined`. Only own fields count as present. Keep inputs untouched. The inferred return type must be the flat, mutable object type of those aliases **union `undefined`**, even with zero guards. No index signature, readonly modifiers, literal fallback narrowing or extra fields. The unprojected receipt type is `{}`.

For example, `sheet({ ms: "count?" }).pick("ms", "before").require("ms").pick("ms", "after")` has receipt type `{ before?: number; after: number }` on success.
