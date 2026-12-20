# 入库便笺

台帳是 imports.tsv，每个交接文件留一行。added 的 canonical_id 是新入库号；duplicate 的 canonical_id 指向已在主表里的被试。input_rows 是文件里的数据行数。
主表统一用 ET- 加三位流水号，按被试、block、trial、fix_no 数值顺序存。数字字段写十进制整数，region 是标注员的原文（包括半角片假名和标点）。
不同机器的“参加者”前缀和补零方式不同，保留号码。转存会打乱行序，有时候还会改掉标签；认重时核对整次记录的 trial、注视序号、时间、区域和 block，刺激顺序本身不够。
过去的行都要保留。arrivals/ 和 archive/ 是签收原件。
