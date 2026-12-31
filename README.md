# ChuoWestLine

中央西線 (JR東海 中央本線 名古屋方) を、沿線の風景ごと再現する3Dプロジェクト。非公式で、JR東海とは関係ありません。

- 最初の区間: 千種〜高蔵寺 (約17km、7駅)
- 時代: 4・6・8・10両編成が混在していた、2020年3月14日改正ダイヤの頃
- 走らせる車両: [211系5000番台 K20編成](https://github.com/Newben120/211-5000-Tokai)、[383系 A4編成](https://github.com/Newben120/383-Tokai)

現状は `STATUS.json`、仕様は `CONTRACT.md`、資料は `REFERENCES.md`、未確認の点は `KNOWN_ISSUES.md`。

## 動かし方
```
npm install
npm run dev
```
地図データから作り直す時は、Python の numpy、scipy、shapely、networkx、pillow、mapbox-vector-tile を入れて、`tools/fetch.py`、`tools/build_route.py`、`tools/build_terrain.py` の順に実行する。

確認用のページを作る時は、`npm run build` のあと `node tools/pack_preview.mjs` で `build/preview` を作る。
