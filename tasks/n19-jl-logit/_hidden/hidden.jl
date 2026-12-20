using Test, Random
include("report.jl")
include("SkipFit.jl")
using .SkipFit
include("fit_oracle.jl")

function matches(f,want)
    f isa NamedTuple && f.coef isa Vector{Float64} && f.se isa Vector{Float64} &&
    f.loglik isa Float64 && size(f.coef) == size(want.coef) && size(f.se) == size(want.se) &&
    maximum(abs, f.coef-want.coef) <= 1e-6 && maximum(abs, f.se-want.se) <= 1e-6 &&
    abs(f.loglik-want.loglik) <= 1e-6
end

@testset Checks "skip decisions" begin
    @testset "frequency-scale uncertainty" begin
        f = fitlogit(ones(Int,3,1), [0,1,1]; weights=[6,1.5,0.5])
        @test matches(f, (coef=[-log(3)], se=[sqrt(2/3)], loglik=6log(.75)+2log(.25)))
    end
    @testset "finite offsets, no implicit intercept" begin
        X = reshape([0,1,0,1], :, 1)
        y = [0,0,0,1]
        o = [-4,2,3,2]
        @test matches(fitlogit(X,y; offset=o), oracle(X,y,ones(4),o))
        # Finite, strongly unbalanced data still have a finite optimum.
        X = ones(2,1)
        @test matches(fitlogit(X,[1,0]; weights=[1e6,1]), oracle(X,[1,0],[1e6,1],[0,0]))
    end
    @testset "overlap without matched rows" begin
        X = [1 -2; 1 -1; 1 1; 1 2]
        y = [0,1,1,0]
        @test matches(fitlogit(X,y), oracle(X,y,ones(4),zeros(4)))
        # One observed class can still have a finite optimum without an intercept.
        X = reshape([-2,-1,1,3],:,1)
        @test matches(fitlogit(X,ones(4)),oracle(X,ones(4),ones(4),zeros(4)))
    end
    @testset "seeded weighted fits" begin
        rng = MersenneTwister(1906)
        ok = true
        for d in 1:4, trial in 1:5
            basis = Matrix{Int}(I,d,d)
            rows = vcat(basis, rand(rng,-3:3,7,d))
            X = vcat(rows, rows, rand(rng,-3:3,1,d))
            n = size(rows,1)
            y = vcat(zeros(Int,n),ones(Int,n),0)
            w = vcat(rand(rng,1:15,2n) ./ 4, 0.0)
            o = rand(rng,-8:8,2n+1) ./ 2
            perm = randperm(rng, length(w))
            X,y,w,o = X[perm,:], y[perm], w[perm], o[perm]
            want = oracle(X,y,w,o)
            saved = deepcopy((X,y,w,o))
            f = fitlogit(X,y; weights=w,offset=o)
            ok &= matches(f,want) && (X,y,w,o) == saved
        end
        @test ok
    end
    @testset "separating directions" begin
        @test SkipFit.SeparationError <: Exception
        @test_throws SeparationError fitlogit([1 7; 1 9; 1 10; 1 12], [0,0,1,1])
        @test_throws SeparationError fitlogit(ones(3,1), zeros(3))
        # Each sign occurs at the boundary. A zero-mass row opposes the ray.
        X = [1 2 1; 1 2 1; 1 3 2; 1 1 2; 1 0 0; 1 3 2]
        @test_throws SeparationError fitlogit(X,[0,1,1,0,0,0]; weights=[1,2,3,4,5,0], offset=ones(6))
        @test_throws SeparationError fitlogit(reshape([0,0,-1,2],:,1),[1,0,0,1])
        @test_throws SeparationError fitlogit([1 0; 1 1; 1 1], [1,0,1])
        # Only a combination of predictors separates these supports.
        oblique = [1 3 -1; 1 -1 3; 1 1 1; 1 -3 1; 1 1 -3; 1 -1 -1]
        y = [1,1,1,0,0,0]
        @test_throws SeparationError fitlogit(oblique,y)
        boundary = vcat(oblique,[1 -1 1; 1 -1 1])
        four = hcat(boundary,[0,2,1,1,0,-2,1,1])
        @test_throws SeparationError fitlogit(four,vcat(y,[0,1]); offset=fill(-2.0,8))
    end
    @testset "validation and precedence" begin
        @test_throws ArgumentError fitlogit(zeros(0,2),Int[])
        @test_throws ArgumentError fitlogit(zeros(2,0),[0,1])
        X,y = ones(3,1), [0,0,1]
        for bad in ([1.0,-0.1,1], zeros(3), [1.0,1,Inf], [NaN,1,1], [1,2])
            @test_throws ArgumentError fitlogit(X,y;weights=bad)
        end
        for bad in ([0,0], [NaN,0,0], [0,Inf,0])
            @test_throws ArgumentError fitlogit(X,y; offset=bad,weights=[0,1,1])
        end
        for bad in ([2,0,1], [NaN,0,1], [0,1])
            @test_throws ArgumentError fitlogit(X,bad; weights=[0,1,1])
        end
        @test_throws ArgumentError fitlogit(reshape([Inf,1,1],:,1),y;weights=[0,1,1])
        @test_throws ArgumentError fitlogit([1 0;1 0;1 2],ones(3);weights=[1,1,0])
    end
end
println("ALL PASS")
