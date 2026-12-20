module SkipFit
export fitlogit, SeparationError

struct SeparationError <: Exception end

function fitlogit(X, y; weights=ones(length(y)), offset=zeros(length(y)))
    error("implement fitlogit")
end
end
