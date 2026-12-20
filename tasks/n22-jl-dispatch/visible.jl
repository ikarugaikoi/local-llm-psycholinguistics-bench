using Test
include("ClockAlign.jl")
using .ClockAlign

@testset "clock alignment" begin
    s = Span{Second,Int}(2)
    ms = convert(Span{Millis,Int},s)
    @test ms isa Span{Millis,Int} && ms.value == 2000
    a,b = Span{Frame,Int32}(1),Span{Millis,Int64}(1)
    @test promote_type(typeof(a),typeof(b)) == Span{Quantum,Int64}
    @test (a+b).value == 31
    t = Stamp{:tracker,Frame,Int}(7)
    @test sprint(show,t) == "7 fr @tracker"
    @test (t+a) isa Stamp{:tracker,Frame,Int} && (t+a).value == 8
    @test (2*b).value == 2
end
println("ALL PASS")
