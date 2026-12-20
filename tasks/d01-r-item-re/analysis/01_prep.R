d <- read.csv("data/raw/targets.csv")
d <- subset(d, usable == 1 & time_ms >= 100 & time_ms <= 1500)
d$log_rt <- log(d$time_ms)
d$surprisal_c <- d$bits - 6
d$kanji_share_c <- d$kanji / d$chars - 0.55
d$length_c <- d$chars - 3
write.csv(d, "data/processed/targets.csv", row.names = FALSE)
