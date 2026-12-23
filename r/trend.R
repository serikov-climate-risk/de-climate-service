# Theil-Sen slope and Mann-Kendall test for every federal state, in base R and independent of the Python code.
# Usage: Rscript r/trend.R INDICATOR    reads results/states_INDICATOR.csv, writes results/trend_r_INDICATOR.csv
indicator <- commandArgs(trailingOnly = TRUE)[1]
d <- read.csv(sprintf("results/states_%s.csv", indicator), check.names = FALSE, encoding = "UTF-8")
year <- d$year
one <- function(y) {
  slopes <- outer(seq_along(y), seq_along(y), function(i, j) ifelse(i < j, (y[j] - y[i]) / (year[j] - year[i]), NA))
  s <- 0
  for (i in seq_len(length(y) - 1)) s <- s + sum(sign(y[(i + 1):length(y)] - y[i]))
  n <- length(y); ties <- table(y)
  v <- (n * (n - 1) * (2 * n + 5) - sum(ties * (ties - 1) * (2 * ties + 5))) / 18
  z <- if (s == 0) 0 else (s - sign(s)) / sqrt(v)
  c(slope_per_decade = 10 * median(slopes, na.rm = TRUE), z = z, p = 2 * pnorm(-abs(z)))
}
r <- t(sapply(d[-1], one))
out <- data.frame(state = rownames(r), apply(r, 2, function(x) sprintf("%.12g", x)))
write.csv(out, sprintf("results/trend_r_%s.csv", indicator), row.names = FALSE, quote = 1, fileEncoding = "UTF-8")
