source("permtest.R")
x <- data.frame(subject=rep("S1",4), condition=c("base","shift","shift","base"),
                gaze=c(10,14,14,10), letter=rep(2,4))
tryCatch({
  set.seed(27, kind="Mersenne-Twister", normal.kind="Inversion", sample.kind="Rejection")
  b <- sum(replicate(9, {
    labels <- x$condition[sample.int(4,4,replace=FALSE)]
    abs(mean(x$gaze[labels == "shift"]) - mean(x$gaze[labels == "base"])) == 4
  }))
  p <- (b+1)/10
  got <- perm_report(x,c("gaze","letter"),9L,27L)
  want <- data.frame(measure=c("gaze","letter"),n_subject=c(1,1),estimate=c(4,0),
                     extreme=c(b,9),p=c(p,1),holm=c(min(1,2*p),1),bh=c(min(1,2*p),1))
  stopifnot(is.data.frame(got), identical(names(got),names(want)),
            isTRUE(all.equal(got,want,check.attributes=FALSE)))
}, error=function(e) {
  cat("FAIL paired contrasts:", conditionMessage(e), "\n")
  quit(status=1)
})
cat("ALL PASS\n")
