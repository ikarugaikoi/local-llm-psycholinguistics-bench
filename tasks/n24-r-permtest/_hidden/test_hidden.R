source("permtest.R")

# Build a row-by-assignment indicator matrix first. For a given subject,
# the shift/base sample sizes are constant across all its permutations.
oracle <- function(x, endpoints, B, seed) {
  group <- match(x$subject,unique(x$subject))
  blocks <- lapply(seq_along(unique(group)), function(k) which(group == k))
  shift <- x$condition == "shift"
  design <- matrix(shift, nrow=nrow(x), ncol=B+1L)
  set.seed(seed,kind="Mersenne-Twister",normal.kind="Inversion",sample.kind="Rejection")
  for (b in 1:B) {
    for (ix in blocks) {
      design[ix,b+1L] <- shift[ix][sample.int(length(ix),length(ix))]
    }
  }
  res <- data.frame(measure=endpoints, n_subject=0L, estimate=NA_real_, extreme=NA_real_,
                    p=NA_real_, holm=NA_real_, bh=NA_real_)
  for (k in seq_along(endpoints)) {
    effects <- numeric(B+1L)
    y <- x[[endpoints[k]]]
    for (ix in blocks) {
      n1 <- sum(shift[ix])
      n0 <- length(ix)-n1
      if (!n1 || !n0 || anyNA(y[ix])) next
      d <- design[ix,,drop=FALSE]
      # Center each block before summing contrasts.
      effects <- effects + drop(crossprod(y[ix]-y[ix[1]], d/n1 - (!d)/n0))
      res$n_subject[k] <- res$n_subject[k]+1L
    }
    if (res$n_subject[k] == 0) next
    effects <- effects / res$n_subject[k]
    obs <- effects[1L]
    res$estimate[k] <- obs
    res$extreme[k] <- sum(abs(effects[-1L]) >= abs(obs) - 1e-12*max(1,abs(obs)))
    res$p[k] <- (1+res$extreme[k])/(B+1)
  }
  ix <- order(res$p,na.last=NA)
  n <- length(ix)
  if (n) {
    res$holm[ix] <- pmin(1,cummax(res$p[ix]*rev(seq_len(n))))
    res$bh[ix] <- pmin(1,rev(cummin(rev(res$p[ix]*n/seq_len(n)))))
  }
  res
}

same <- function(got,want) {
  stopifnot(is.data.frame(got), identical(names(got),names(want)),
            identical(got$measure,want$measure), nrow(got) == nrow(want))
  for (col in names(want)[-1]) {
    a <- got[[col]]
    b <- want[[col]]
    stopifnot(is.numeric(a), !any(is.nan(a)), identical(is.na(a),is.na(b)))
    if (!all(abs(a[!is.na(b)]-b[!is.na(b)]) <= 1e-10)) stop(paste("wrong",col))
  }
}

fixture <- function() {
  x <- data.frame(subject=c("Z","β","R","Z","β","B","B","B","Z","β","B","C"),
                  condition=c("base","shift","shift","shift","base","base","shift","base",
                              "shift","shift","shift","base"),
                  a=c(1,19,2,7,8,4,8,1,5,14,3,2),
                  b=c(3,4,NA,7,5,5,2,6,NA,6,1,NA))
  x[["a copy"]] <- -2*x$a
  x[["low"]] <- rep(2,nrow(x))
  x
}
check <- function(x,names,B,seed) {
  w <- oracle(x,names,B,seed)
  same(perm_report(x,names,B,seed),w)
  invisible(w)
}
blocks <- function() {
  x <- fixture()
  w <- check(x,c("b","a copy","low","a"),191L,202L)
  stopifnot(all(w$n_subject == c(2,3,3,3)), w$extreme[2] == w$extreme[4],
            w$p[3] == 1, w$p[1] != w$p[2], any(w$holm != w$bh))
  check(x[nrow(x):1,],c("a","b"),17L,0L)
}
family <- function() {
  x <- data.frame(subject=rep("木",12),condition=rep(c("base","shift"),each=6),
                  a=rep(0:1,each=6), miss=NA_real_, tied=rep(1:6,2))
  w <- check(x,c("miss","tied","a"),39L,918L)
  stopifnot(w$extreme[3] == 0, w$p[3] == 1/40, w$holm[3] == 2/40)
}
ties <- function() {
  x <- data.frame(subject="被験者",condition=c("base","shift","shift","base"),
                  tiny=c(0,1,1,0)*1e-13, zero=0, large=c(20,30,-30,-20))
  w <- check(x,c("large","tiny","zero"),31L,17L)
  stopifnot(all(w$p == 1))
  x$tiny <- c(0,1,1-5e-13,0)
  check(x,c("tiny","zero"),1L,42L)
}
rng_contract <- function() {
  x <- fixture()
  set.seed(56L,kind="L'Ecuyer-CMRG",normal.kind="Box-Muller",sample.kind="Rejection")
  original <- .Random.seed
  kinds <- RNGkind()
  w <- oracle(x,"b",17L,23L)
  do.call(RNGkind,as.list(kinds))
  assign(".Random.seed",original,.GlobalEnv)
  one <- perm_report(x,"b",17L,23L)
  stopifnot(identical(.Random.seed,original),identical(RNGkind(),kinds))
  same(one,w)
  rm(".Random.seed",envir=.GlobalEnv)
  two <- perm_report(x,"b",17L,23L)
  stopifnot(!exists(".Random.seed",.GlobalEnv,inherits=FALSE))
  same(two,w)
}
empty <- function() {
  x <- fixture()
  for (subset in list(x[FALSE,],x[x$condition == "base",])) {
    check(subset,c("low","a","b"),5L,6L)
  }
}
generated <- function() {
  for (i in seq_len(56)) {
    set.seed(8913+i)
    n <- sample(9:42,1)
    x <- data.frame(subject=sample(c("c","b","a","d","e"),n,TRUE),
                    condition=sample(c("shift","base"),n,TRUE))
    x$a <- sample(-11:21,n,TRUE)
    x$b <- sample(c(NA,NA,-3:4),n,TRUE)
    x$c <- x$a - .5*x$b
    x$d <- if (i %% 4 == 0) NA_real_ else -x$a
    check(x,c("d","b","c","a"),sample(1:38,1),901L+i)
  }
}

checks <- list("subject-blocks"=blocks,"estimable-family"=family,"inclusive-ties"=ties,
               "rng-replay"=rng_contract,"empty-cohorts"=empty,"generated-panels"=generated)
failed <- character()
for (name in names(checks)) {
  msg <- tryCatch({checks[[name]](); NULL}, error=function(e) conditionMessage(e))
  if (!is.null(msg)) {
    cat("FAIL",name,substr(msg,1,110),"\n")
    failed <- c(failed,name)
  }
}
if (length(failed)) quit(status=1)
cat("ALL PASS\n")
