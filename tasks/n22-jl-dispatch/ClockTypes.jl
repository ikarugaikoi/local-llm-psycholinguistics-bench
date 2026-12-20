abstract type TimeUnit end
struct Quantum <: TimeUnit end
struct Millis <: TimeUnit end
struct Frame <: TimeUnit end
struct Second <: TimeUnit end

quanta(::Type{Quantum}) = 1
quanta(::Type{Millis}) = 6
quanta(::Type{Frame}) = 25
quanta(::Type{Second}) = 6000

unitlabel(::Type{Quantum}) = "q"
unitlabel(::Type{Millis}) = "ms"
unitlabel(::Type{Frame}) = "fr"
unitlabel(::Type{Second}) = "s"

struct Span{U<:TimeUnit,T<:Real}
    value::T
end

struct Stamp{C,U<:TimeUnit,T<:Real}
    value::T
end
