d <- subset(read.csv("data/raw/pacing.csv"), valid == 1)
d$surprisal <- d$lex_bits - 6
d$length_c <- d$chars - 4
d$log_rt <- log(d$rt_ms)
write.csv(d, "data/processed/critical.csv", row.names = FALSE)
