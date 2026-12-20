# 目标文节的时长模型
从根目录依次运行 analysis/01_prep.R 和 analysis/02_models.R。每行是一个读者在一种上下文下读到的目标文节。item 是刺激编号，surface 相同的刺激也可能来自不同句子。

汇报固定效应时沿用 log 毫秒、原有中心点和 Satterthwaite 双侧检验（α = .05）。课题组例会固定看 surprisal 和汉字比例两个焦点效应；字数是调整项。每次替换模型都要同时更新系数表和方差分解。processed 是已锁定的分析样本。
