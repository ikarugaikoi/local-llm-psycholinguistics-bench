using Test, Random
include("report.jl")
include("TraceWindows.jl")
using .TraceWindows

# Definition-level oracle for small traces, independent of the timed baseline.
function literal(x,line,w)
    map(eachindex(x)) do i
        a = i-w+1
        if a < 1 || !all(==(line[i]), line[a:i])
            return Int64(-1)
        end
        vals = Int64.(x[a:i])
        sum(abs,diff(vals);init=Int64(0)) - (maximum(vals)-minimum(vals))
    end
end

function checktrace(x,line,w,ws)
    before = copy(x), copy(line)
    expect = literal(x,line,w)
    out = fill(typemin(Int64),length(x))
    got = backtrack!(out,x,line,w,ws)
    got === out && out == expect && (x,line) == before
end

function full_scan!(out,x,line,w,ws)
    start = 1
    @inbounds for i in eachindex(x)
        if i > 1 && line[i] != line[i-1]
            start = i
        end
        a = i-w+1
        if a < start
            out[i] = -1
            continue
        end
        low = high = previous = Int64(x[a])
        distance = Int64(0)
        for j in a+1:i
            current = Int64(x[j])
            low = min(low,current)
            high = max(high,current)
            distance += abs(current-previous)
            previous = current
        end
        out[i] = distance - (high-low)
    end
    out
end

function best_batch(f::F,out,x,line,w,ws,reps) where F
    f(out,x,line,w,ws)
    best = Inf
    for _ in 1:5
        seconds = @elapsed for _ in 1:reps
            f(out,x,line,w,ws)
        end
        best = min(best,seconds/reps)
    end
    best
end

function measured()
    rng = MersenneTwister(21616)
    n,w = 32768,2048
    x = rand(rng,Int32(-4096):Int32(4096),n)
    line = Int32[div(i-1,8301)%2 for i in 1:n]
    ws = WindowWork(n+10)
    out, want = zeros(Int64,n), zeros(Int64,n)
    reference_time = best_batch(full_scan!,want,x,line,w,ws,2)
    candidate_time = best_batch(backtrack!,out,x,line,w,ws,8)
    @test out == want
    speedup = reference_time/candidate_time
    println("Full scan ", round(reference_time*1e3;digits=3), " ms, candidate ",
            round(candidate_time*1e3;digits=3), " ms, speedup ",round(speedup;digits=2),"x")
    @test speedup >= 12
end

function allocated_calls()
    ws = WindowWork(1024)
    x1 = Int32[mod(i*i,17) for i in 1:1000]
    l1 = fill(Int32(3),1000)
    x2,l2 = x1[1:14],l1[1:14]
    o1,o2 = zeros(Int64,1000),zeros(Int64,14)
    backtrack!(o1,x1,l1,9,ws)
    # First use of each new length/width occurs inside the measurement.
    b1 = @allocated backtrack!(o2,x2,l2,6,ws)
    b2 = @allocated backtrack!(o1,x1,l1,311,ws)
    println("Allocated bytes on reused workspace: ",b1,", ",b2)
    @test (b1,b2) == (0,0)
end

@testset Checks "gaze window refactor" begin
    @testset "endpoints, runs and wide differences" begin
        ws = WindowWork(256)
        m,M = typemin(Int32),typemax(Int32)
        for x in (Int32[], Int32[m], fill(Int32(4),20), Int32.(1:25), Int32.(30:-1:1),
                  Int32[m,M,m,M,m,0,0,M,M,m,m], Int32[1,2,2,2,0,0,2,2,1])
            n = length(x)
            for line in (ones(Int32,n), Int32[(i÷4)%2 for i in 1:n]), w in unique([1,2,3,4,max(n,1),n+8])
                @test checktrace(x,line,w,ws)
            end
        end
        @test checktrace(Int32[],Int32[],1,WindowWork(0))
    end
    @testset "seeded workspace reuse" begin
        rng = MersenneTwister(21001)
        ws = WindowWork(160)
        for _ in 1:100
            n = rand(rng,1:160)
            x = rand(rng,Int32,n)
            line = Int32.(cumsum(rand(rng,n) .< .06) .% 3)
            @test checktrace(x,line,rand(rng,1:35),ws)
        end
    end
    @testset "edited trace in reused storage" begin
        ws = WindowWork(6)
        x = Int32[1,4,2,8,5,3]
        l = ones(Int32,6)
        out = zeros(Int64,6)
        backtrack!(out,x,l,3,ws)
        x[3] = -9
        l[5] = 2
        fill!(out,100)
        @test backtrack!(out,x,l,3,ws) === out && out == literal(x,l,3)
    end
    @testset "preconditions before writes" begin
        @test_throws ArgumentError WindowWork(-3)
        x,line,out = ones(Int32,5),zeros(Int32,5),fill(Int64(818),5)
        for k in (-2,0)
            @test_throws ArgumentError backtrack!(out,x,line,k,WindowWork(5))
        end
        @test_throws DimensionMismatch backtrack!(out,x,line,3,WindowWork(4))
        @test_throws DimensionMismatch backtrack!(out,x[1:4],line,2,WindowWork(5))
        @test_throws DimensionMismatch backtrack!(out,x,line[1:4],2,WindowWork(5))
        @test_throws DimensionMismatch backtrack!(out,x[1:4],line[1:4],2,WindowWork(5))
        @test all(==(818),out)
    end
    @testset "warm allocation" begin
        allocated_calls()
    end
    @testset "wide-window throughput" begin
        measured()
    end
end
println("ALL PASS")
