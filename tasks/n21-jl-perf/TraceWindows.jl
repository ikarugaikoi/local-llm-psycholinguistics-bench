module TraceWindows
export WindowWork, backtrack!

struct WindowWork
    capacity::Int
    samples::Vector{Any}
    function WindowWork(n::Int)
        n >= 0 || throw(ArgumentError("negative capacity"))
        new(n, Any[])
    end
end

include("window_kernel.jl")

function backtrack!(out::Vector{Int64}, x::Vector{Int32}, line::Vector{Int32}, w::Int, ws::WindowWork)
    n = length(x)
    w > 0 || throw(ArgumentError("window width"))
    n == length(out) == length(line) && ws.capacity >= n || throw(DimensionMismatch("trace storage"))
    first = 1
    for i in eachindex(x)
        if i > 1 && line[i] != line[i-1]
            first = i
        end
        out[i] = i-first+1 < w ? -1 : window_score!(ws, x[i-w+1:i])
    end
    out
end
end
