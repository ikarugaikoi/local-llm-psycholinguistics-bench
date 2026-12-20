# Weighted skip decisions

A reading lab models whether the reader skipped a word. Implement `fitlogit(X, y; weights=ones(length(y)), offset=zeros(length(y)))` in module `SkipFit` in `SkipFit.jl`. Run `julia visible.jl`. Use Julia standard libraries only and leave the tests intact.

Each row of the numeric matrix `X` is one design vector. Use exactly the columns supplied. The caller supplies a column of ones if the design needs an intercept. The binary vector `y` records a skip as 1. Nonnegative, possibly fractional frequency weights multiply each row's contribution. The offset is a known additive log-odds term with coefficient fixed at one. Leave all inputs untouched.

Fit the unpenalized Bernoulli model by iteratively reweighted least squares (a Newton update using the observed information is equivalent). For row i the linear predictor is `offset[i] + dot(X[i,:], coef)` and its skip probability is the logistic function of that predictor. Return a named tuple with these fields:

- `coef` is a Float64 vector of fitted coefficients in input column order.
- `se` is a Float64 vector of standard errors, the square roots of the diagonal of the inverse of `X' * Diagonal(weights .* p .* (1 .- p)) * X` evaluated at the fit.
- `loglik` is the Float64 sum of the weighted log probabilities of the observed outcomes, without any binomial coefficient or penalty. Use the original frequency scale for both the information and the likelihood.

Numerical comparisons use absolute tolerance 1e-6 per entry. For example, an intercept alone with one skip in four equally weighted observations has coefficient `-log(3)` and SE `sqrt(4/3)`.

## Errors and supported inputs

1. Throw `ArgumentError` for empty designs (either axis), length mismatches, nonfinite entries in any input, nonbinary responses, negative weights or no positive weights. Validate values even on zero-weight rows.
2. Discard rows of weight zero. If the remaining design lacks full column rank, throw `ArgumentError`. This takes precedence over separation.
3. Throw `SkipFit.SeparationError` (a subtype of `Exception`) for **complete or quasi-complete separation**. More precisely, a direction d separates if every retained row has `(2*y[i]-1) * dot(X[i,:], d) >= 0` and at least one has a strict inequality. The finite offsets do not change this criterion. Large coefficients alone do not establish separation. A ridge estimate or the last finite iterate is not a valid answer.

The numerical workload has at most 128 rows, positive frequencies from 0.25 to 1e6, 1–4 columns, at most 20 distinct retained design vectors, integer-valued design entries of magnitude at most 64, and finite offsets of magnitude at most 4. Inputs may be integer or floating point arrays. Finite fits in the tests are well conditioned and have fitted linear predictors of magnitude below 18.
