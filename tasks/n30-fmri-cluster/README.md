# Cluster inference for a group reading contrast

Implement two functions in `clusters.jl` using Julia's standard library. Run `julia test_visible.jl`. The inputs are synthetic, with all three spatial axes present even when a dimension is 1.

## Observed map

`clusters(stat, affine; threshold, connectivity, minsep)` accepts a 3-D real array, an invertible homogeneous 4×4 voxel-to-mm affine (last row 0,0,0,1), a positive threshold, integer connectivity 6, 18 or 26, and a nonnegative separation distance in mm.

Keep finite voxels with abs(stat) ≥ threshold. Connect only voxels of the same sign. Neighbours differ by at most 1 on each axis and on at least one axis; for 6, 18, 26 connectivity they may differ on at most 1, 2, 3 axes respectively. There is no wrapping. Each connected component is a cluster. Indices in the API are Julia **one-based** (i,j,k) tuples. Lexicographic order compares i first, then j, then k.

- The cluster peak maximizes absolute statistic. Break ties by smallest lexicographic index. To map an index to mm, multiply affine by [i-1,j-1,k-1,1] and use the first three coordinates.
- For local maxima, partition each cluster into connected plateaus of exactly equal absolute value, using the same connectivity. A plateau is a candidate only if **none** of its voxels touches a higher voxel in that cluster. Represent it by its smallest lexicographic index.
- Process candidates by decreasing absolute height, then lexicographically. Keep a candidate if its Euclidean mm distance from **every** previously kept candidate is at least minsep. Equality qualifies. Return indices in acceptance order.
- Return a vector of named tuples with fields `sign` (+1 or -1), `size` (voxel count), `peak` (index triple), `mm` (peak coordinate triple), `maxima` (vector of index triples). Order clusters by decreasing size, then decreasing absolute peak height, then lexicographic peak index. Return an empty vector for an empty map of suprathreshold voxels.

## Sign-flip inference

`cluster_test(subjects, flips, affine; threshold, connectivity, minsep)` accepts a real 4-D array (i,j,k,subject), S≥2, and a B×S matrix of ±1 signs, B≥1. For the observed map, at each voxel compute the one-sample statistic `sqrt(S)*mean(x)/sd(x)` with sample SD (denominator S-1). If any subject is nonfinite, omit that voxel from all maps. Assign statistic 0 when the sample SD is zero. Use the cluster rules above.

For row b of flips, multiply each subject's entire map by that subject's sign, recompute the statistic including its SD, and record the **largest cluster size across both signs** (0 if none). Use rows exactly as supplied, including repeats and identity rows. For each observed cluster of size m, compute `p=(1+count(nullmax .>= m))/(B+1)`. Return a named tuple `(; observed, nullmax, p)` with the observed cluster vector, integer maxima vector in flip row order, and p-value vector in observed cluster order. Floating coordinates and p-values are checked at absolute and relative tolerance 1e-9. Inputs have modest magnitudes. No files or RNG calls are required from the implementation.
