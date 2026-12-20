pairs <- read.csv("data/processed/paired_trials.csv")
block <- function(x, caption) {
  data.frame(construction = caption, N = nrow(x), readers = length(unique(x$reader)),
             items = length(unique(x$item)), mean_window_ms = mean(x$window_ms),
             sd_window_ms = sd(x$window_ms))
}
groups <- split(pairs, pairs$construction)
rows <- Map(block, groups, names(groups))
rows[[length(rows) + 1]] <- block(pairs, "pooled")
write.csv(do.call(rbind, rows), "results/table3.csv", row.names = FALSE)
