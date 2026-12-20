# Enumerate all paths for tiny cases. This computes posterior marginals
# and transition expectations without either dynamic-programming recurrence.
function enumerate_paths(p, x)
    K,T = length(p.pi),length(x)
    paths = vec(collect(Iterators.product(ntuple(_ -> 1:K,T)...)))
    scores = map(paths) do path
        s = log(p.pi[path[1]])
        for t in 1:T
            j = path[t]
            s -= (log(2pi*p.var[j]) + (x[t]-p.mu[j])^2/p.var[j])/2
            t > 1 && (s += log(p.A[path[t-1],j]))
        end
        s
    end
    # Iteration order varies the first state fastest: first maximum wins
    # when tied paths are compared from their ends.
    best = argmax(scores)
    mass = exp.(scores .- scores[best])
    ll = scores[best] + log(sum(mass))
    mass ./= sum(mass)
    gamma, pairs = zeros(T,K), zeros(K,K)
    for (s, path) in zip(mass,paths), t in 1:T
        gamma[t,path[t]] += s
        t > 1 && (pairs[path[t-1], path[t]] += s)
    end
    (; ll, gamma, path=collect(paths[best]), pairs)
end

function exhaustive_em(p, trials, iterations, floorvar)
    for _ in 1:iterations
        records = [enumerate_paths(p,x) for x in trials]
        counts = sum(r.pairs for r in records)
        pi = sum(r.gamma[1,:] for r in records)/length(records)
        A, mu, var = copy(p.A), copy(p.mu), copy(p.var)
        x = vcat(trials...)
        g = vcat((r.gamma for r in records)...)
        for j in eachindex(mu)
            s = sum(counts[j,:])
            s > 0 && (A[j,:] = counts[j,:]/s)
            occ = sum(g[:,j])
            if occ > 0
                weights = g[:,j]/occ
                mu[j] = sum(weights .* x)
                var[j] = max(floorvar, sum(weights .* (x .- mu[j]).^2))
            end
        end
        p = (; pi,A,mu,var)
    end
    p
end

# Independently filter in scaled probability space, then condition each
# previous state on its successor. Used only with moderate emission densities.
function filter_smooth(p, x)
    T, K = length(x), length(p.pi)
    filtered = zeros(T,K)
    predicted = zeros(T,K)
    ll = 0.0
    for t in 1:T
        prior = t == 1 ? p.pi : p.A' * filtered[t-1,:]
        predicted[t,:] = prior
        weights = prior .* exp.(-0.5 .* (x[t] .- p.mu).^2 ./ p.var) ./ sqrt.(2pi .* p.var)
        ll += log(sum(weights))
        filtered[t,:] = weights/sum(weights)
    end
    gamma = copy(filtered)
    pairs = zeros(K,K)
    for t in T-1:-1:1
        pair = (filtered[t,:] .* p.A) .* (gamma[t+1,:] ./ predicted[t+1,:])'
        gamma[t,:] = vec(sum(pair;dims=2))
        pairs .+= pair
    end
    W = gamma ./ sum(gamma;dims=1)
    mu = W' * x
    var = vec(sum(W .* (x .- mu').^2;dims=1))
    trained = (pi=gamma[1,:], A=pairs ./ sum(pairs;dims=2), mu=mu, var=max.(var,1e-4))
    (; ll, gamma, trained)
end
