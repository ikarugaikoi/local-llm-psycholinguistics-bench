# 句法窗口合并版 · 校样交接
表 3 来自 analysis/01_prep.R → 02_trials.R → 03_table3.R，脚本都在根目录下执行。校样从 results/table3.csv 取数。表注的 N 是有 head 和 tail 两个有效读时的 trial 数，pooled 合并两种构式。lead 缺测不妨碍入表。两次访问的 trial 都从 1 重新编号。

data/raw/decisions.csv 是双机汇出的复核流水，导出行序无意义。每个 reader、visit、trial 按数值最大的 revision 作最终决定；未被登记的试次照常进入分析。会后有一批被暂时剔除的记录完成复核。results/table2_inventory.csv 是刺激组交来的定稿。
