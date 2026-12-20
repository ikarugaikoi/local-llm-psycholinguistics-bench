# 语言网络 · ROI 交接

组表存每个 subject × contrast × ROI 的 COPE（不是 t 值）。本轮冻结 lang-2024.2；2025.1 只是做下轮勾边比较。沿用图谱 regions.tsv 的名字，保留覆盖为零的区域。n_finite 对应真正用于均值的体素，零值照收，空区域的均值写 NA。
上次已发出 sub-01 至 sub-06 的 boundary 和 word-list。group/roi_means.tsv 是组里继续往下用的表；correspondence/ 是寄出的旧版本。
单份导出示例：python3 roi/extract.py sub-02 word-list atlases/lang-2024.2
入组前在 COPE 旁的头信息核对 space 和网格（shape、affine）。这个小脚本按下标取值，不做配准；需要变换的先留给影像组，不在这里重采样。补交对比也要回看先前批次。
