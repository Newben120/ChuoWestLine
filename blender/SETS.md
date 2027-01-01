# 駅・橋・線路際の物の作り方 (Blender)

駅、橋、擁壁などは「セット」として作る。1つの場所に1つだけある物。何度も並べる物 (柱、信号機、標識) は「部品」(`blender/parts/`) にして、置き方は JavaScript 側に持つ。

## 流れ
```
P=<bpyの入った python>
$P blender/build_sets.py <名前>            # blender/sets/<名前>.py の build() → build/sets/<名前>.glb
$P blender/look_set.py <名前> out.png --s=4395 --off=22 --up=-7 --to=4425,0,-1 --samples=12 --ground=-11    # 確認用の絵 (数秒)
node tools/pack_sets.mjs <名前>            # 圧縮して public/sets/ へ
```
ページでの確認 (仮の橋や仮のホームを消すには `data/structures.json` に範囲を書く):
```
npx vite build --outDir build/dist-<名前> && npx vite preview --outDir build/dist-<名前> --port 41xx &
PORT=41xx node tools/check/shot.cjs '[{"out":"/絶対パス/a.png","q":"t=13:27:45&eye=4395,24,-3&to=4425,0,-1&fov=50"}]'
```
`eye` と `to` は「down に沿った距離, 左へ何m, レール面から何m」。`at=千種&platform=1-2&s=870&yaw=1.2&t=13:24:50` でホームに立つ。`train=143M&view=cab` で前面展望。1枚10〜60秒。1回に2〜4枚を並行して撮る。

## 座標
- 長さはメートル。`s` = 線路 `down` に沿った距離 (中津川方が正)、`off` = 左が正、`up` = レール面から。
- `st.point(s, off, up, track='down')` → セットの中の点。`st.frame(...)` → x=左, y=上, z=前 の行列。部品を `matrix=` に渡して置く。
- 線路は曲がっている。長い物は `st.sweep(level, a, b, 断面, 材料)` で線路に沿わせる。断面は `[(off, up), ...]` か、s を受けて返す関数。
- レール、枕木、バラスト、分岐器、架線と架線柱、列車、地面はすでに別にある。作らない。
- ホームの縁の位置: 軌道中心から 1.56 m、高さ 1.1 m (`src/line/structures.js` の `edge()`)。人が歩ける所は `section.json` の `use` とこの縁で決まるので、ずらすときは両方を合わせる。

- 架線柱と門形の位置: `node tools/poles.mjs <s0> <s1>`。屋根や階段と重ならないようにする (重なるときは、写真でどうなっているかを確かめ、直すべき方を報告する)。架線の下端はレール面から 5.0 m、ちょう架線は 6.0 m、梁は 6.75〜7.6 m。
- 駅のセットは `data/structures.json` に `"station": "千種"` と書くと、その駅の仮のホームが消える。ホームの範囲と人が歩ける所は `data/section.json` の `body` (全体)、`use` (列車が止まる長さ)、`width` または `widths` (`[[s, 幅], ...]`)、`roof`。

## 3つの段階 (必ず全部作る)
| level | 見える距離 | 作る物 | 1セル (50 m) の三角形の目安 |
|---|---|---|---|
| 0 | 45 m以内 | 触れる距離で見える物すべて | 25,000 まで |
| 1 | 250 m以内 | 形と色。ねじ、細い線、裏側はなし | 5,000 まで |
| 2 | それより遠く | 輪郭だけ | 400 まで |

段階どうしで物は共有しない (level 1 は level 1 だけで全体になる)。セルは自動で分かれるので、`st.part(level, s)` で s に合ったセルに入れる。大きい物を1つのセルに全部入れない。

## 材料
- `lib/kit.py` の `MATS` から選ぶ。足りなければ足す (名前: 線形RGB, 金属, 粗さ)。色は写真で測り、日なたの明るさに直す。
- 色と濃淡は頂点に入る (`shade=` は数値か、点を受けて明るさ/RGBを返す関数)。汚れのむらは表示側で付くので、描かなくてよい。
- 看板、駅名標、時刻表などの絵は `lib/atlas.py` の `Atlas` に PIL で描き、`p.sheet(四隅, 'picture', atlas.rects['名前'])` で貼る。`atlas.pack()` してから使い、`st.save(atlas)` に渡す。写真は貼らない。商品名やロゴの入る広告は架空の物にする。
- 光る物は `glow_*`、ガラスは `glass`。
- `st.save(ao=1.6)` で隅と軒下を暗くする (焼き込み)。必ず使う。

## 決まり
- 根拠は写真と資料。推定で作った所はコメントではなくノート (担当の notes) の「推定で作った所」に書く。
- ホームと車内と前面展望から見えない所は作らない。
- 手本: `blender/sets/yada.py` (矢田川橋梁)。高架は `viaduct_kit.py` (壁、床、柱、桁、使わない床)。
- 線路を離れて進む道や線は、`data/structures.json` の `course` を自分の「線路」にしてセットを作る (`meinikan.py`、`overpasses.py`、`ozone_viaduct.py`)。遠い端の level 0/1 は省く。
- 3 km より遠くから見える物は `st.save(levels=(45, 250, 見える距離))` とし、level 2 だけを作る (`landmarks.py` の `dome`、`skyline`)。

## 駅の道具 (`blender/sets/_station.py`)
- `Station(名前, 駅名, s0, s1, 番線, runs=)` を作り、`S.platform('1-2')` でホームの縁を得る。`S.floor`、`S.canopy`、`S.pit` (下りる階段)、`S.climb` と `S.housing` (上る階段と囲い)、`S.lift`、`S.board`、`S.name_hang`、`S.bench`、`S.machine`、`S.doors` (乗車位置) などを並べ、最後に `S.save()`。
- 絵は `_station_art.py` (駅名標、案内、時刻表、広告、自動販売機)。
- 床や壁のくり返し模様は材料 `floor` で、頂点の色に種類を入れて `src/line/floor.js` が描く (0 床、1 使わない端、2 石積み、3 コンクリート、4・5 点字ブロック、6 踏面、7 タイル (8はレンガ)、8・9 スレート)。
- 地面より下りる穴は `S.pit` が返す範囲を `S.floor(holes=…)` に渡す。画面側は `src/line/pits.js` が地面を抜く。
- `S.block(s0, s1, off0, off1)` に書いた所は人が通れない。作ったら `node tools/check_walk.mjs` を走らせる。
- 手本: `kozoji.py`、`chikusa.py`。
