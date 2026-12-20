using Test, SHA, Random
include("report.jl")

@testset Checks "fixed type declarations" begin
    path = joinpath(@__DIR__, "ClockTypes.jl")
    @test isfile(path) && bytes2hex(sha256(read(path))) == "37f2b580bfe94faefbdd88c7b0582f14344030d053fb081150aa64f1b5f37f5b"
end
include("ClockAlign.jl")
using .ClockAlign

struct AudioStep <: TimeUnit end
struct LabMillis <: TimeUnit end
ClockAlign.quanta(::Type{AudioStep}) = 7
ClockAlign.quanta(::Type{LabMillis}) = 6
ClockAlign.unitlabel(::Type{AudioStep}) = "音"
ClockAlign.unitlabel(::Type{LabMillis}) = "lab-ms"

function typed(x, typ, value)
    typeof(x) === typ || return false
    v = x.value
    expected = convert(typeof(v),value)
    v isa AbstractFloat ? abs(v-expected) <= 4eps(expected) : v == expected
end

@testset Checks "clock quantities" begin
    @testset "public names and units" begin
        @test all(s -> s in names(ClockAlign), (:TimeUnit,:Frame,:Second,:Quantum,:Millis,:Span,:Stamp,:quanta,:unitlabel))
        @test quanta.((Frame,Second,Quantum,Millis)) == (25,6000,1,6)
        @test unitlabel.((Frame,Second,Quantum,Millis)) == ("fr","s","q","ms")
    end
    @testset "exact conversions" begin
        # Both exceed the adjacent-integer precision of Float64.
        n = Int64(2)^53+1
        @test typed(convert(Span{Millis,Int64},Span{Quantum,Int64}(6n)),Span{Millis,Int64},n)
        v = big(10)^64 + 17
        @test typed(convert(Span{Quantum,BigInt},Span{AudioStep,BigInt}(v)),Span{Quantum,BigInt},7v)
        @test typed(convert(Span{Frame,Rational{BigInt}},Span{Quantum,BigInt}(v)),Span{Frame,Rational{BigInt}},v//25)
        @test typed(convert(Stamp{:stim,Frame,Rational{Int}},Stamp{:stim,Millis,Int}(-3)),
                    Stamp{:stim,Frame,Rational{Int}},-18//25)
        @test typed(convert(Span{Second,Float32},Span{Frame,Int}(1)),Span{Second,Float32},1//240)
        @test typed(convert(Stamp{:t,Quantum,Float64},Stamp{:t,Frame,Float32}(.375)),
                    Stamp{:t,Quantum,Float64},75//8)
        @test_throws InexactError convert(Span{Millis,Int},Span{Frame,Int}(1))
        @test_throws InexactError convert(Stamp{:t,Quantum,Int},Stamp{:t,Quantum,Rational{Int}}(5//2))
        @test_throws InexactError convert(Span{Millis,Int},Span{Quantum,Int}(6n+1))
    end
    @testset "promotion, both operand orders" begin
        pairs = ((Frame,Frame,Int16,Int32), (Second,Millis,Int,Float64),
                 (LabMillis,Millis,Int16,Int32), (AudioStep,Frame,Rational{Int},Int32),
                 (LabMillis,LabMillis,Float32,Int16), (Quantum,AudioStep,BigInt,Int32))
        for (U,V,T,S) in pairs
            D = U === V ? U : Quantum
            P = promote_type(T,S)
            for wrapper in (Span,Stamp{:stim})
                a,b = wrapper{U,T}(2),wrapper{V,S}(-3)
                target = wrapper{D,P}
                for (l,r) in ((a,b),(b,a))
                    @test Base.promote_rule(typeof(l),typeof(r)) === target
                    @test promote_type(typeof(l),typeof(r)) === target
                end
                l,r = promote(a,b)
                @test typed(l,target,2quanta(U)//quanta(D))
                @test typed(r,target,-3quanta(V)//quanta(D))
            end
        end
    end
    @testset "affine arithmetic and extension units" begin
        rng = MersenneTwister(22061)
        ok = true
        for (U,V) in ((Frame,Millis),(AudioStep,Second),(LabMillis,Millis),(Frame,Frame),(AudioStep,AudioStep))
            for _ in 1:12
                l,r = rand(rng,-80:80)//rand(rng,1:9), Int32(rand(rng,-80:80))
                a,b = Span{U,typeof(l)}(l), Span{V,Int32}(r)
                t,u = Stamp{:tracker,U,typeof(l)}(l), Stamp{:tracker,V,Int32}(r)
                D = U === V ? U : Quantum
                S = promote_type(typeof(l),Int32)
                dist,point = Span{D,S},Stamp{:tracker,D,S}
                plus = (l*quanta(U)+r*quanta(V))/quanta(D)
                minus = (l*quanta(U)-r*quanta(V))/quanta(D)
                ok &= typed(a+b,dist,plus) && typed(a-b,dist,minus) && typed(b-a,dist,-minus)
                ok &= typed(t+b,point,plus) && typed(b+t,point,plus) && typed(t-b,point,minus)
                ok &= typed(t-u,dist,minus) && typed(u-t,dist,-minus)
            end
        end
        @test ok
        a = Span{Frame,Float32}(1.25)
        for r in (Int16(-2), Float32(.75), .2, 3//2)
            T = typeof(a.value*r)
            @test typed(r*a,Span{Frame,T},r*a.value) && typed(a*r,Span{Frame,T},a.value*r)
        end
        ms = Stamp{:scanner,Millis,Float32}(1.5)
        fr = Span{Frame,Float64}(.125)
        @test typed(ms-fr,Stamp{:scanner,Quantum,Float64},47//8)
    end
    @testset "clock isolation and method applicability" begin
        t,u = Stamp{:stim,Second,Int}(1), Stamp{:tracker,Second,Int}(1)
        s = Span{Millis,Int}(7)
        for (f,a,b) in ((+,t,t),(+,t,u),(-,t,u),(-,u,t),(-,s,t),(*,t,3),(*,3,t),(+,s,3),(+,3,s))
            @test !applicable(f,a,b)
        end
        for (T,x) in ((typeof(t),u),(typeof(u),t),(typeof(s),t),(typeof(t),s),(typeof(s),0),(typeof(u),1.3))
            @test_throws MethodError convert(T,x)
        end
    end
    @testset "stored value display" begin
        @test sprint(show,Span{Millis,Rational{Int}}(3//2)) == "3//2 ms"
        @test sprint(show,Stamp{:視線,AudioStep,Int}(-3)) == "-3 音 @視線"
        for x in (-2.5f0, -0.0, big(12))
            value = sprint(show,x)
            @test sprint(show,Span{LabMillis,typeof(x)}(x)) == value * " lab-ms"
            @test sprint(show,Stamp{:stim,Frame,typeof(x)}(x)) == value * " fr @stim"
        end
    end
end
println("ALL PASS")
