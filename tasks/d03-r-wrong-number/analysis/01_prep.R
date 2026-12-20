x <- read.csv("data/raw/regions.csv")
journal <- read.csv("data/raw/decisions.csv")
trial_key <- function(d) paste(d$reader, d$visit, d$trial, sep = "/")
drops <- subset(journal, decision == "exclude")
x <- x[!trial_key(x) %in% trial_key(drops) & !is.na(x$rt_ms), ]
write.csv(x, "data/processed/eligible_regions.csv", row.names = FALSE)
