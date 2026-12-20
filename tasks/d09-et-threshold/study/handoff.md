# 交接 · 比喩判断

原始导出和 scripts/preprocess.py 都是共享管线的归档副本，按字节保留。研究自己的参数在 study/settings.json。
从本目录运行 python3 scripts/preprocess.py，会同时重建 derived/ 的两个 TSV。
组会的排除比例只问时长筛选这一步。分子是 short，分母是进入这一步的所有主实验有效 fixation。
先跨被试和条件合计计数，再算百分比，保留两位小数。等于下限的 fixation 留下。
外部发来的质控快照在 correspondence/，下次组会另行核对。
