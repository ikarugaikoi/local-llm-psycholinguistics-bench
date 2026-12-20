# Print desk reads these paired files, including the underlying plotted values.
write_panel <- function(grid, stem, title, caption) {
  pal <- c(compact = "#3b546c", spaced = "#a94c32")
  x <- function(bits) 82 + 67 * (bits - 3)
  y <- function(ms) 265 - (ms - 180) * 0.77
  xml <- function(text) {
    for (a in list(c("&", "&amp;"), c("<", "&lt;"), c(">", "&gt;"))) {
      text <- gsub(a[1], a[2], text, fixed = TRUE)
    }
    text
  }
  label <- function(x, y, text) {
    sprintf('<text x="%s" y="%s">%s</text>', x, y, xml(as.character(text)))
  }
  body <- c('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 650 355">',
            sprintf('<title>%s</title><desc>%s</desc>', xml(title), xml(caption)),
            '<rect width="650" height="355" fill="white"/>',
            '<g font-family="sans-serif" font-size="14" fill="#28343d">',
            label(18, 23, title), label(18, 55, "Fitted RT (ms)"))
  for (tick in seq(200, 400, 50)) {
    body <- c(body, label(44, round(y(tick)+4), tick),
              sprintf('<path d="M 82 %f H 484" stroke="#e4e6e8"/>', y(tick)))
  }
  for (tick in 3:9) body <- c(body, label(x(tick)-4, 284, tick))
  body <- c(body, label(188, 309, "Lexical surprisal (bits)"))
  for (s in names(pal)) {
    a <- grid[grid$space == s, ]
    if (!nrow(a)) next
    a <- a[order(a$bits), ]
    pts <- paste(sprintf("%.3f,%.3f", x(a$bits), y(a$fitted_ms)), collapse = " ")
    body <- c(body, sprintf('<polyline data-series="%s" fill="none" stroke="%s" stroke-width="3" points="%s"/>',
                            s, pal[[s]], pts),
              label(498, round(y(tail(a$fitted_ms, 1))) + if (s == "compact") -5 else 12, s))
  }
  svg <- c(body, label(18, 339, caption), "</g></svg>")
  writeLines(svg, file.path("results/fig", paste0(stem, ".svg")))
  write.csv(grid, file.path("results/fig", paste0(stem, ".csv")), row.names = FALSE)
}
