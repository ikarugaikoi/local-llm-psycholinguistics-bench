using Test
include("EyeHMM.jl")
using .EyeHMM

@testset "tracker calibration" begin
    p = (pi=[.75,.25], A=[.8 .2; .8 .2], mu=[0.,2.], var=ones(2))
    x = [0.,2.]
    f = infer(p,x)
    a = [.75,.25*exp(-2)]
    b = [.8*exp(-2),.2]
    expected_ll = log(sum(a)*sum(b)/(2*pi))
    @test abs(f.ll - expected_ll) <= 1e-6 + 1e-11*abs(expected_ll)
    @test maximum(abs, f.gamma - vcat((a/sum(a))', (b/sum(b))')) <= 1e-7
    @test f.path == [1,2]
    single = (pi=[1.], A=ones(1,1), mu=[7.], var=[9.])
    fitted = train(single, [[1.,3.,5.]], 1)
    @test abs(only(fitted.mu)-3) <= 1e-6
    @test abs(only(fitted.var)-8/3) <= 1e-6
    @test abs(only(fitted.pi)-1) <= 1e-6 && abs(only(fitted.A)-1) <= 1e-6
end
println("ALL PASS")
