source("measures.R")
metrics <- c("first_fix", "gaze", "go_past", "total", "reg_out", "skipped")

# Chronological scorer: keep only the current furthest entry's open timers.
oracle <- function(plan, events) {
  skeleton <- plan[rep(seq_len(nrow(plan)), plan$n_region), c("subject", "trial"), drop=FALSE]
  skeleton$region <- as.integer(unlist(lapply(plan$n_region, seq_len)))
  for (m in metrics) skeleton[[m]] <- rep(NA_real_, nrow(skeleton))
  skeleton$total <- numeric(nrow(skeleton))
  offset <- 0L
  for (i in seq_len(nrow(plan))) {
    take <- which(events$subject == plan$subject[i] & events$trial == plan$trial[i])
    ix <- take[order(events$start[take])]
    high <- 0L
    path <- 0
    open <- FALSE
    known <- TRUE
    for (j in ix) {
      kind <- events$kind[j]
      if (kind == "blink") next
      if (kind == "loss") {
        if (known && open) skeleton$gaze[offset + high] <- NA_real_
        known <- FALSE
        next
      }
      r <- events$region[j]
      d <- as.double(events$end[j]) - as.double(events$start[j])
      k <- offset + r
      skeleton$total[k] <- skeleton$total[k] + d
      if (!known) next
      if (open && r != high) {
        skeleton$reg_out[offset + high] <- as.integer(r < high)
        open <- FALSE
      }
      if (r > high) {
        if (high > 0) skeleton$go_past[offset + high] <- path
        if (r > high+1L) skeleton$skipped[offset + seq.int(high+1L, r-1L)] <- 1
        high <- r
        path <- 0
        open <- TRUE
        skeleton$skipped[k] <- 0
        skeleton$first_fix[k] <- d
        skeleton$gaze[k] <- 0
      }
      path <- path + d
      if (open) skeleton$gaze[k] <- skeleton$gaze[k] + d
    }
    offset <- offset + plan$n_region[i]
  }
  skeleton
}

same <- function(got, want) {
  stopifnot(is.data.frame(got), identical(names(got), names(want)), nrow(got) == nrow(want))
  for (m in c("subject", "trial")) stopifnot(identical(got[[m]], want[[m]]))
  for (m in c("region", metrics)) {
    x <- got[[m]]
    y <- want[[m]]
    if (!is.numeric(x) || any(is.nan(x)) || !identical(is.na(x), is.na(y)) ||
        !all(x[!is.na(y)] == y[!is.na(y)])) stop(paste("wrong", m))
  }
}

report <- function(positions, durations, kind, subject="A", trial="a") {
  # Insert variable inter-event gaps including zero-length gaps.
  n <- length(kind)
  start <- cumsum(durations + (seq_len(n) %% 3L)) - durations
  data.frame(subject=rep(subject,n), trial=rep(trial,n), kind=kind, region=positions,
             start=start, end=start+durations)
}
plan <- data.frame(subject="A", trial="a", n_region=5L)
empty <- report(integer(), numeric(), character())

regressions <- function() {
  e <- report(c(1,3,NA,3,1,2,3,2,4), c(50,20,500,30,40,10,25,35,80),
              c("fix","fix","blink",rep("fix",6)))
  w <- data.frame(subject=rep("A",5), trial=rep("a",5), region=1:5,
                  first_fix=c(50,NA,20,80,NA), gaze=c(50,NA,50,80,NA),
                  go_past=c(50,NA,160,NA,NA), total=c(90,45,75,80,0),
                  reg_out=c(0,NA,1,NA,NA), skipped=c(0,1,0,0,NA))
  same(reading_measures(plan,e[nrow(e):1,]),w)
}

censoring <- function() {
  for (positions in list(c(2,2,NA,4,2), c(2,1,NA,3), c(NA,3,4), c(5,NA,NA), c(1,3,NA,2))) {
    e <- report(positions, seq_along(positions)*9, ifelse(is.na(positions),"loss","fix"))
    same(reading_measures(plan,e), oracle(plan,e))
  }
}

grouping <- function() {
  p <- data.frame(subject=c("j.1","j","j.1","j"), trial=c("a","1.a","1.a","a"), n_region=2:5)
  a <- report(c(1,2),c(3,4),c("fix","fix"),"j.1","a")
  b <- report(c(2,1),c(8,3),c("fix","fix"),"j","1.a")
  c <- report(NA_real_,5,"blink","j","a")
  e <- rbind(b[2,],a[2,],c,b[1,],a[1,])
  same(reading_measures(p,e), oracle(p,e))
  same(reading_measures(p,empty), oracle(p,empty))
  same(reading_measures(p[FALSE,],empty), oracle(p[FALSE,],empty))
}

reject <- function(p, e) {
  ok <- tryCatch({reading_measures(p,e); FALSE}, error=function(e) TRUE)
  stopifnot(ok)
}
invalid <- function() {
  for (kind in c("blink","fix","loss")) {
    e <- report(c(1, if (kind == "fix") 2 else NA), c(12,3), c("fix",kind))
    e$start[2] <- e$start[1]+2
    e$end[2] <- e$start[2]+3
    reject(plan,e[2:1,])
  }
  reject(plan,report(1,10,"fix","Z"))
  e <- report(c(1,2),c(10,8),c("fix","fix"))
  e$start[2] <- e$end[1]
  same(reading_measures(plan,e),oracle(plan,e))
}

generated <- function() {
  set.seed(128716)
  for (i in seq_len(85)) {
    p <- data.frame(subject=c("S2","S1","S2"),trial=c("木","木","水"),n_region=sample(1:9,3,TRUE))
    tables <- lapply(1:3,function(j) {
      n <- sample.int(38,1)-1L
      kind <- sample(c("fix","blink","loss"),n,TRUE,prob=c(.82,.12,.06))
      pos <- sample.int(p$n_region[j],n,TRUE)
      pos[kind != "fix"] <- NA
      report(pos,sample.int(180,n,TRUE),kind,p$subject[j],p$trial[j])
    })
    e <- do.call(rbind,tables)
    e <- e[sample.int(nrow(e)),,drop=FALSE]
    same(reading_measures(p,e), oracle(p,e))
  }
}

checks <- list("regression-path"=regressions, "loss-censoring"=censoring,
               "trial-identity-and-empty"=grouping, "interval-validation"=invalid,
               "generated-traces"=generated)
failed <- character()
for (name in names(checks)) {
  msg <- tryCatch({checks[[name]](); NULL}, error=function(e) conditionMessage(e))
  if (!is.null(msg)) {
    cat("FAIL", name, substr(msg,1,100), "\n")
    failed <- c(failed, name)
  }
}
if (length(failed)) quit(status=1)
cat("ALL PASS\n")
