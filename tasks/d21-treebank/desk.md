# 依存距離／12月便
集計の入口はルートから `python3 distance.py`。release/files.txt は今回採用したファイルの台帳（プロジェクト相対パスを1行に1つ）。旧版は core の2冊だけ。今回受け取った field-notes と field-notes_b は両方とも新規。raw は受領時の原本で、訂正依頼は別便。

前回の集計単位は basic word ID。述語への距離も他の枝と同じく |ID − HEAD|（単位は語）。root と punct の枝は分母・分子から外すが、句読点を消して振り直すわけではない。ラベルのコロン以下も残す。全冊の枝をプールして tables/distance.tsv に件数と平均を小数6桁で渡した。

樹形を見るときはコメントと表層の範囲行を飛ばす。HEAD がその文にない場合は bad_head、親をたどって同じ語に戻ったら cycle。どちらも枝単位で救わず文ごと保留。tables/quarantine.tsv が校正担当への差し戻し表で、原本の相対パス・sent_id・理由を一文一行で渡している。
