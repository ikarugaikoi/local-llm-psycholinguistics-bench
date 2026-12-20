using Test
include("SkipFit.jl")
using .SkipFit

@testset "word skipping" begin
    f = fitlogit(ones(4,1), [1,0,0,0])
    @test abs(only(f.coef)+log(3)) <= 1e-6
    @test abs(only(f.se)-sqrt(4/3)) <= 1e-6
    @test abs(f.loglik - (log(0.25) + 3log(0.75))) <= 1e-6
    X = [1 0; 1 0; 1 1; 1 1]
    weighted = fitlogit(X, [0,1,0,1]; weights=[2,1,1,2])
    @test maximum(abs,weighted.coef - [-log(2),2log(2)]) <= 1e-6
    @test_throws ArgumentError fitlogit(X, [1,0])
    @test_throws SeparationError fitlogit(ones(3,1), ones(3))
end
println("ALL PASS")
