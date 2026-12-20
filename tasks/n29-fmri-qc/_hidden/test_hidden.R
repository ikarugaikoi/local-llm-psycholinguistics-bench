source("qc.R")

columns <- strsplit("subject session task run n_vol n_vox mean_fd mean_std_dvars censor n_keep run_exclude subject_exclude", " ")[[1]]
motions <- c("trans_x", "trans_y", "trans_z", "rot_x", "rot_y", "rot_z")
conf_suffix <- "_desc-confounds_timeseries.tsv"
bold_suffix <- "_space-MNI152NLin2009cAsym_desc-preproc_bold.tsv"

# Scalar oracle over the in-memory acquisition manifest, independent of discovery.
expected_run <- function(s, e, task, r, m, v) {
  n <- nrow(m)
  fd <- dv <- numeric(n)
  sdv <- vapply(seq_len(ncol(v)), function(k) {
    signal <- v[, k]
    if (!all(is.finite(signal))) return(0)
    sqrt(sum((signal - mean(signal))^2)/(n-1))
  }, numeric(1))
  for (i in 2:n) {
    step <- abs(m[i, ] - m[i-1, ])
    fd[i] <- sum(step * c(1, 1, 1, 50, 50, 50))
    if (any(sdv > 0)) {
      normalized <- (v[i, ] - v[i-1, ])[sdv > 0]/sdv[sdv > 0]
      dv[i] <- sqrt(sum(normalized^2)/length(normalized))
    }
  }
  bad <- (fd > .5 | dv > 1.5)
  mask <- vapply(seq_len(n), function(i) any(bad[max(1,i-2):min(n,i+1)]), logical(1))
  keep <- n - sum(mask)
  data.frame(subject = s, session = e, task = task, run = as.integer(r), n_vol = n, n_vox = sum(sdv > 0),
             mean_fd = sum(fd)/(n-1), mean_std_dvars = sum(dv)/(n-1),
             censor = paste(as.integer(mask), collapse = ""), n_keep = keep,
             run_exclude = as.integer(keep <= 4 || keep/n < .6), subject_exclude = 0L)
}

