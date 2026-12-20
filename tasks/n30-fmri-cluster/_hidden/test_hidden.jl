using Test
using Random
Random.seed!(3047)
include("clusters.jl")

numbers(io, T) = parse.(T, split(readline(io)))
function dense(io, T)
    dims = numbers(io, Int)
    reshape(numbers(io, T), Tuple(dims))
end

function expected_clusters(io)
    result = NamedTuple[]
    for _ in 1:parse(Int, readline(io))
        row = numbers(io, Float64)
        count = Int(row[9])
        maxima = [Tuple(Int.(row[10+3*k:12+3*k])) for k in 0:count-1]
        push!(result, (sign=Int(row[1]), size=Int(row[2]), peak=Tuple(Int.(row[3:5])),
                       mm=Tuple(row[6:8]), maxima=maxima))
    end
    result
end

function compare_clusters(actual, expected)
    actual isa AbstractVector && length(actual) == length(expected) || return "cluster count"
    for (c, want) in zip(actual, expected)
        c isa NamedTuple || return "cluster record"
        (c.sign, c.size, c.peak) == (want.sign, want.size, want.peak) || return "sign, size or peak order"
        c.maxima == want.maxima || return "local maxima"
        c.mm isa Tuple && length(c.mm) == 3 || return "coordinate triple"
        all(isapprox.(c.mm, want.mm; rtol=1e-9, atol=1e-9)) || return "peak coordinates"
    end
    ""
end

function compare_permutation(out, want, nullmax, p)
    out isa NamedTuple || return "permutation record"
    issues = filter(!isempty, [compare_clusters(out.observed, want)])
    if !(out.nullmax isa AbstractVector && all(x -> x isa Integer, out.nullmax) && out.nullmax == nullmax)
        push!(issues, "flip maxima")
    end
    if size(out.p) != size(p) || !all(isapprox.(out.p, p; rtol=1e-9, atol=1e-9))
        push!(issues, "corrected p")
    end
    join(issues, ", ")
end

@testset "scanner-space inference" showtiming=false begin
    failures = String[]
    cases = 0
    open(joinpath(@__DIR__, "cluster_cases.txt")) do io
        while !eof(io)
            cases += 1
            kind, name = split(readline(io))
            a = dense(io, Float64)
            affine = reshape(numbers(io, Float64), 4, 4)
            threshold, conn, minsep = numbers(io, Float64)
            args = (; threshold, connectivity=Int(conn), minsep)
            want = expected_clusters(io)
            # Read the full case before calling the submission, even if that call fails.
            if kind == "test"
                flips = dense(io, Int)
                nullmax = numbers(io, Int)
                p = numbers(io, Float64)
            end
            issue = try
                if kind == "map"
                    compare_clusters(clusters(a, affine; args...), want)
                else
                    compare_permutation(cluster_test(a, flips, affine; args...), want, nullmax, p)
                end
            catch err
                sprint(showerror, err)
            end
            if !isempty(issue)
                println("FAIL ", name, " (", first(issue, 150), ")")
                push!(failures, name)
            end
        end
    end
    println(cases, " map and permutation cases")
    @test isempty(failures)
end
println("ALL PASS")
