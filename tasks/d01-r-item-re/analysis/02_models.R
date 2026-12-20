library(lmerTest)
d <- read.csv("data/processed/targets.csv")
fit <- lmer(log_rt ~ surprisal_c + kanji_share_c + length_c + (1 | reader),
            data = d, REML = TRUE)
cc <- coef(summary(fit))
terms <- data.frame(term = rownames(cc), estimate = cc[, 1], se = cc[, 2],
                    df = cc[, 3], t = cc[, 4], p = cc[, 5])
write.csv(terms, "results/target_terms.csv", row.names = FALSE)
v <- as.data.frame(VarCorr(fit))
variance <- data.frame(group = v$grp, variance = v$vcov, n_obs = nobs(fit))
write.csv(variance, "results/target_variance.csv", row.names = FALSE)
