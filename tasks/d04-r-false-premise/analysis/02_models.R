library(lmerTest)
d <- read.csv("data/processed/critical.csv")
d$space <- relevel(factor(d$space), "compact")
fit <- lmer(log_rt ~ surprisal * space + length_c + (1 | reader) + (1 | item),
            data = d, REML = TRUE)
a <- coef(summary(fit))
tab <- data.frame(term = rownames(a), estimate = a[,1], se = a[,2], df = a[,3],
                  t = a[,4], p = a[,5])
write.csv(tab, "results/current_terms.csv", row.names = FALSE)
