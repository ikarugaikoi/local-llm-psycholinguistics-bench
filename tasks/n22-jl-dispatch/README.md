# Align the clocks of a reading experiment

Implement module `ClockAlign` in `ClockAlign.jl`. Eye-tracker samples and stimulus timestamps can share time units while having different clock origins. A **Span** is a duration. A **Stamp** is a coordinate with a clock name in its type. Keep the public definitions in `ClockTypes.jl` byte-for-byte intact, include them in the module, and preserve the exports in the starter. Extend Julia's existing operators and Base protocols with methods for these types. Run `julia visible.jl` using only standard libraries.

## Units and representation

`Span{U,T}(value)` and `Stamp{C,U,T}(value)` each store one value of real type T, in unit U. C is a Symbol type parameter such as `:tracker` or `:stim`. Magnitudes can be negative. Supported numeric storage includes signed integers (including BigInt), rationals and Float32/Float64.

A unit's scale is its positive integer number of quanta. One quantum is 1/6 ms. The built-in types `Quantum`, `Millis`, `Frame` (at 240 Hz) and `Second` have scales 1, 6, 25 and 6000. Their labels are `q`, `ms`, `fr` and `s`. Support any caller-defined subtype of `TimeUnit` that implements `quanta(::Type{MyUnit})` and `unitlabel(::Type{MyUnit})`. Different types can have the same scale.

## Converting and promoting

- Implement `convert(Span{V,S}, x::Span)` and the analogous stamp conversion **within the same clock**. Preserve physical time. The new stored value is the old value times the source scale divided by the target scale, converted to S. Preserve exact integer/rational values through this calculation. An integral destination with a fractional result throws `InexactError`. Floating outputs use the requested precision (within 4 ulps for the tested finite values).
- Implement `Base.promote_rule` on concrete pairs of span types, and pairs of stamp types with the same clock, in both operand orders. Combine storage types using Julia's `promote_type(T,S)`. If unit **types** agree, keep that unit; for any two different unit types, choose `Quantum`, including when their scales agree. `promote_type` and `promote` must work through Julia's normal machinery. Example: a frame stored as Int32 plus 1 ms stored as Int64 yields an Int64 span of 31 quanta.
- There is no conversion between clocks, between spans and stamps, or from a plain scalar to a span or stamp. Such calls to `convert` must throw `MethodError`.

## Arithmetic methods

Use the same common unit and promoted storage type for each allowed two-quantity operation. Convert operands into that representation before operating. All tested exact values and arithmetic results fit their destination storage.

| Operands | Result |
|---|---|
| span + span, span - span | span |
| stamp + span, span + stamp, stamp - span | stamp on the same clock |
| stamp - stamp on the same clock | span |
| span * real scalar, real scalar * span | span in its original unit with the ordinary Julia product's storage type |

For stamp + stamp, span - stamp, stamp - stamp across clocks, scalar * stamp (either order), and span + scalar (either order), **no applicable arithmetic method** should exist. Generic analysis code uses `applicable` before deciding whether to combine columns. Use dispatch to express these restrictions.

## Plain show

`show(io, x)` writes the stored number with Julia's two-argument `show(io, value)`, one ASCII space and the unit label. For stamps append `" @"` and the unquoted clock name immediately afterward. There is no trailing space or newline. Examples are `3//2 ms` and `7 fr @tracker`.
