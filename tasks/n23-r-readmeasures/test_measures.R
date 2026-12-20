source("measures.R")
plan <- data.frame(subject = "A", trial = "海", n_region = 3L)
events <- data.frame(subject = "A", trial = "海", kind = "fix", region = c(1, 1, 2, 3),
                     start = c(0, 12, 32, 55), end = c(10, 32, 52, 60))
want <- data.frame(subject = rep("A", 3), trial = rep("海", 3), region = 1:3,
                   first_fix = c(10, 20, 5), gaze = c(30, 20, 5),
                   go_past = c(30, 20, NA), total = c(30, 20, 5),
                   reg_out = c(0, 0, NA), skipped = c(0, 0, 0))
tryCatch({
  got <- reading_measures(plan, events)
  stopifnot(is.data.frame(got), identical(names(got), names(want)),
            isTRUE(all.equal(got, want, check.attributes = FALSE)))
}, error = function(e) {
  cat("FAIL forward sweep:", conditionMessage(e), "\n")
  quit(status = 1)
})
cat("ALL PASS\n")
