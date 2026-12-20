# A compact Test reporter keeps a failing differential sweep out of the agent's transcript.
mutable struct Checks <: Test.AbstractTestSet
    description::String
    total::Int
    failures::Int
end
Checks(name; kwargs...) = Checks(name,0,0)

function Test.record(group::Checks, result::Test.Result)
    group.total += 1
    if !(result isa Test.Pass)
        group.failures += 1
        if group.failures <= 2
            println("FAIL ",group.description," (",basename(string(result.source.file)),":",result.source.line,")")
        end
    end
    result
end

function Test.finish(group::Checks)
    if Test.get_testset_depth() > 0
        parent = Test.get_testset()
        parent.total += group.total
        parent.failures += group.failures
    else
        println(group.description,": ",group.total-group.failures,"/",group.total," passed")
        group.failures == 0 || exit(1)
    end
    group
end
