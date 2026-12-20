using Test, Random
include("report.jl")
include("EyeHMM.jl")
using .EyeHMM
include("path_oracle.jl")

function closearray(a,b,tol)
    size(a) == size(b) && maximum(abs,a-b) <= tol
end
function infermatch(f,r)
    f isa NamedTuple && f.ll isa Float64 && f.gamma isa Matrix{Float64} && f.path isa Vector{Int} &&
    abs(f.ll-r.ll) <= 1e-6 + 1e-11*abs(r.ll) && closearray(f.gamma,r.gamma,1e-7) && f.path == r.path
end
function trainmatch(p,q)
    p isa NamedTuple && all(closearray(getproperty(p,k),getproperty(q,k),1e-6) for k in (:pi,:A,:mu,:var))
end

@testset Checks "gaze states" begin
    @testset "smoothing and global path" begin
        p = (pi=[.65,.35], A=[.45 .55; .99 .01], mu=zeros(2), var=ones(2))
        x = zeros(2)
        @test infermatch(infer(p,x),enumerate_paths(p,x))
        rng = MersenneTwister(2108)
        ok = true
        for k in 1:4, n in 1:5
            A = rand(rng,k,k)
            A ./= sum(A;dims=2)
            initial = rand(rng,k)
            p = (pi=initial/sum(initial), A=A, mu=randn(rng,k), var=.1 .+ rand(rng,k))
            x = randn(rng,n)
            saved = deepcopy((p,x))
            expected = enumerate_paths(p,x)
            ok &= infermatch(infer(p,x),expected) && (p,x) == saved
        end
        @test ok
    end
    @testset "zeros and Viterbi ties" begin
        p = (pi=[.5,.5], A=[0. 1.; 1. 0.], mu=zeros(2), var=ones(2))
        for n in 1:5
            x = fill(0.5,n)
            @test infermatch(infer(p,x),enumerate_paths(p,x))
        end
        p = (pi=[.5,.5,0.], A=[0. 0. 1.; 0. 0. 1.; .5 .5 0.], mu=zeros(3), var=ones(3))
        @test infer(p,zeros(4)).path == [1,3,1,3]
        @test infermatch(infer(p,zeros(4)),enumerate_paths(p,zeros(4)))
    end
    @testset "long trace, individual density underflow" begin
        # Independent states give a factorized oracle even for 6,000 samples.
        prob = [.2,.5,.3]
        p = (pi=prob, A=repeat(prob',3), mu=[-1.,0.,.7], var=[.94,1.,.99])
        x = [isodd(t) ? 41.0+(t%9)/7 : -45.0+(t%5)/3 for t in 1:6000]
        gamma = zeros(length(x),3)
        path = zeros(Int,length(x))
        ll = 0.0
        for (t,v) in enumerate(x)
            s = log.(prob) - .5 .* (log.(2pi .* p.var) + (v .- p.mu).^2 ./ p.var)
            path[t] = argmax(s)
            q = exp.(s .- maximum(s))
            gamma[t,:] = q/sum(q)
            ll += maximum(s)+log(sum(q))
        end
        @test infermatch(infer(p,x), (; ll, gamma, path))
    end
    @testset "long correlated trace and EM" begin
        p = (pi=[.5,.3,.2], A=[.94 .05 .01; .02 .95 .03; .09 .04 .87],
             mu=[-.6,.2,.9], var=[.8,.6,.9])
        rng = MersenneTwister(2068)
        x = [sin(t/21)+.4*randn(rng) for t in 1:4096]
        want = filter_smooth(p,x)
        f = infer(p,x)
        @test abs(f.ll-want.ll) <= 1e-6 + 1e-11*abs(want.ll)
        @test closearray(f.gamma,want.gamma,1e-7)
        @test trainmatch(train(p,[x],1),want.trained)
    end
    @testset "trial boundaries and repeated EM" begin
        p = (pi=[.7,.3], A=[.82 .18; .22 .78], mu=[-1.,1.], var=[.8,.6])
        trials = [[-.3,1.2,1.0], [1.5], [-1.5,-.9], [-1.1,.4,1.2,1.1]]
        for n in (0,1,3)
            saved = deepcopy((p,trials))
            want = exhaustive_em(p,trials,n,.25)
            @test trainmatch(train(p,trials,n;minvar=.25), want)
            @test (p,trials) == saved
        end
        # Different random trial mixtures exercise pooled, soft counts.
        rng = MersenneTwister(761)
        for _ in 1:4
            trials = [randn(rng,n) for n in (4,2,1,5)]
            @test trainmatch(train(p,trials,2),exhaustive_em(p,trials,2,1e-4))
        end
    end
    @testset "zero counts, floors and singleton trials" begin
        p = (pi=[1.,0.,0.], A=[0. 1. 0.; 0. 1. 0.; .1 .3 .6], mu=[0.,1.,5.], var=[.1,.5,.02])
        for trials in ([[2.],[3.],[4.]], [[2.,1.]], [[2.,1.],[2.],[2.,1.]])
            @test trainmatch(train(p,trials,2;minvar=.25),exhaustive_em(p,trials,2,.25))
        end
        q = (pi=[1.], A=ones(1,1), mu=[1e8], var=[1.])
        xs = [[1e8+.25,1e8-.25,1e8+1.],[1e8-.5]]
        @test trainmatch(train(q,xs,1),exhaustive_em(q,xs,1,1e-4))
        @test closearray(train(q,[[1e8]],1).var,[1e-4],1e-6)
    end
end
println("ALL PASS")
