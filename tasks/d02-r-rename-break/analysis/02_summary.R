d <- read.csv("data/processed/window.csv")
stats <- function(x) c(n_region = length(x), mean_ms = mean(x), median_ms = median(x))
a <- aggregate(d$dwell_ms, d[c("frame", "position")], stats)
out <- data.frame(a[c("frame", "position")], a$x, check.names = FALSE)
write.csv(out, "results/window_profile.csv", row.names = FALSE)
b <- aggregate(d$passage, d[c("reader", "frame")], function(x) length(unique(x)))
names(b)[3] <- "n_passage"
write.csv(b, "results/reader_coverage.csv", row.names = FALSE)
