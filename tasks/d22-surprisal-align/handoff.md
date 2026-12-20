# SPR と LM をつなぐメモ
パイロットの辞書は derived/bunsetsu.tsv。解析班はこの列名のまま item, layout, region で reading/times.tsv に many-to-one の左結合をかける。タイムは参加者によって行が欠けるので、辞書の親は刺激台帳の方。文節番号は表示ごとに1から。surface は印刷通り。

前回の再作成コマンドはルートで `python3 align.py`。今回の tokenizer は文節をまたぐし、先頭空白を含む piece も返す。新しい2版は lm/ にまとめて届いた。台帳の開始・終了は表示文字列をそのまま数えた Python の文字位置（半開区間）、LM は同じ文字列の UTF-8 バイト位置。piece のラベルはビューア表示用で、バイトフォールバックの途中は1文字として表示できないこともある。
