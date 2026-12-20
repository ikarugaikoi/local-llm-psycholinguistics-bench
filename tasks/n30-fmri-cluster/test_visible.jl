using Test
using LinearAlgebra
include("clusters.jl")

@testset "reading contrast" showtiming=false begin
    affine = Matrix{Float64}(I, 4, 4)
    affine[1, 1] = 2
    affine[2, 4] = -7
    stat = zeros(4, 3, 2)
    stat[2:3, 1, 1] = [3., 4.]
    stat[1, 3, 2] = -5.
    found = clusters(stat, affine; threshold=3., connectivity=6, minsep=1.)
    @test length(found) == 2
    @test (found[1].sign, found[1].size, found[1].peak) == (1, 2, (3,1,1))
    @test found[1].mm == (4., -7., 0.)
    @test found[1].maxima == [(3,1,1)]
    @test (found[2].sign, found[2].size, found[2].peak) == (-1, 1, (1,3,2))

    subjects = reshape([1., 2., 3.], 1, 1, 1, 3)
    flips = [1 1 1; -1 1 -1]
    result = cluster_test(subjects, flips, affine; threshold=2., connectivity=6, minsep=0.)
    @test only(result.observed).size == 1
    @test result.nullmax == [1, 0]
    @test result.p ≈ [2/3]
end
println("ALL PASS")
