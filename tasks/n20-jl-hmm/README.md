# Recover eye-movement states across trials

Implement `infer(p, x)` and `train(p, trials, iterations; minvar=1e-4)` in module `EyeHMM` in `EyeHMM.jl`. Run `julia visible.jl` with Julia standard libraries. Leave the tests intact.

A tracker exports a nonempty vector of signed horizontal velocities for each trial. Infer a latent state at every sample, then recalibrate a shared model from multiple trials. State labels run from 1 to K, in caller order (usually fixation, rightward saccade, leftward saccade). Keep this order throughout.

## Inference

The input is a named tuple of Float64 arrays with fields `pi` (initial probability vector), `A` (K×K transition matrix, source in row, destination in column), `mu` and `var` (state means and **variances**, both vectors). Each state emits a univariate Gaussian density, including its normalizing constant. Use log-space forward–backward and Viterbi recurrences. An exact zero in `pi` or `A` forbids that start or transition. A zero transition can coexist with a nonzero posterior for its destination.

Return a named tuple with `ll` (Float64 log marginal density of the complete sequence), `gamma` (T×K Matrix{Float64} of smoothed single-sample posterior probabilities given the **whole** sequence) and `path` (Vector{Int} giving the globally most probable state sequence). In a Viterbi score tie choose the smaller predecessor for that destination; at termination choose the smaller final state. This compares tied paths starting at their **last** state and moving backward. Single-sample trials include an emission and no transitions.

## Training

Perform exactly the requested number of simultaneous Baum–Welch updates. Each trial starts independently with the current `pi`. In every E step compute smoothed single-state and adjacent-pair probabilities under the same current parameters for all trials. In every M step:

- Average first-sample posteriors across trials for the new initial distribution.
- Sum pair probabilities within trials. Normalize each source row by its total outgoing expected count. If this is zero, keep that row from the previous iteration.
- Pool every sample with its state posterior as weight. Fit the weighted mean and the weighted **population** variance around the new mean. Clamp each updated variance below by `minvar`. For zero expected occupancy, retain both old emission parameters, even when the old variance is below the floor.

Return the updated parameter named tuple. Zero iterations returns the original parameter values. Do not mutate parameter arrays, samples or the trials collection.

Inputs are valid, K is 1–4, variances and `minvar` are positive, and training receives at least one trial. Every sequence is a nonempty vector of finite Float64 values. Probabilities sum to one in each distribution. Lengths can reach 6,000 samples. Individual Gaussian log densities in the numerical fixtures have magnitude below 2,000. In training, each positive pooled state occupancy or positive outgoing row total exceeds 1e-10. Individual emission densities and whole-sequence likelihoods can underflow if formed before taking logs. For log likelihood the tolerance is `1e-6 + 1e-11*abs(expected)`, for posterior probabilities 1e-7 absolute, and for each trained parameter 1e-6 absolute.
