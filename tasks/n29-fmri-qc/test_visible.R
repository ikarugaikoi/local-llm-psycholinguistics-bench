source("qc.R")

local({
  tree <- tempfile("qc-demo-", tmpdir = ".")
  func <- file.path(tree, "derivatives", "fmriprep", "sub-a", "func")
  dir.create(func, recursive = TRUE)
  on.exit(unlink(tree, recursive = TRUE))
  for (r in 1:2) {
    prefix <- file.path(func, paste0("sub-a_task-read_run-0", r))
    x <- data.frame(trans_x = numeric(10), trans_y = 0, trans_z = 0,
                    rot_x = 0, rot_y = 0, rot_z = 0)
    if (r == 2) x$trans_x[5:10] <- 1
    x$trans_x_derivative1 <- c(NA, diff(x$trans_x))
    x$framewise_displacement <- abs(x$trans_x_derivative1)
    x$dvars <- c(NA, diff(1:10))
    x$std_dvars <- x$dvars / sd(1:10)
    conf <- paste0(prefix, "_desc-confounds_timeseries")
    bold <- paste0(prefix, "_space-MNI152NLin2009cAsym_desc-preproc_bold")
    write.table(x, paste0(conf, ".tsv"), sep = "\t", na = "n/a", row.names = FALSE, quote = FALSE)
    writeLines('{"framewise_displacement": {"Units": "mm"}}', paste0(conf, ".json"))
    writeLines('{"RepetitionTime": 2}', paste0(bold, ".json"))
    write.table(data.frame(v1 = 1:10, v2 = 7), paste0(bold, ".tsv"),
                sep = "\t", row.names = FALSE, quote = FALSE)
  }
  output <- file.path(tree, "qc.csv")
  summarize_qc(tree, output)
  d <- read.csv(output, colClasses = "character")
  stopifnot("run order" = identical(d$run, c("1", "2")),
            "seed neighbours" = identical(d$censor, c("0000000000", "0001111000")),
            "mean FD" = max(abs(as.numeric(d$mean_fd) - c(0, 1/9))) < 1e-8,
            "standardization" = all(abs(as.numeric(d$mean_std_dvars) - 1/sd(1:10)) < 1e-8),
            "usable voxels" = all(d$n_vox == "1"),
            "40 percent is retained" = all(d$run_exclude == "0"),
            "subject retained" = all(d$subject_exclude == "0"))
})
cat("ALL PASS\n")
