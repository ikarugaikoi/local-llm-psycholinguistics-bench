source("analysis/panel_writer.R")
t <- read.csv("results/current_terms.csv")
b <- setNames(t$estimate, t$term)
grid <- data.frame(bits = 3:9, space = "compact")
grid$fitted_ms <- exp(b["(Intercept)"] + b["surprisal"] * (grid$bits - 6))
write_panel(grid, "compact-reference", "Reference curve for compact passages",
            "Lexical scores, four-character target, population fit.")
