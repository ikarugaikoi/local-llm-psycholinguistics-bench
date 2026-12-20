# Independent high-precision oracle for finite fits. Accumulate scalar row
# contributions to the gradient and Hessian; no solver code is imported.
using LinearAlgebra
function oracle(X, y, w, o)
    setprecision(192) do
        d = size(X, 2)
        b = zeros(BigFloat, d)
        rows = [BigFloat.(X[i,:]) for i in axes(X, 1)]
        weights = BigFloat.(w)
        function likelihood(beta)
            sum(eachindex(y)) do i
                margin = (2Int(y[i])-1) * (dot(rows[i], beta) + BigFloat(o[i]))
                -weights[i] * log1p(exp(-margin))
            end
        end
        for _ in 1:100
            H = zeros(BigFloat, d, d)
            g = zeros(BigFloat, d)
            for (i,x) in enumerate(rows)
                q = inv(1 + exp(-dot(b,x) - BigFloat(o[i])))
                H .+= (weights[i]*q*(1-q)) .* (x*x')
                g .+= (weights[i]*(y[i]-q)) .* x
            end
            step = H \ g
            if maximum(abs, step) < big"1e-26"
                return (coef=Float64.(b), se=Float64.(sqrt.(diag(inv(H)))),
                        loglik=Float64(likelihood(b)))
            end
            alpha = big"1.0"
            while likelihood(b + alpha*step) < likelihood(b) - big"1e-48"
                alpha /= 2
            end
            b += alpha*step
        end
        error("oracle failed on finite fixture")
    end
end
