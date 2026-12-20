function window_score!(ws, slice)
    empty!(ws.samples)
    append!(ws.samples, Int64.(slice))
    travel = sum(abs.(diff(ws.samples)); init=Int64(0))
    travel - (maximum(ws.samples) - minimum(ws.samples))
end
