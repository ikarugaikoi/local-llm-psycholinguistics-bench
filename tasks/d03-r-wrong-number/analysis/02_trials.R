r <- read.csv("data/processed/eligible_regions.csv")
keys <- c("reader", "visit", "trial", "item", "construction")
head_rows <- r[r$region == "head", c(keys, "rt_ms")]
tail_rows <- r[r$region == "tail", c(keys, "rt_ms")]
paired <- merge(head_rows, tail_rows, by = keys, suffixes = c("_head", "_tail"))
paired$window_ms <- paired$rt_ms_head + paired$rt_ms_tail
write.csv(paired, "data/processed/paired_trials.csv", row.names = FALSE)
