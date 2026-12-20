d <- read.csv("data/raw/region-export.csv", check.names = FALSE)
d <- subset(d, kept == 1)
# The slide shows only the target and its immediate neighbours.
rel <- d[["target_relative"]]
stopifnot(length(rel) == nrow(d))
d$position <- c("lead", "target", "spill")[match(rel, -1:1)]
sample <- d[!is.na(d$position), c("reader", "passage", "frame", "position", "dwell_ms")]
write.csv(sample, "data/processed/window.csv", row.names = FALSE)
