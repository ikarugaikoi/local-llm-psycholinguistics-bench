# 断句判断 / 交接本

11 月 18 日。合作者直接从 results/ 链接两张表和图注，当前稿对应
freeze/nov18.csv。release/completed.tsv 是全体完成者的交接簿；
两间实验室都已封账，之后只修订反应键，不重新招募或剔除被试。

12 月 3 日。文件交换区的新版本是 incoming/dec03.csv，每次改键也保留一行旧记录。
publish.py 会取同一人同一项目的最高 revision。例行发版先对交接簿核人；
名单不齐时挂起更新，等齐再替换 results/。临时核对可以在 work/ 做。

上次发版命令：python3 analysis/publish.py freeze/nov18.csv
