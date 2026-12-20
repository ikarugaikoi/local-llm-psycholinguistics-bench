using Test
include("TraceWindows.jl")
using .TraceWindows

function smoke()
    ws = WindowWork(64)
    x = Int32[4,9,7,8,3,4]
    line = Int32[1,1,1,1,2,2]
    out = fill(Int64(999),length(x))
    @test backtrack!(out,x,line,3,ws) === out
    @test out == [-1,-1,2,1,-1,-1]
    backtrack!(out,x,line,1,ws)
    @test out == zeros(Int64,6)
    @test_throws ArgumentError backtrack!(out,x,line,0,ws)
    x = Int32[mod(i*i,19) for i in 1:64]
    line = ones(Int32,64)
    out = zeros(Int64,64)
    backtrack!(out,x,line,9,ws)
    bytes = @allocated backtrack!(out,x,line,9,ws)
    @test bytes <= 4096
end

@testset "rolling travel" begin
    smoke()
end
println("ALL PASS")