run_suite <- function() {
  tree <- tempfile("hidden-qc-", tmpdir = ".")
  derivatives <- file.path(tree, "derivatives", "fmriprep")
  dir.create(derivatives, recursive = TRUE)
  on.exit(unlink(tree, recursive = TRUE))
  out <- file.path(tree, "reports.csv")
  failures <- character()
  check <- function(label, predicate) {
    if (!isTRUE(predicate)) failures <<- unique(c(failures, label))
  }
  dump <- function(path, d, na = "NA") {
    dir.create(dirname(path), recursive = TRUE, showWarnings = FALSE)
    write.table(d, path, sep = "\t", quote = FALSE, row.names = FALSE, na = na)
  }
  read_output <- function() read.csv(out, colClasses = "character", check.names = FALSE,
                                     na.strings = character())
  summarize_qc(tree, out)
  empty <- read_output()
  check("empty tree header", identical(names(empty), columns) && nrow(empty) == 0)
  manifest <- list()
  add <- function(s, e, task, r, n, m = matrix(0, n, 6), v = cbind(seq_len(n), 1),
                  stored_radius = 50, stored_voxels = v) {
    entities <- c(paste0("sub-", s), if (nzchar(e)) paste0("ses-", e))
    stem <- paste(c(entities, paste0("task-", task), paste0("run-", r)), collapse = "_")
    prefix <- do.call(file.path, as.list(c(derivatives, entities, "func", stem)))
    conf <- as.data.frame(m[, c(6, 4, 2, 1, 3, 5)])
    names(conf) <- motions[c(6, 4, 2, 1, 3, 5)]
    delta <- diff(m)
    conf$framewise_displacement <- c(NA, abs(delta) %*% c(1, 1, 1, rep(stored_radius, 3)))
    for (k in seq_along(motions)) {
      conf[[paste0(motions[k], "_derivative1")]] <- c(NA, delta[, k])
    }
    ok <- apply(stored_voxels, 2, function(x) all(is.finite(x)) && sd(x) > 0)
    conf$dvars <- conf$std_dvars <- c(NA, numeric(n-1))
    if (any(ok)) {
      signals <- stored_voxels[, ok, drop = FALSE]
      steps <- diff(signals)
      conf$dvars[-1] <- sqrt(rowMeans(steps^2))
      conf$std_dvars[-1] <- sqrt(rowMeans(sweep(steps, 2, apply(signals, 2, sd), "/")^2))
    }
    dump(paste0(prefix, conf_suffix), conf, na = "n/a")
    writeLines('{"framewise_displacement": {"Units": "mm"}}',
               paste0(prefix, "_desc-confounds_timeseries.json"))
    writeLines('{"RepetitionTime": 1.5}', sub("\\.tsv$", ".json", paste0(prefix, bold_suffix)))
    voxel_table <- as.data.frame(v)
    for (k in seq_along(voxel_table)) {
      missing <- is.nan(voxel_table[[k]])
      if (any(missing)) voxel_table[[k]][missing] <- "NaN"
    }
    dump(paste0(prefix, bold_suffix), voxel_table)
    manifest[[length(manifest)+1]] <<- expected_run(s, e, task, r, m, v)
  }

  # Exactly 14 qualifying volumes distributed across sessions/tasks.
  add("s2", "b", "read", "10", 7)
  add("s2", "a", "rest", "001", 7)
  add("01", "02", "reading", "000007", 7)
  add("01", "", "reading", "7", 7)
  # Two clean runs, but only thirteen volumes survive.
  add("s1", "", "read", "010", 6)
  add("s1", "", "read", "2", 7)
  # The excluded run must not vote in either participant-level threshold.
  add("s3", "a", "read", "1", 13)
  add("s3", "a", "read", "2", 4)
  # Exact FD and censor-fraction boundaries.
  m <- matrix(0, 10, 6)
  m[2:10, 1] <- -.5
  m[6:10, 3] <- 1
  add("border", "", "read", "01", 10, m)
  add("border", "", "read", "9", 9, m[1:9, ])
  add("exact", "", "read", "1", 5, v = matrix(c(-3,-1,2,1,1), 5, 1))
  m <- matrix(0, 8, 6)
  m[7:8, 1] <- .6
  add("exact", "", "read", "2", 8, m)
  # Two endpoint motion seeds; one mixed-axis rotation exceeds .5 mm at 50 mm.
  m <- matrix(0, 14, 6)
  m[2:14, 4:6] <- rep(c(-.0035,.0035,-.0035), each = 13)
  m[14, 1:3] <- c(.19,-.19,.19)
  add("edge", "b", "read", "1", 14, m)
  # All voxels unusable, n=2, then a single retained nonconstant signal.
  add("short", "", "read", "1", 2, v = cbind(c(1, NA), c(2, Inf), c(3,3)))
  add("short", "", "read", "2", 2, v = matrix(c(0,1), 2, 1))
  # Each scale differs by orders of magnitude. One channel has a distant nonfinite sample.
  delta <- c(0, 0, 1, 1, 0, 0, 4, -4, 0, 0, 0, 0)
  v <- cbind(1000*(1:12), delta, replace(delta, 12, NaN), rep(55,12))
  add("word", "", "read", "1", 12, v = v)

  # Only the recomputed 50 mm FD crosses 0.5 mm on this run.
  m <- matrix(0, 9, 6)
  m[4:9, 5] <- .011
  add("radius", "", "read", "01", 9, m, stored_radius = 40)
  # The stored DVARS samples a smooth voxel; the export also has a spike voxel.
  v <- cbind(1:9, c(1, 2, 3, 9, 4, 5, 6, 7, 8))
  add("mask", "", "read", "01", 9, v = v, stored_voxels = v[, 1, drop = FALSE])

  set.seed(2937)
  for (i in 1:36) {
    n <- sample(10:35, 1)
    m <- apply(matrix(rnorm(n*6, 0, .022), n, 6), 2, cumsum)
    if (i %% 3 == 0) m[sample(2:n, 1), sample(1:6, 1)] <- -2
    m[, 4:6] <- m[, 4:6] * pi/180
    v <- cbind(cumsum(rnorm(n, 0, .01)), rnorm(n, 20, 4), seq_len(n)^2, rep(2,n))
    if (i %% 4 == 0) v[n, 2] <- -Inf
    add(paste0("r", i %% 5), c("", "s1", "s2")[1+i %% 3], c("a","read")[1+i %% 2],
        sprintf("%03d", i), n, m, v)
  }
  # Similar filenames in unrelated folders and incomplete acquisitions.
  stems <- c("archive/sub-x/func/sub-x_task-a_run-1", "sub-x/sub-x_task-a_run-1",
             "sub-x/func/sub-y_task-a_run-1", "sub-x/ses-a/func/sub-x_ses-b_task-a_run-1",
             "sub-x/func/sub-x_ses-a_task-a_run-1", "sub-x/func/cache/sub-x_task-a_run-1",
             "sub-x/func/sub-x_task-a_echo-1_run-1", "sub-x/func/sub-x_task-a_run-000",
             "sub-x/func/sub-x_task-A_run-1", "sub-x/func/sub-x_task-a_run-1000000")
  junk <- data.frame(unused = 1)
  for (stem in c(stems, "sub-x/figures/sub-x_task-a_run-1", "sub-x/log/sub-x_task-a_run-1"))
    for (suffix in c(conf_suffix, bold_suffix))
      dump(file.path(derivatives, paste0(stem, suffix)), junk)
  distractor <- file.path(derivatives, "sub-x", "func", "sub-x_task-a_run-01")
  for (suffix in c(conf_suffix, "_space-T1w_desc-preproc_bold.tsv",
                   "_space-MNI152NLin2009cAsym_desc-denoised_bold.tsv"))
    dump(paste0(distractor, suffix), junk)
  writeLines("{}", paste0(distractor, "_desc-confounds_timeseries.json"))
  mask_file <- gzfile(paste0(distractor, "_space-MNI152NLin2009cAsym_desc-brain_mask.nii.gz"), "wb")
  writeBin(raw(352), mask_file)
  close(mask_file)
  # Neither the alternate padding nor an extra space entity completes a pair.
  dump(paste0(sub("01$", "1", distractor), bold_suffix), junk)
  dump(paste0(sub("01$", "1", distractor), "_space-MNI152NLin2009cAsym", conf_suffix), junk)
  writeLines("<html></html>", file.path(derivatives, "sub-x.html"))
  for (base in c(tree, file.path(tree, "derivatives", "other")))
    for (suffix in c(conf_suffix, bold_suffix))
      dump(file.path(base, "sub-x", "func", paste0("sub-x_task-a_run-01", suffix)), junk)
  # Alternative space alongside a complete target-space run.
  dump(file.path(derivatives, "sub-radius", "func",
                 "sub-radius_task-read_run-01_space-T1w_desc-preproc_bold.tsv"), junk)

  summarize_qc(tree, out)
  d <- read_output()
  want <- do.call(rbind, manifest)
  for (s in unique(want$subject)) {
    retained <- subset(want, subject == s & run_exclude == 0L)
    want$subject_exclude[want$subject == s] <- as.integer(nrow(retained) < 2 || sum(retained$n_keep) < 14)
  }
  want <- want[with(want, order(subject, session, task, run, method = "radix")), ]
  check("column schema", identical(names(d), columns))
  check("paired-run discovery", nrow(d) == nrow(want))
  for (key in c("subject","session","task","run"))
    check("entity parsing and row order", identical(d[[key]], as.character(want[[key]])))
  for (key in c("n_vol","n_vox","n_keep","censor","run_exclude","subject_exclude"))
    check(key, identical(d[[key]], as.character(want[[key]])))
  for (key in c("mean_fd","mean_std_dvars")) {
    a <- as.numeric(d[[key]])
    b <- want[[key]]
    check(key, length(a) == length(b) && all(abs(a - b) <= 1e-8*pmax(1,abs(b))))
  }
  for (s in c("radius", "mask")) {
    key <- if (s == "radius") "mean_fd" else "mean_std_dvars"
    label <- if (s == "radius") "50 mm FD (stored radius 40 mm)" else "DVARS on exported voxels"
    actual <- d[d$subject == s, ]
    expected <- want[want$subject == s, ]
    check(label, nrow(actual) == 1 && abs(as.numeric(actual[[key]]) - expected[[key]]) <= 1e-8 &&
            actual$censor == expected$censor)
  }
  if (length(failures)) stop("FAIL ", paste(failures, collapse = ", "), call. = FALSE)
  cat(nrow(want), "paired runs, distractor files and empty tree checked\nALL PASS\n")
}
run_suite()
