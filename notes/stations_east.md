# 春日井・神領 (車両区を含む)・高蔵寺

調べた日: 2026-12-31。基準は2020年3月。s は下り線に沿った距離 (m)、横は下り線の中心から左 (北) が正 (m)。

**数字の作り方と確度**
- 「航空」= 地理院の2020年航空写真を `strip.py` で切り出して読んだ値。±1〜2 m。屋根と柵と線路は直接見えるので「確認済み」とする。
- 「写真測」= 焦点距離が分かる写真 (撮影者 Mister0124、35mm換算24mm) から、点字ブロック (0.40 m幅、点の間隔60 mm) と目の高さ1.6 mを物差しにして出した値。±10%。確度は「推定」。
- 写真の番号 [ ] は末尾の一覧のもの。`photos/stations_east/` の同名のファイル。

---

## 1. 3駅に共通の様式

### 1.1 ホームの床と縁 (3駅とも同じ組み立て)
線路側から順に:

| 帯 | 幅 | 形と色 | 確度 |
|---|---|---|---|
| 縁の板 (コンクリート) | 0.80〜0.83 m | 明るい灰色の板を、線路方向0.60 mごとに継ぎ目を入れて並べる。線路側0.20〜0.25 mに斜めの縞鋼板状の滑り止め (短い線が千鳥)。残りは平ら | 写真測 [kozoji_p3_202301][kasugai_platform_202301][kozoji_aikan_202308] |
| 点字ブロック (内方線つき) | 0.40 m | 黄土がかった黄 (使われた色。目安 #D9A63C、日なたの新しい所は #E8C65A)。1枚0.30 m (線路方向)。点は5列、ホームの内側に棒1本 | 写真で確認。2020年、2023年 |
| 細い目地 | 0.03〜0.05 m | 白〜灰のモルタル | 同上 |
| ホームの中 | 残り全部 | 濃い灰のアスファルト (目安 #55555A)。新しく舗装した所は黒め、古い所は骨材が見える明るい灰 #8A8782。四角い補修跡が多い | 同上 |

- 営業に使わない端 (柵の外、または列車が止まらない所) は点字ブロックがなく、**白い帯 0.30 m** (縁から0.84 mの所。コンクリート板を白く塗ったもの) になる。その内側に0.07 mの白い細線。神領の西側 [jinryo_platform_202301][s_jinryo-3][s_jinryo-4]、高蔵寺の東西の端はアスファルトに白線だけ [b_kozoji-16]。
- 点字ブロックの帯の終わりは、ホームを横切る点字ブロック1列 (黄) で閉じる [a_jinryo-3][s_jinryo-1]。
- 乗車位置: 縁の板の上、点字ブロックのすぐ線路側に、白い丸 (直径約0.2 m、黒い数字)。ドア番号1〜。その内側のアスファルトに、線路と直角の白線2本 (長さ約2.0 m、間隔約1.3 m、幅約5 cm)。高蔵寺だけは整列用に「く」の字に折れた白線 [kozoji_p12_202301][kozoji_2016]。
- 高さ: 縁の高さは3駅とも一定。段差は見えない。`section.json` の1.1 mを直す材料は見つからなかった (未確認)。

### 1.2 駅名標 (JR東海の様式)
**自立式** (正面の写真 [a_jinryo-2][a_kasugai-2][a_kozoji-2] から比を実測):
- 板は横:縦 = 2.55:1。板の大きさは約1.65×0.65〜0.70 m、上端はホームから約1.9 m、下端は約1.25 m (写真測、推定)。
- 柱は板の左右に1本ずつ。こげ茶 (ほぼ黒に見える、#3A2A26)。角形で幅約0.08〜0.1 m。板の上端と柱の上端はそろう。
- 地は白。橙の帯 (#F07A28 前後) は、板の上から60〜74%の高さで、板の幅いっぱい。
- 帯の上: 左上にJRマーク (橙、下に小さく「JR東海」)、中央に大きいひらがな (高さは板の29%、中心は上から25%)、その下に漢字 (高さ13%、中心49%、字間を広く取る)。
- 帯の中: 白抜きのローマ字 (先頭だけ大文字、長音に横棒)。
- 帯の下: 左右に隣の駅 (ひらがな、その下にローマ字)、中央に (愛知県春日井市)。
- 駅番号 (2018年3月ごろから): 右上、板の幅の87〜98.6%、高さの29〜58%に四角。上3割が青地に白の「CF」、下が白地に黒の数字、青い枠。**2017年5月以前の写真にはない** [s_jinryo-2 2017-05]、**2018年3月30日にはある** [kasugai_sign_201803]。基準の2020年3月は「あり」で作る。

**吊り下げ式** (内側から光る):
- 比は約2.7:1、枠は黒に近いこげ茶、上から2本の吊り金具。文字の配置は自立式と同じ。
- 春日井の1番線・2番線、神領の2・3番線、高蔵寺の各ホームで確認。

| 駅 | 文字 | 左右 (その面を見たとき) |
|---|---|---|
| 春日井 | かすがい / 春日井 / Kasugai / CF07 | 1番線 (北を向いて見る): 左 かちがわ Kachigawa、右 じんりょう Jinryō。2番線 (南を向いて見る): 左 じんりょう、右 かちがわ |
| 神領 | じんりょう / 神領 / Jinryō / CF08 | 北を向いて見る面: 左 かすがい Kasugai、右 こうぞうじ Kōzōji。南を向いて見る面: 逆 |
| 高蔵寺 (5・6番線) | こうぞうじ / 高蔵寺 / Kōzōji / CF09 | 片側の隣は2段: 「じょうこうじ Jōkōji」「なかみずの Naka-mizuno」(ローマ字は小さく横に並べる)。もう片側は じんりょう Jinryō |
| 高蔵寺 (1番線側) | 同上 | 左 じんりょう、右 **なかみずの Naka-mizuno だけ** [b_kozoji-13 2012-11]。様式はJR東海のまま。愛知環状鉄道の独自の駅名標は写真に写っていない |

- 高蔵寺に愛知環状鉄道の駅番号「23」が付いた板があるかは未確認 ([c_kozoji-8] の吊り下げ板にはCF09だけ)。
- 柱の縦書き駅名板: 春日井1番線の太い丸柱に、白地・橙の細枠で「かすがい」とJRマーク (縦約1.0 m×横0.15 m、目測) [k_kasugai-5]。

### 1.3 番線標、のりば案内、発車標
- **番線標**: 白い正方形の箱 (約0.4 m角)、黒い角丸の枠の中に黒い数字。上屋の梁から2本の金具で吊る。または柱の外側に張り出す (高蔵寺の3、5、6番 [kozoji_p3_202301][kozoji_p56_202301])。
- **のりば案内** (横長、白地に黒、光る): 春日井「1 多治見・中津川 方面 for Tajimi, Nakatsugawa」「2 名古屋 方面 for Nagoya」、高蔵寺「名古屋 方面 for Nagoya 3」。
- **出口案内** (黄色地に黒、光る): 「↑ 出口 Exit」「エレベーター Elevator」「エスカレーター Escalator」。高蔵寺の5・6番線は「出口 Exit | 愛知環状鉄道のりかえ Transfer to Aichi-kanjō Tetsudō」(右半分はクリーム地) [a_kozoji-3 2016-12]。2023年1月の1・2番線は「出口 Exit」だけ。
- **発車標** (3駅とも同じ形): 横長の箱。上4割がこげ茶の帯で、番線の四角と「発車ご案内 / Train Departures」(白)。下が黒地で、小さい見出し「種別 発車時刻 行先 両数」、LEDが2段。上の段: 種別 (普通は緑、快速は橙)、時刻 (緑)、行先 (緑)、両数「8両」(緑)。下の段: 流れる案内文 (緑・橙・赤)。英語表示は「Local 10:58 Nagoya 8cars」の形 [kasugai_platform_202301]。1枚の大きさは約2.4×0.8 m (推定)。
  - 島式ホームでは2枚を横に並べ、間に**アナログ時計** (黒っぽい四角、橙の数字、約0.75 m角) を挟む。並びは [2][時計][1]、神領は [3][時計][2]、高蔵寺は [5][時計][6]。
  - 高蔵寺1番線の案内文: 2016年1月「愛環線内は、ICカードの利用はできません」→ 2023年1月「愛環線、ICカードでご利用できます」。切り替えは2019年3月2日 (愛環のTOICA開始)。
  - JR東海は2019年2月の発表で「ホーム上の発車標は今後もLED式」としている (https://jr-central.co.jp/news/release/_pdf/000039358.pdf、検索結果の文だけ確認)。
- **時刻表の掲示**: こげ茶の自立枠 (高さ約1.8 m、1枚約0.7 m幅)。中央線は上が茶〜金の帯「中央線時刻表 / Chūō Line Departure Time / 名古屋方面 for Nagoya」、平日と土休日の2枚。愛環は青い帯「愛知環状鉄道線時刻表」 [k_kasugai-24][b_kozoji-13]。
- **非常停止ボタン**: 柱に黄色の帯 (高さ約0.4 m) とボタン箱。上に赤白の縞で囲んだ吊り札「SOS 非常停止ボタン」。3駅とも数本に1本。
- 照明は、2016〜2023年の写真ではどこも細長い直管を軒に沿って1列ずつ。スピーカーは白いラッパ形、または丸い傘形。

---

## 2. 春日井 (CF07) s 11148〜11420

### 2.1 時期
| 時期 | 変化 | 出どころ | 確度 |
|---|---|---|---|
| 2013年初め | 3番線を使用停止 (仮の跨線橋を建てるため) | ja.wikipedia 春日井駅 | 記述だけ |
| 2013年〜 | 北口は仮駅舎 | W1 | ブログ |
| 2014-12-06 | 南北自由通路を仮の跨線橋として使用開始、地下道を廃止 | ja.wikipedia | 出典つき |
| **2016-10-30** | **橋上駅舎と自由通路を使用開始** | ja.wikipedia (中日新聞2016-10-26)、W1 (当日の写真) | 確認済み |
| 2016-10-30 | 3番線は**すでにレールがない**。ホームの南の縁は仮の柵 | W1 [a_kasugai-7] | 確認済み |
| 2018年3月まで | 駅番号CF07 | [kasugai_sign_201803] | 確認済み |
| 2020年4月まで | 南の縁に黒い金網の柵 | [kasugai_platform_202004] | 確認済み |

基準の2020年3月は、**新しい橋上駅舎、2面2線 (1番と2番) と、その間の中線**で作る。Wikipedia本文の「2面3線」は古い。

### 2.2 線路の並び (s 11200、横)
`1番ホーム | down 0 | 中線 t042 −4.1 | up −8.3 | 2番ホーム | 旧3番線の跡 −17.7 (砂利だけ) | 側線 −21.5、−25.6、−29.7 | 柵 約−33`
- **route.json の t045 (−17.7) は、2番線ホームの南の縁に接する位置で、撤去された旧3番線とみられる (推定)。** 2016-10-30の写真ですでにレールがない [a_kasugai-7]。2020年の姿では敷かない。写真で数えた南の側線は3本だが、地図の線は4本なので、本数は「推定」。
- 中線は架線がある。貨物と出区列車が使う (Wikipedia)。側線3本は赤茶に錆びたレールと赤茶の砂利。[k_kasugai-17][k_kasugai-21]
- 地上子 (白い小箱) と、中線の脇のコンクリートのトラフ (黄色い線) がホームから見える [kasugai_platform002_202004]。

### 2.3 ホームと上屋 (航空)
| | 1番線 (下り、北側、単式) | 2番線 (上り、南側、片面使用) |
|---|---|---|
| 床の範囲 s | 11148〜11381 | 11158〜11419 |
| 柵 (黄色) の位置 s | 西 約11171、東 約11380 | 西 約11160、東 約11367 |
| 上屋 s | 11175〜11376 | 11164〜11363.5 |
| 上屋の横の範囲 | s11175–11195: +0.8〜+6.5 / s11195–11252: +1〜+9 / s11299–11323: +1〜+7.5 / s11323–11376: +1〜+5.2 | 西 −10.3〜−16.8、東 −10.5〜−16 |
| 駅舎が覆う所 s | 11252〜11296.5 | 同じ |
| 2番線の東の先 | — | s 11367〜11419 は屋根なし、立入禁止、列車も止まらない |

- **上屋の形**: 折板 (波の大きい鋼板) を線路と直角に張る。1つの山が約0.5 m。軒先に波の断面が見える。上から見ると濃い灰、裏はベージュ (#CDBFA8)。
  - 2番線: 柱は**ホームの中央に1列**。左右へ約2.5 mずつ張り出す梁 (H形鋼、クリーム色)。中央に樋のある平たい帯 (幅約1 m)。梁の間に細い鋼棒のX形の筋かい。梁の下端はホームから約2.9 m (写真測)。
  - 1番線: 柱は1列、線路と反対側へ寄せる。2番線と同じ材料。
- **柱**: H形鋼 約0.3 m角、クリーム (#D8D0C0)。根元に白いモルタルの四角 (約0.9 m角)。銀色の丸い竪樋 (約0.12 m) を抱かせた柱が1本おきくらい。間隔は約7.5 m、階段の近くは約6 m (推定)。1番線の階段部分は2.5〜3 m間隔の新しい柱 (白)。
- 駅舎の下は、直径約1 mの灰色の丸柱と、太い角柱 (白〜薄灰)。天井は黒っぽい鉄骨のまま。
- **ホームの下**: 1番線は古い石積み (またはブロック積み) に、上へ0.3 mほどコンクリートを足した形。黒ずみと白い筋が多い。所々に黄色いペンキの板 (退避場所の印、幅0.3 m)。2番線も同じ石積み [kasugai_platform_202301][k_kasugai-20]。
- **柵**: 1番線の北側 (裏) と2番線の南側は、**黒い縦桟つきの金網の柵** (高さ約1.2 m、支柱2 mごと、上が丸く曲がる)。2番線の柵は縁から約0.7 m内側で、外に旧3番線の縁の板が残る [k_kasugai-17][k_kasugai-19]。

### 2.4 階段・設備 (s は航空と写真の組み合わせ。上り口の位置は推定)
| 物 | 1番線 | 2番線 | 形 |
|---|---|---|---|
| 階段 (西側、幅約2.5 m) | 上り口 s 約11232、駅舎に入る所 s 11252 | 同じ | 西から東へ上がる。段は灰色のタイルに黒い滑り止め。両側はガラスの腰壁と2段のステンレスの手すり。屋根は白い枠と灰色の金属の斜めの箱 (航空で s 11238〜11252 に白い縁) |
| エスカレーター (2基、上りと下り) | 東側、下り口 s 約11290〜11300 | 同じ | 東から西へ上がる。手すりは片方が青、片方が赤。側板は黒。2番線は「1.5人乗り」の幅 (W1) |
| エレベーター | 駅舎の下 (s 約11255〜11265、推定) | 同じ | ステンレスの枠、縦長のガラス窓2つの扉。扉は西向き |
| 待合 | — | 階段の西 (s 約11222) に、囲いだけの待合 (屋根は上屋のまま) | 腰まで白い板、上はガラス、角はステンレス。中に茶色の座面のいす4脚ほど。外に白い自動販売機 [k_kasugai-22][k_kasugai-16] |
| いす | 駅舎の下の北の壁ぎわに3〜4連 (茶) | 待合の中 | [k_kasugai-5] |
| 自動販売機 | 駅舎の東の端の下、北の壁ぎわに白い機械が数台 [k_kasugai-3] | 待合の横に1台 | |
| 時刻表・地図板 | 1番線の東寄り、柵の前 | 階段の西 s 約11213 と、東寄り | こげ茶の自立枠 |
| 発車標 | 階段の西 s 約11228 と、駅舎の東 | 階段の西 s 約11228、エレベーターの前 | 1.3の形 |
| 時計 | 1番線の西寄り s 約11222、橙の数字 | — | 角形、吊り下げ |

- 売店は改札の外だけで、ホームにはない。

### 2.5 ホームから見える物
- **駅舎**: 2階建て相当の箱。薄い灰〜白の金属板 (縦横の細い目地)、線路の真上に大きいガラス窓 (6×2の升目)、東面は細い横長の窓が2段。線路の上の底は黒っぽい鉄骨の桁。北側は弓形の大屋根。航空で s 11252〜11296.5、横 −16.5〜+14。南へ延びる自由通路は s 11284.5〜11295、横 −16.5〜−34.5、下は桁、壁は薄い灰の板 [kasugai_platform_202301][kasugai_platform_202004][k_kasugai-18]。
- 南側: 白い金属壁の駅舎の南棟、南口の階段塔 (ガラス)、瓦屋根の民家、8〜13階のマンションの列、診療所と温泉の看板 [k_kasugai-17][a_kasugai-7]。2020年の航空写真では s 11320〜11365 の南に建設中の高い建物 (マンション)。2020年7月には白い仮囲いと足場、「免震タワーレジデンス」の広告 [k_kasugai-21][k_kasugai-22]。
- 北側: 1番線の西寄りの裏に駐車場と、横長の看板の列 (赤、青、黄) [k_kasugai-16]。
- 道路橋: 西の s 約10868〜10886 に、線路を直角にまたぐ幅約17 mの道路橋 (航空)。s 約10999〜11004 には、線路の両側にクリーム色の細長い屋根が1つずつある (南北に長く、線路の上は渡らない)。線路をくぐる地下道の出入口とみられる (推定)。東は平らなまま車両区の入り口へ続く。

### 2.6 貨物
- 側線は t041 (専用線へ)、t046、t047 (t045 は旧3番線とみられる。2.2)。専用線は駅の西、南側 (s 約11060から外へ) で分かれる。
- **スイッチャー**: 水色の凸形 (側面に橙の「nepia」、白の「ネピア 王子製紙」、前後は黄と黒の縞) と、下が橙・上が灰の凸形「203」(前後は白と灰の縞) を重連で使う [oji17-1][oji17-2 2017-03]。203号は2025年にも在籍 (W7)。
- 荷: 赤紫のJRコンテナ (12フィート) を積んだコンテナ車の列。2017年の写真では十数両。貨物は1日1往復 (Wikipedia、W7)。駅の側線が短いので、専用線への出入りは2回に分ける (W7、2025年)。

---

## 3. 神領 (CF08) s 13881〜14147

### 3.1 線路と時期
- 1番線 = up (−4.0)、2番線 = down (0)、3番線 = t096 (+9.4〜+11.0)。1番は単式 (南)、2・3番は島式 (北)。
- 橋上駅舎と自由通路は2008-03-20から。2012〜2023年に大きな変化は見つからない。駅番号CF08は2019年2月の写真にある [jinryo_board_201902]。

### 3.2 ホームと上屋 (航空)
| | 1番線 (上り) | 2・3番線 (下り、島式) |
|---|---|---|
| 床 s | 13881〜14147 | 13881〜14147 |
| 使う範囲 s | 13929〜14131 | 13929〜14131 |
| 上屋 s | 13931.5〜14094 | 13931.5〜14094 |
| 上屋の横 | 西 −5.8〜−10.5、中 −5.8〜−12.5、東の端 −5.7〜−10.5 | +1.0〜+9.0 (幅8 m) |
| 西の屋根のない部分の床 | 幅約4〜5 m | s 13885で約3.5 m幅、s 13926で6.5 m幅 (くさび形) |

- 上屋は東の端で東名高速の橋の下に入る。橋の下と、その先 s 14094〜14131 は橋が屋根の代わり。
- **上屋の形**: 白に近い明るい灰の折板 (線路と直角、山は約0.5 m)。
  - 2・3番線: 中央が低い**浅いV字** (谷に樋)。軒先は白い帯板。柱は**2列**、H形鋼 (薄い灰 #B5B8B5)、間隔は約8 m (推定。柱と柱の間の山が約16)、間にも梁が1本。根元に白い四角の台。端の柱に白いはしご [a_jinryo-3][f_jinryo-5][jinryo_station_202111]。
  - 1番線: 片流れに見える折板、柱は**1列**で線路と反対側 [jinryo_platform_202301]。
- 裏側は暗い灰。照明は軒に沿って2列。
- **ホームの下**: 石積み (約0.3〜0.4 mの四角い石、茶〜黒) に、上へコンクリートを足した形。白い数字の札と黄色の札が所々にある。線路側へ張り出さない [jinryo_station_202111]。
- **西の端**: 柵はなく、点字ブロックの横帯で終わり、先は白帯だけの床。細い金属の棒 (高さ約1 m)、照明柱 (灰の細い柱、高さ約5 m、灯具は横向きの板1枚または2枚)、自立の駅名標が両ホームに1つずつ [s_jinryo-4][jinryo_platform_202301]。
- 1番線の南側の柵: 黒〜こげ茶の鉄の横桟の柵 (高さ約1.1 m、下半分は金網) [jinryo_board_201902]。

### 3.3 階段・設備 (上り口は推定)
| 物 | 位置 | 形 |
|---|---|---|
| 階段 (両ホーム) | 西側。上り口 s 約13945〜13950、東へ上がる。航空で s 13952〜13969 に屋根の段 | 壁は薄い灰のパネル、上にガラス窓。柱に黄色の縦の札 |
| エレベーター | 階段の奥、s 約13970〜13985 | |
| エスカレーター (両ホーム) | 東側。上り口 s 約14005〜14015、西へ上がる | [a_jinryo-4] |
| 発車標 | 階段の西 (s 約13940) と、東側 | 2・3番線は [3][時計][2] |
| 自動販売機 | 1番線の東側、エスカレーターの近くに白い機械 [a_jinryo-4] | |
| 待合室・売店 | ホームにはない (写真に写っていない)。売店は改札の横 | |

### 3.4 駅の上と横
- **駅舎**: s 13969.5〜13998.5、横 +6.5〜−12.8。白〜薄い灰の横長の箱を段に重ねた形 (下は線路の上に大きいガラス窓4枚ほど、上に細い窓の段)。
- **自由通路**: s 13996.5〜14005.5 (幅9 m)、横 約−25〜+120。**白いトラス**の橋。側面は全面ガラス、斜材が見える。屋根は白い膜を弓形の骨で張ったかまぼこ形。桁の下は暗い灰、柱は灰の角柱を線路の間に立てる。車両区の中 (横 +38) に折り返しの鉄の外階段。北口は地面と同じ高さ [a_jinryo-5][a_jinryo-9][jinryo_bridge1_202003]。
- **東名高速**: s 14094〜14137 (横0の所)。線路と約10度ずれて渡る。航空で桁は3本 (西から幅約13 m、13 m、11 m、間に3 mの隙間)。3本目 (東) の用途は未確認。横から見ると**明るい青緑の鉄の桁** (#35C9A5前後、高さ約2 m)、上に白いコンクリートの高欄、その上に灰の枠の高い落下物防止の柵 [jinryo_station_202111]。
- 北側 (3番線の向こう): 雑草の地面、保線の資材 (まくらぎの山、黄色い機械、水色と黄色の保守用車 2021-11)、赤茶のレールの山。白い平屋の建物 (s 13962〜13989、横 +30〜+45、窓が並ぶ、生け垣つき)、青い屋根の倉庫 (s 13940〜13949、横 +24〜+40)。その向こうに車両区。
- 南側: 白い3階ほどの建物、駐輪場、駅前広場。

---

## 4. 神領車両区

### 4.1 全体
- 敷地は s 約12400〜14500、下り線の北側 (横 +5〜+90)。面積17.9 ha (ja.wikipedia)。春日井と神領のどちらからも出入りできる。春日井側の出入りは下り本線から平面で分かれ、下りを横切る。
- **車両区の地面は本線より高い**: 本線の北に、上に緑の柵が付いたコンクリートの擁壁があり、その上に留置線がある (s 13100〜13300あたり、差は約1 m、目測) [a_depot-6 2023-04][depot_313b5_2011][depot_trains3_202003]。高さの正しい値は標高データで決めること。
- 航空写真は s 12930〜13080 が欠けている (黒い帯)。

### 4.2 線路 (route.json の線の、下り線からの横の距離)
| 断面 | 並び (本線側から) |
|---|---|
| s 12700 (西の出入り) | 12.8 / 18.9 / 22.8 / 29.2 の4本 |
| **s 13200 (留置線の中心)** | 6.1 / 6.9 / 10.1 / 14.9 / 18.8 / 22.9 / 28.0 / 33.0 / 36.9 / 42.0 / 46.8 / 50.9 / 55.9 / 60.0 / 63.9 / 68.8 / 73.4。およそ4〜5 m間隔で**留置線16本** (「留置線が16線」W4 の記述とも合う) |
| s 13450 (事務所の横) | 5.8 / 10.0 / 13.8 と、事務所の北に 59.9 / 65.3 / 72.1 |
| s 13680〜13760 (検修庫の横) | 庫内 35.0 / 43.5 / 48.5 / 53.5。北の留置線 60.3 / 65 / 70.2 / 76 / 81 |
| s 14300 (東の留置線) | 13.4 / 29.5 / 34.9 |

- 北の留置線 (横65〜81、s 13690〜13940) は、**線路の間に黄色い手すりの点検・清掃用の細い台** (高さは床下くらい) がある。4〜5本 [jinryo_bridge1_202003][航空]。
- 線路の間には、白や青の箱、消火器、黄と黒の縞の支線ガードが多い。

### 4.3 建物 (航空。高さは写真と影からの推定)
| 物 | s | 横 | 形と色 |
|---|---|---|---|
| 検修庫 (北の棟) | 13631〜13849 | +39〜+57 (幅18 m) | 切妻、3線が入る。屋根は白〜銀、細長い明かり窓の帯。壁は薄い黄緑〜灰の波板、下半分に縦長の窓の列。西の妻に、上まで開く大きい扉が3組、間に太い柱。庫内の床は緑。前の架線の梁に「入」の札が3つ。軒高 約8 m |
| 検修庫 (南の棟) | 13710〜13831 | +11.6〜+39 (幅28 m) | 北の棟より高い切妻、棟に換気の屋根。妻は波板に縦長の明かり窓。本線側の壁がいちばん近い (横 +11.6) ので、**車窓から大きく見える** |
| 事務所 (管理棟) | 13439〜13501 | +27〜+46.6 (62×19 m) | 4階建て。壁は白〜薄い水色、窓が横に並び、南面に耐震のX形の筋かい、屋上は緑。東の妻に緑十字の「安全✚第一」。高さ 約13 m |
| 事務所の西の小屋 | 13424〜13437 | +28〜+46 | 黄緑の寄棟の屋根 |
| 事務所の東の平屋2棟 | 13511〜13577 | +27〜+37 | 灰色の屋根、赤い柵 (車庫らしい) |
| 平屋 (緑がかった屋根) | 13837〜13864 | +16〜+25 | |
| 白い槽2つと配管 | 13620あたり | 約+20 | 縦の円筒 (薄い灰)、白い塀 [depot_dock3_202003] |
| 線路が中を通る建屋 | 14295〜14333 | +6〜+20 | 水色がかった白の段つきの屋根。t098 の線が通り抜ける。**用途は未確認** (車体洗浄機か車輪の設備か分からない) |
| 高い灰色の塔 (窓の少ない箱) | 約13500の南側、本線の向こう | — | [depot_dock1_202003] に写る。位置と用途は未確認 |

洗浄線の場所は未確認。

### 4.4 架線柱、標識、照明
- 留置線の架線は、線路をまたぐ**鉄のトラスの梁** (灰。古い所は赤錆) を25〜50 mごとに (航空の影で s 13079.6、13105、13139、13189.5、13239)。柱は灰のコンクリート柱と、**四角い鉄の格子柱** (灰、約0.8 m角)。柱に黄色い札 (黒の数字 1、4、5、6、7…)。梁の上に碍子を載せた四角い枠が並ぶ [a_depot-2][depot_313b5_2011]。
- **線路番号と入換標識**: 梁の下弦に、線路ごとに白い四角の札 (黒の数字 1〜16)、その下に黒い箱に赤いLEDの**「入」**。東西の両方の入口で、横一列に見える。前面展望でいちばん目立つ物 [depot_trains3_202003][depot_signal_202003]。
- 構内の信号機 (3灯の色灯) が梁の近くの柱に2〜3基。検修庫の前の線路の間には、低い入換信号機と、白い十字 (＋) の標が並ぶ [depot_dock6_202003]。
- 照明: 梁の上と建物の軒に投光器 (白い光) を付ける。独立した高い照明塔は、写真では見つからなかった (未確認)。高い格子の塔は送電線の鉄塔で、敷地の中と北側に数基ある。

### 4.5 車両 (2020-04-01、計347両。ja.wikipedia 2020年夏の版、原典は『JR電車編成表2020夏』)
| 形式 | 編成 | 両数 |
|---|---|---|
| 383系 | 6両 A1〜A9、4両 A101〜A103、2両 A201〜A205 | 76 |
| 211系0番台 | 4両 K51、K52 | 8 |
| 211系5000番台 | 4両 K1〜K20、3両 K101〜K117 | 131 |
| 313系 | 4両 B1〜B5、2両 B401〜B408・B501〜B524、3両 B101〜B107・B151〜B153・B201〜B206 | 132 |

315系は2020年にはいない (2021年11月から。2023年の写真には写る)。

**昼の並びの例** (2020年の航空写真1日分。両数は長さ÷20 mで、列の長さと車体の切れ目から数えた。形式は屋根だけなので決めない。ふだんの代表かどうかは未確認):

| 場所 | 横 | s | 両数 |
|---|---|---|---|
| 留置線 | +10 | 13095〜13178 | 4 |
| | +19 | 13020〜13098 (西は航空写真の欠け) | 約4 |
| | +19 | 13171〜13253 | 4 |
| | +28 | 13083〜13246 | 8 |
| | +33 | 13083〜13246 | 8 |
| | +42 | 13141〜13182 | 2 |
| | +47 | 13154〜13315 | 8 |
| | +56 | 13210〜13292 | 4 |
| | +60 | 13165〜13327 | 8 |
| | +68 | 13168〜13208 | 2 |
| 北の留置線 (清掃の台がある) | +65 | 13664〜13706 | 2 |
| | +65 | 13774〜13937 | 8 |
| | +70 | 13777〜13940 | 8 |
| | +76 | 13696〜13858 | 8 |
| | +81 | 13776〜13938 | 8 |
| 南の棟の西 | +34 | 13659〜13700 | 2 |
| 東の留置線 (北側) | t094 | 14274〜14478 | 10 |
| 東の留置線 (南側) | t097 | 14284〜14456 | 8 (4両+4両) |

- 写真で確認した混ざり方: 2020-03-26夕方は313系と383系と211系 [depot_trains1_202003][depot_trains2_202003][depot_trains3_202003]、検修庫に383系 [depot_dock7_202003]。2023-04は315系と383系が並ぶ [a_depot-6]。

### 4.6 本線の列車からの見え方 (下り、左の窓)
1. s 12400〜: 線路が左へ増え、草地、保線の置き場。
2. s 13000〜13350: 擁壁と緑の柵の上に、「入」と番号の札の列、8両ほどの電車の列。
3. s 13430〜13580: 4階の事務所、低木の並び。
4. s 13630〜13860: 検修庫。南の棟が横12 mまで迫る。
5. s 13960〜: 白い平屋、自由通路、神領駅。
6. s 14137〜14480: 東名の先、水色の建屋と、左奥の留置線。

---

## 5. 高蔵寺 (CF09) s 17118〜17400

### 5.1 番線
南から 1番 (t113) / 2番 (up) / 3番 (t103) / (4番は欠番、線路跡は草) / 5番 (t111) / 6番 (down)。
- s 17280 の横: down 0、t111 −13.2、t103 −27.4、up −32.4、t113 −45.1。
- 1番は愛知環状鉄道 (岡崎方面) と愛環から名古屋への直通、2・3番は名古屋方面、5番は待避・折り返し・愛環への直通、6番は多治見・中津川方面。名古屋方面の一部は1・5番 (コンコースの案内板 [c_kozoji-7])。
- 南のさらに外に側線 t107 (−46)、北西に短い側線 t104 (s 16840〜17000)。どちらも保守用車と資材が見える (航空)。電車の留置線ではない。

### 5.2 ホームと上屋 (航空)
| | 5・6番 (島式) | 3番 (片面使用) | 1・2番 (島式) |
|---|---|---|---|
| 床 s | 17134〜17393 | 17149〜17356 | 17100〜17368 (東は屋根のない床が続く) |
| 柵 s | 西 約17178 (黄)、東 約17388 | — | 西 約17113 (黄)、東 約17328 (黄) |
| 上屋 s | **17182〜17384** | **17150〜17354** | **17119〜17324** |
| 上屋の横 | s17200: −1.5〜−11、s17280: −2〜−10.5、s17370: −1.5〜−11.8 | s17150–17180: 幅4 m / s17180–17221: 幅5〜6 m / **s17221–17302: −18.5〜−26.7 (幅8 m)** / s17302–17354: −23〜−26.8 (幅4 m) | s17119: −27〜−36、s17170: −30.5〜−40.5、s17300: −34〜−43.5 |
| 屋根の色の違い | 17182–17222 と 17332–17384 は明るい灰、間は暗い灰褐色 | 17150–17180、17272–17302、17302–17354 は明るい灰、ほかは暗い | 17119–17170 は明るい灰、東は暗い灰褐色 |

**`section.json` への指摘**: 3番の上屋は [17221, 17356] とあるが、航空写真と [kozoji_p3_202301] では西へ s 約17150まで細い屋根が続く。

- **5・6番と1・2番の古い部分**: 山形 (切妻) の梁。柱は**2列**、H形鋼 約0.33 m、薄い灰〜白 (#CFCBC6)。5・6番の柱の間は横に約6.9 m、線路方向に**約10 m間隔**、梁は約5 mごと (柱のある梁とない梁が交互) (写真測)。1・2番は横に約5.5 m、約8〜10 m間隔。柱の頭に斜めの方杖。梁の下端は柱の所で約2.9 m、棟で約3.5 m。屋根は**波形スレート** (灰褐色、汚れた質感)、細い鋼棒のX形の筋かい。軒の端が上へ反って丸い縁になる所がある [b_kozoji-14][kozoji_p3_202301]。
- **明るい部分**: 折板で、裏は白〜薄い灰、平らに近い [b_kozoji-19][c_kozoji-9]。
- **3番**: 細い部分は柱1列、線路側へ寄り気味。Y形の梁、スレート。間隔 約9 m (推定)。柱に竪樋。広い部分は柱2列。東の s 17272〜17302 は白い帯板の折板の屋根で、エレベーターを覆う [kozoji_p56_202301]。
- 柱に黒い通し番号 (5・6番の柱に「14」)。黄色い縦の札「黄色い点字ブロックの内側をお通りください」。
- **柵**: 3番の北側 (4番の跡) は**薄い灰の縦桟の鉄柵** (高さ約1.1 m、支柱は約2 mごと) [kozoji_p3_202301]。西の細い部分の一部は白い横桟の目隠し板。5・6番と1・2番の端は黒い金網の柵 [b_kozoji-17]、一部は灰の丸管の柵 [b_kozoji-18]。
- **ホームの下**: 3番と5番は、コンクリートの床を梁と柱で支え、下がすいている所がある。3番の広い部分は特にそう見える [kozoji_p56_202301]。2番・3番の線路側は縦の目地のあるコンクリートの壁 [kozoji_p12_202301]。

### 5.3 階段・設備 (地下の改札へ**下りる**。上へ行く階段はない)
| ホーム | 西から順に |
|---|---|
| 5・6番 | 西を向いた開口: エスカレーター2基 (左右)、その横に階段。→ 腰壁 → エレベーターの箱 → 東を向いた開口: 階段 |
| 1・2番 | 同じ。西を向いた開口は、左 (2番側) が階段、中と右がエスカレーター2基 [kozoji_p12_202301] |
| 3番 | 西を向いた階段の開口と、エレベーター。**エスカレーターはない** |

- 開口の囲い: 高さ約1.1〜1.2 mの腰壁、内側は薄い灰の大きいタイル、外の角と笠木はステンレス。入口に赤と緑の進入表示の柱。エスカレーターの手すりは青 (上り) と赤 (下り)。
- エレベーターの箱: 白〜薄い灰のパネル、縦長の窓の扉、高さ約2.6 mで上屋の中に収まる。
- 位置は s 約17222〜17300 の間 (JR東海の構内図の順番と、航空の屋根の変わり目からの推定)。正しい s は未確認。
- 5・6番の東寄り (s 約17310あたり) に、背中合わせの自動販売機2〜4台と、その端に背中合わせの木のベンチ [kozoji_p56_202301]。1・2番の西寄りにも白い自動販売機の列 [kozoji_2016]。3番の階段の前に灰色のベンチ1脚。
- 時刻表の枠 (3枚組、中央線2枚と愛環1枚) は1・2番の西寄りと5・6番の両側。
- 発車標は開口の手前、西と東の両方。
- 待合室と売店はホームにない (写真に写っていない)。
- 広告の吊り看板 (内側から光る、緑や赤) が梁から数枚。

### 5.4 駅の横と先
- 駅は盛土の上。北は幅約20 mの道路と並び、駅との間に金網の柵と街路樹 (いちょう)。道路の向こうに、**丸い窓が並ぶ白い地下道の出入口** (緑がかった屋根) がいくつもあり、白い波形の屋根の通路、バスのりば、その奥に丘と団地 [b_kozoji-8][c_kozoji-10]。
- 南は一段低い駅前広場。ホームからは駅前の建物の屋根 (灰の金属屋根) が見下ろせる [b_kozoji-7]。1番線のすぐ南に白い2階の建物と灰の丸管の柵。
- 東: 山が正面に見える。**愛知環状鉄道**は1番線からそのまま南側を進んで上る線と、5・6番の先 (s 約17590) で下り線の左 (北) へ分かれて上り、**中央線を高架で越えて**右へ行く線 (t112) がある。越える所は、灰のコンクリートの高架と箱形の開口 [b_kozoji-18][kozoji_383_202506]。
- 西: 分岐が多く、鉄の格子の柱とトラスの梁が重なる。青い小形の入換信号機、傾いた500 mの標 [kozoji_211c_201906]。**この写真の先頭は K20 編成 (5046)、2019-06-15、名古屋行き。**

### 5.5 時期
| 時期 | 変化 | 出どころ |
|---|---|---|
| 2004-10-11 | 愛環との直通の設備 | ja.wikipedia |
| 2012-11 | 駅名標に駅番号なし、中央線と愛環の時刻表が並ぶ | [b_kozoji-12]〜[b_kozoji-15] |
| 2018-03〜2019-02 | CF09 | [c_kozoji-8]、春日井の例からの推定 |
| 2019-03-02 | 愛環でTOICA開始。IC注意のポスターと案内文が消える | ja.wikipedia、[kozoji_ic_201902] |
| 2021年 | 地下通路とアスティ高蔵寺の改装。ホームの変化は見つからない | ja.wikipedia |

---

## 6. 架線柱の梁 (航空で見える、ホームの範囲)
| 駅 | s |
|---|---|
| 春日井 | 11155、11194.5、11229.5、(南側だけ 11255)、11323、11357.5、11393、11423 |
| 神領 | 13891、13926、14039.5、14079.5、14152 |
| 高蔵寺 | 17099、17134、17169、17179、17211.5、17259.5、17304.5、17354、17404.5 (曲線のため±2 m) |

春日井と神領は明るい灰の新しい三角断面の鋼管トラスの梁と、灰の丸い鋼管柱・コンクリート柱。神領の2本 (14039.5、14079.5) は柱が上屋を突き抜けて、屋根の上に台座が見える。高蔵寺は平面のトラス (古い山形鋼) とコンクリート柱。柱に橙の細い帯と黄色い番号札 (春日井の1番線の裏に「14」)。

## 7. 停止位置目標、表示器
| 駅 | 物 | 位置 | 確度 |
|---|---|---|---|
| 春日井 1番 | **橙のひし形に黒の「6」** (約0.4 m角)。上屋の軒から吊る | 上屋の東寄り。211系の先頭が、その少し先で止まっている [k_kasugai-1 2020-07] | 形は確認済み、s は未確認 |
| 高蔵寺 3番 | **橙のひし形に黒の「○」**。上屋の東の端あたりから吊る | s 約17345〜17356 [kozoji_313_201906] | 形は確認済み、s は推定 |
| 高蔵寺 5番 | 橙のひし形 (数字は読めない) を軒から吊る | 5・6番の中ほど [kozoji_p56_202301] | 同上 |
| 高蔵寺 1番 | 灰の細い柱に、ひし形の標 (裏だけ見える)。線路の南側 | 西寄り、2両の先頭のそば [kozoji_aikan_202308] | 数字は未確認 |
| 高蔵寺 1番 | 縁の板に、青い枠の白い台形に「2」の札 | 愛環2両の乗車位置らしい | 形は確認済み |
| 高蔵寺 3番 | 軒から吊った黒い縦長の箱と、黒い円い器具 | 番線標の先 [kozoji_p3_202301] | 用途は未確認 |
| 高蔵寺 2番 | 軒の箱に縦書き「非常通報灯」 | [kozoji_313_201505] | 確認済み |
| 春日井 1番 | 番線標の横に、白い箱の監視カメラ | [a_kasugai-4] | 確認済み |

出発反応標識と車掌用モニターは、見た写真では見分けられなかった (未確認)。

---

## 8. 出どころ
| ID | 内容 | URL | 時期 |
|---|---|---|---|
| W1 | 春日井駅の訪問記 (tetsudo-meguri) | https://ameblo.jp/tetsudo-meguri/entry-12442855754.html | 2016-10-30訪問 |
| W2 | 春日井駅の訪問記 (kekenjii) | https://ameblo.jp/kekenjii/entry-12625131717.html | 2020-07-26掲載 |
| W3 | 神領駅の訪問記 (tetsudo-meguri / s-limited-express / fujikawa-ex) | https://ameblo.jp/tetsudo-meguri/entry-12453547524.html 、 https://ameblo.jp/s-limited-express/entry-12727933181.html 、 https://ameblo.jp/fujikawa-ex/entry-12834497722.html | 2016-12-25 / 2017-05 / 2023-12掲載 |
| W4 | 神領車両区 (george-shibusawa) | https://ameblo.jp/george-shibusawa/entry-12800309026.html | 2023-04 |
| W5 | 高蔵寺駅の訪問記 (tetsudo-meguri) | https://ameblo.jp/tetsudo-meguri/entry-12455657595.html | 2016-12-25訪問 |
| W6 | 高蔵寺駅 (s-limited-express / penguin-suica) | https://ameblo.jp/s-limited-express/entry-12858784724.html 、 https://ameblo.jp/penguin-suica/entry-12868744690.html | 2012-11 / 2021-10訪問 |
| W7 | 王子製紙の専用線 (onegan-mid / daxmomo) | https://ameblo.jp/onegan-mid/entry-12513575735.html 、 https://ameblo.jp/daxmomo/entry-12906205749.html | 2017-03-29 / 2025-05-26 |
| J1 | JR東海 駅構内図 | https://railway.jr-central.co.jp/station-guide/tokai/kasugai/map.html (jinryo、kozoji も同じ形) | 画像名から 2020-03、2016-07、2022ごろ |
| K1 | ja.wikipedia 春日井駅、神領駅、高蔵寺駅 | 手元の wiki/s5〜s7 | 2026年に取得 |
| K2 | ja.wikipedia 神領車両区 oldid=78502765 | https://ja.wikipedia.org/w/index.php?title=神領車両区&oldid=78502765 | 2020年夏の版 |

## 9. 写真の一覧
保存先は `photos/stations_east/`。リポジトリには入れない。

### Wikimedia Commons
| 名前 | 撮影者 | ライセンス | 撮影 | URL |
|---|---|---|---|---|
| depot_313b5_2011 | Koki i9 | CC BY-SA 3.0 | 2011-08-07 17:11 | https://commons.wikimedia.org/wiki/File:JR_Central_313-1300_B503_B504.jpg |
| depot_313b6_2011 | Koki i9 | CC BY-SA 3.0 | Taken on 5 August 2011 | https://commons.wikimedia.org/wiki/File:JR_Central_313-1100_B6.jpg |
| depot_315c4_2021 | キャンター | CC BY 3.0 | Taken on 18 December 2021, 1 | https://commons.wikimedia.org/wiki/File:JR_Central_315-C4.jpeg |
| depot_dock1_202003 | KKPCW | CC BY-SA 4.0 | 2020-03-26 16:54:45 | https://commons.wikimedia.org/wiki/File:Dock_of_Jinryo_Rail_Yard_-_1.jpg |
| depot_dock2_202003 | KKPCW | CC BY-SA 4.0 | 2020-03-26 16:55:11 | https://commons.wikimedia.org/wiki/File:Dock_of_Jinryo_Rail_Yard_-_2.jpg |
| depot_dock3_202003 | KKPCW | CC BY-SA 4.0 | 2020-03-26 16:58:31 | https://commons.wikimedia.org/wiki/File:Dock_of_Jinryo_Rail_Yard_-_3.jpg |
| depot_dock4_202003 | KKPCW | CC BY-SA 4.0 | 2020-03-26 16:58:35 | https://commons.wikimedia.org/wiki/File:Dock_of_Jinryo_Rail_Yard_-_4.jpg |
| depot_dock5_202003 | KKPCW | CC BY-SA 4.0 | 2020-03-26 16:58:38 | https://commons.wikimedia.org/wiki/File:Dock_of_Jinryo_Rail_Yard_-_5.jpg |
| depot_dock6_202003 | KKPCW | CC BY-SA 4.0 | 2020-03-26 16:59:25 | https://commons.wikimedia.org/wiki/File:Dock_of_Jinryo_Rail_Yard_-_6.jpg |
| depot_dock7_202003 | KKPCW | CC BY-SA 4.0 | 2020-03-26 16:59:29 | https://commons.wikimedia.org/wiki/File:Dock_of_Jinryo_Rail_Yard_-_7.jpg |
| depot_office1_202003 | KKPCW | CC BY-SA 4.0 | 2020-03-26 17:47:00 | https://commons.wikimedia.org/wiki/File:Office_of_Jinryo_Rail_Yard_-_1.jpg |
| depot_office2_202003 | KKPCW | CC BY-SA 4.0 | 2020-03-26 17:00:18 | https://commons.wikimedia.org/wiki/File:Office_of_Jinryo_Rail_Yard_-_2.jpg |
| depot_signal_202003 | KKPCW | CC BY-SA 4.0 | 2020-03-26 17:38:21 | https://commons.wikimedia.org/wiki/File:Signal_of_Jinryo_Rail_Yard.jpg |
| depot_trains1_202003 | KKPCW | CC BY-SA 4.0 | 2020-03-26 17:42:13 | https://commons.wikimedia.org/wiki/File:Trains_stopping_at_Jinryo_Rail_Yard_-_1.jpg |
| depot_trains2_202003 | KKPCW | CC BY-SA 4.0 | 2020-03-26 17:39:04 | https://commons.wikimedia.org/wiki/File:Trains_stopping_at_Jinryo_Rail_Yard_-_2.jpg |
| depot_trains3_202003 | KKPCW | CC BY-SA 4.0 | 2020-03-26 17:38:16 | https://commons.wikimedia.org/wiki/File:Trains_stopping_at_Jinryo_Rail_Yard_-_3.jpg |
| jinryo_315_202305 | Samson Ng . D201@EAL | CC BY-SA 4.0 | 10 May 2023, 15:51:20 | https://commons.wikimedia.org/wiki/File:315_Series_EMU.jpg |
| jinryo_board_201902 | HQA02330 | CC BY-SA 4.0 | 2019-02-16 13:03:47 | https://commons.wikimedia.org/wiki/File:JR-Jinryo-station-name-board.jpg |
| jinryo_bridge1_202003 | KKPCW | CC BY-SA 4.0 | 2020-03-26 16:54:56 | https://commons.wikimedia.org/wiki/File:Jinryo_Station_Pedestrian_Overbridge_-_1.jpg |
| jinryo_bridge2_202003 | KKPCW | CC BY-SA 4.0 | 2020-03-26 17:48:54 | https://commons.wikimedia.org/wiki/File:Jinryo_Station_Pedestrian_Overbridge_-_2.jpg |
| jinryo_platform_202301 | Mister0124 | CC BY-SA 4.0 | 2023-01-21 14:01:49 | https://commons.wikimedia.org/wiki/File:JR_Central_Jinry%C5%8D_Station_Platform.jpg |
| jinryo_station_202111 | Oka21000 | CC BY-SA 4.0 | 2021-11-20 13:08:15 | https://commons.wikimedia.org/wiki/File:Jinryo_station20211120.jpg |
| kasugai_around02_201907 | Nryate | CC BY-SA 4.0 | 2019-07-26 | https://commons.wikimedia.org/wiki/File:Around_Kasugai_Station02.jpg |
| kasugai_nameplate_2017 | Atsuya Kobayashi | CC BY-SA 4.0 | 2017-12-02 23:30:49 | https://commons.wikimedia.org/wiki/File:Kasugai-sta-name-plate.jpg |
| kasugai_platform002_202004 | HQA02330 | CC BY-SA 4.0 | 29 April 2020, 12:36:04 | https://commons.wikimedia.org/wiki/File:JR-Kasugai-station-platform-002.jpg |
| kasugai_platform_202004 | HQA02330 | CC BY-SA 4.0 | 29 April 2020, 13:17:24 | https://commons.wikimedia.org/wiki/File:JR-Kasugai-station-platform.jpg |
| kasugai_platform_202301 | Mister0124 | CC BY-SA 4.0 | 2023-01-22 10:51:47 | https://commons.wikimedia.org/wiki/File:JR_Central_Kasugai_Station_Platform.jpg |
| kasugai_railway_201905 | Nryate | CC BY-SA 4.0 | 2019-05-12 | https://commons.wikimedia.org/wiki/File:Railway(JR_Kasugai_Station).jpg |
| kasugai_sign_201803 | あんあんぱんぱんまんまん | CC BY-SA 4.0 | 2018-03-30 20:57:53 | https://commons.wikimedia.org/wiki/File:JR_Kasugai_Station_Sign.jpg |
| kasugai_toyoko_202612 | Kyu3a | CC BY-SA 4.0 | 21 December 2026, 13:32:07 | https://commons.wikimedia.org/wiki/File:%E6%9D%B1%E6%A8%AAINN%E6%98%A5%E6%97%A5%E4%BA%95%E9%A7%85%E5%89%8D.jpg |
| kozoji_2011 | rumpleteaser from Nagoya, Japan | CC BY 2.0 | 2011-04-05 14:46 | https://commons.wikimedia.org/wiki/File:Train_to_Nagoya_(5594504975).jpg |
| kozoji_2016 | inunami | CC BY 2.0 | 2016-01-16 16:40 | https://commons.wikimedia.org/wiki/File:Kozoji_20160116164023_(31376179613).jpg |
| kozoji_211a_201906 | Takeshi Aida | CC BY-SA 4.0 | 15 June 2019 10:41:56 | https://commons.wikimedia.org/wiki/File:JR_211-5000_%E4%B8%AD%E5%A4%AE%E8%A5%BF%E7%B7%9A,_%E9%AB%98%E8%94%B5%E5%AF%BA%E9%A7%85_(20190615a)_(54908698047).jpg |
| kozoji_211b_201906 | Takeshi Aida | CC BY-SA 4.0 | 15 June 2019 10:59:55 | https://commons.wikimedia.org/wiki/File:JR_211-5000_%E4%B8%AD%E5%A4%AE%E8%A5%BF%E7%B7%9A,_%E9%AB%98%E8%94%B5%E5%AF%BA%E9%A7%85_(20190615b)_(54908700822).jpg |
| kozoji_211c_201906 | Takeshi Aida | CC BY-SA 4.0 | 15 June 2019 11:08:06 | https://commons.wikimedia.org/wiki/File:JR_211-5000_%E4%B8%AD%E5%A4%AE%E8%A5%BF%E7%B7%9A,_%E9%AB%98%E8%94%B5%E5%AF%BA%E9%A7%85_(20190615c)_(54908700797).jpg |
| kozoji_313_201505 | nobu3withfoxy from Iga,Mie, Japan | CC BY 2.0 | Taken on 25 May 2015, 16:43 | https://commons.wikimedia.org/wiki/File:JRCentral313-8500_JR%E6%9D%B1%E6%B5%B7313%E7%B3%BB8500%E7%95%AA%E5%8F%B0_(18082851651).jpg |
| kozoji_313_201906 | Takeshi Aida | CC BY-SA 4.0 | 15 June 2019 10:07:54 | https://commons.wikimedia.org/wiki/File:JR_313-8000_%E4%B8%AD%E5%A4%AE%E8%A5%BF%E7%B7%9A,_%E9%AB%98%E8%94%B5%E5%AF%BA%E9%A7%85_(20190615)_(54909565846).jpg |
| kozoji_315_202506 | Takeshi Aida | CC BY-SA 4.0 | 28 June 2025 17:25:54 | https://commons.wikimedia.org/wiki/File:JR_315-0_%E4%B8%AD%E5%A4%AE%E8%A5%BF%E7%B7%9A,_%E9%AB%98%E8%94%B5%E5%AF%BA%E9%A7%85_(20250628)_(54909816809).jpg |
| kozoji_383_201906 | Takeshi Aida | CC BY-SA 4.0 | 15 June 2019 11:15:49 | https://commons.wikimedia.org/wiki/File:JR_383-0_%E3%81%97%E3%81%AA%E3%81%AE_Shinano,_%E9%AB%98%E8%94%B5%E5%AF%BA%E9%A7%85_(20190615)_(54909789093).jpg |
| kozoji_383_202506 | Takeshi Aida | CC BY-SA 4.0 | 28 June 2025 17:45:24 | https://commons.wikimedia.org/wiki/File:JR_383-100_%E3%81%97%E3%81%AA%E3%81%AE_Shinano,_%E9%AB%98%E8%94%B5%E5%AF%BA%E9%A7%85_(20250628)_(54908698542).jpg |
| kozoji_aikan_202308 | Kyu3 | CC BY-SA 4.0 | 2023-08-21 14:03:06 | https://commons.wikimedia.org/wiki/File:Train_of_Aichi_Loop_Line_with_signboard_of_Ghibli_Park_at_Kozoji_station.jpg |
| kozoji_ic_201902 | HQA02330 | CC BY-SA 4.0 | Taken on 16 February 2019 12 | https://commons.wikimedia.org/wiki/File:AK-Kozoji-IC-Cards-Not-Available.jpg |
| kozoji_p12_202301 | Mister0124 | CC BY-SA 4.0 | 2023-01-21 09:28:17 | https://commons.wikimedia.org/wiki/File:K%C5%8Dz%C5%8Dji_Station_Platform_1%E3%83%BB2.jpg |
| kozoji_p3_202301 | Mister0124 | CC BY-SA 4.0 | 2023-01-22 10:12:19 | https://commons.wikimedia.org/wiki/File:K%C5%8Dz%C5%8Dji_Station_Platform_3.jpg |
| kozoji_p56_202301 | Mister0124 | CC BY-SA 4.0 | 2023-01-21 08:29:27 | https://commons.wikimedia.org/wiki/File:K%C5%8Dz%C5%8Dji_Station_Platform_5%E3%83%BB6.jpg |

### ブログ (著作権は各筆者。見るだけ)
| 名前 | 筆者 (Ameba) | 時期 | 画像のURL |
|---|---|---|---|
| a_kasugai-2 | tetsudo-meguri | 2016-10-30 | https://stat.ameba.jp/user_images/20190402/23/tetsudo-meguri/b9/01/p/o1291072614383816798.png |
| a_kasugai-3 | tetsudo-meguri | 2016-10-30 | https://stat.ameba.jp/user_images/20190226/07/tetsudo-meguri/af/3d/p/o1291072614362615166.png |
| a_kasugai-4 | tetsudo-meguri | 2016-10-30 | https://stat.ameba.jp/user_images/20190226/07/tetsudo-meguri/f3/66/p/o1291072614362613975.png |
| a_kasugai-5 | tetsudo-meguri | 2016-10-30 | https://stat.ameba.jp/user_images/20190226/07/tetsudo-meguri/b6/45/p/o1291072614362621569.png |
| a_kasugai-6 | tetsudo-meguri | 2016-10-30 | https://stat.ameba.jp/user_images/20190226/07/tetsudo-meguri/1d/f6/p/o1291072614362619832.png |
| a_kasugai-7 | tetsudo-meguri | 2016-10-30 | https://stat.ameba.jp/user_images/20190402/00/tetsudo-meguri/b3/ac/p/o1291072614383253172.png |
| a_kasugai-14 | tetsudo-meguri | 2016-10-30 | https://stat.ameba.jp/user_images/20190226/07/tetsudo-meguri/f2/82/p/o1291072614362622708.png |
| a_jinryo-2 | tetsudo-meguri | 2016-12-25 | https://stat.ameba.jp/user_images/20190411/14/tetsudo-meguri/95/61/p/o1429080414389190799.png |
| a_jinryo-3 | tetsudo-meguri | 2016-12-25 | https://stat.ameba.jp/user_images/20190411/14/tetsudo-meguri/37/a3/p/o1429080414389191271.png |
| a_jinryo-4 | tetsudo-meguri | 2016-12-25 | https://stat.ameba.jp/user_images/20190411/14/tetsudo-meguri/06/e8/p/o1429080414389191130.png |
| a_jinryo-5 | tetsudo-meguri | 2016-12-25 | https://stat.ameba.jp/user_images/20190411/14/tetsudo-meguri/f1/0c/p/o1429080414389191471.png |
| a_jinryo-9 | tetsudo-meguri | 2016-12-25 | https://stat.ameba.jp/user_images/20190411/14/tetsudo-meguri/69/c1/p/o1429080414389191974.png |
| a_kozoji-2 | tetsudo-meguri | 2016-12-25 | https://stat.ameba.jp/user_images/20190420/17/tetsudo-meguri/08/bd/p/o1429080414394535994.png |
| a_kozoji-3 | tetsudo-meguri | 2016-12-25 | https://stat.ameba.jp/user_images/20190420/17/tetsudo-meguri/77/54/p/o1429080414394536548.png |
| a_kozoji-4 | tetsudo-meguri | 2016-12-25 | https://stat.ameba.jp/user_images/20190420/17/tetsudo-meguri/fb/73/p/o1429080414394536294.png |
| b_kozoji-7 | s-limited-express | 2012-11ほか (2012年以前) | https://stat.ameba.jp/user_images/20240705/18/s-limited-express/97/c4/j/o0550041215459659934.jpg |
| b_kozoji-8 | s-limited-express | 2012-11ほか (2012年以前) | https://stat.ameba.jp/user_images/20240705/18/s-limited-express/8e/e8/j/o0550041215459660629.jpg |
| b_kozoji-12 | s-limited-express | 2012-11ほか (2012年以前) | https://stat.ameba.jp/user_images/20240705/18/s-limited-express/55/68/j/o0550041215459660737.jpg |
| b_kozoji-13 | s-limited-express | 2012-11ほか (2012年以前) | https://stat.ameba.jp/user_images/20240705/18/s-limited-express/06/df/j/o0550041215459660133.jpg |
| b_kozoji-14 | s-limited-express | 2012-11ほか (2012年以前) | https://stat.ameba.jp/user_images/20240705/18/s-limited-express/bd/51/j/o0550041215459660170.jpg |
| b_kozoji-15 | s-limited-express | 2012-11ほか (2012年以前) | https://stat.ameba.jp/user_images/20240705/18/s-limited-express/79/c3/j/o0550041215459660216.jpg |
| b_kozoji-16 | s-limited-express | 2012-11ほか (2012年以前) | https://stat.ameba.jp/user_images/20240705/18/s-limited-express/8b/71/j/o0550041215459660262.jpg |
| b_kozoji-17 | s-limited-express | 2012-11ほか (2012年以前) | https://stat.ameba.jp/user_images/20240705/18/s-limited-express/26/7d/j/o0550041215459660904.jpg |
| b_kozoji-18 | s-limited-express | 2012-11ほか (2012年以前) | https://stat.ameba.jp/user_images/20240705/18/s-limited-express/5b/e8/j/o0550041215459660282.jpg |
| b_kozoji-19 | s-limited-express | 2012-11ほか (2012年以前) | https://stat.ameba.jp/user_images/20240705/18/s-limited-express/6f/44/j/o0550041215459660320.jpg |
| c_kozoji-7 | penguin-suica | 2021-10訪問 (平成の写真も混ざる) | https://stat.ameba.jp/user_images/20240924/21/penguin-suica/1d/98/j/o1080060715490216928.jpg |
| c_kozoji-8 | penguin-suica | 2021-10訪問 (平成の写真も混ざる) | https://stat.ameba.jp/user_images/20240924/21/penguin-suica/fc/c6/j/o1080060715490216931.jpg |
| c_kozoji-9 | penguin-suica | 2021-10訪問 (平成の写真も混ざる) | https://stat.ameba.jp/user_images/20240924/21/penguin-suica/52/cf/j/o1080060715490216934.jpg |
| c_kozoji-10 | penguin-suica | 2021-10訪問 (平成の写真も混ざる) | https://stat.ameba.jp/user_images/20240924/21/penguin-suica/31/6e/j/o1080060715490216936.jpg |
| a_depot-1 | george-shibusawa | 2023-04 | https://stat.ameba.jp/user_images/20230426/12/george-shibusawa/f7/e2/j/o1080081015275677256.jpg |
| a_depot-2 | george-shibusawa | 2023-04 | https://stat.ameba.jp/user_images/20230426/12/george-shibusawa/59/b1/j/o1080081015275677259.jpg |
| a_depot-3 | george-shibusawa | 2023-04 | https://stat.ameba.jp/user_images/20230426/12/george-shibusawa/d0/7d/j/o1080081015275677263.jpg |
| a_depot-4 | george-shibusawa | 2023-04 | https://stat.ameba.jp/user_images/20230426/12/george-shibusawa/2a/85/j/o1080081015275677268.jpg |
| a_depot-5 | george-shibusawa | 2023-04 | https://stat.ameba.jp/user_images/20230426/12/george-shibusawa/48/4e/j/o1080081015275677269.jpg |
| a_depot-6 | george-shibusawa | 2023-04 | https://stat.ameba.jp/user_images/20230426/12/george-shibusawa/9e/05/j/o1080081015275677273.jpg |
| a_depot-7 | george-shibusawa | 2023-04 | https://stat.ameba.jp/user_images/20230426/12/george-shibusawa/2b/35/j/o1080081015275677275.jpg |
| oji17-1 | onegan-mid | 2017-03-29 | https://stat.ameba.jp/user_images/20190828/23/onegan-mid/36/67/j/o2087139114556344197.jpg |
| oji17-2 | onegan-mid | 2017-03-29 | https://stat.ameba.jp/user_images/20190828/23/onegan-mid/59/37/j/o2503166814556344216.jpg |
| oji20-1 | mememe724 | 2020-08掲載 | https://stat.ameba.jp/user_images/20200824/22/mememe724/63/c5/j/o1080081014809259126.jpg |
| oji20-2 | mememe724 | 2020-08掲載 | https://stat.ameba.jp/user_images/20200824/22/mememe724/16/3c/j/o1080081014809259130.jpg |
| oji20-3 | mememe724 | 2020-08掲載 | https://stat.ameba.jp/user_images/20200824/22/mememe724/f0/f0/j/o1080144014809259136.jpg |
| k_kasugai-1 | kekenjii | 2020-07掲載 | https://stat.ameba.jp/user_images/20200915/17/kekenjii/e6/ad/j/o0640036014819907395.jpg |
| s_jinryo-1 | s-limited-express | 2017-05 | https://stat.ameba.jp/user_images/20220220/17/s-limited-express/2d/d7/j/o0550041215077698178.jpg |
| k_kasugai-2 | kekenjii | 2020-07掲載 | https://stat.ameba.jp/user_images/20200915/17/kekenjii/a6/4e/j/o0640036014819907377.jpg |
| s_jinryo-2 | s-limited-express | 2017-05 | https://stat.ameba.jp/user_images/20220220/17/s-limited-express/84/4e/j/o0550041215077698924.jpg |
| k_kasugai-3 | kekenjii | 2020-07掲載 | https://stat.ameba.jp/user_images/20200915/17/kekenjii/09/dc/j/o0640036014819907487.jpg |
| s_jinryo-3 | s-limited-express | 2017-05 | https://stat.ameba.jp/user_images/20220220/17/s-limited-express/70/45/j/o0550041215077699155.jpg |
| k_kasugai-4 | kekenjii | 2020-07掲載 | https://stat.ameba.jp/user_images/20200915/17/kekenjii/11/30/j/o0640036014819907602.jpg |
| s_jinryo-4 | s-limited-express | 2017-05 | https://stat.ameba.jp/user_images/20220220/17/s-limited-express/e8/81/j/o0550041215077699290.jpg |
| k_kasugai-5 | kekenjii | 2020-07掲載 | https://stat.ameba.jp/user_images/20200915/17/kekenjii/5b/98/j/o0640036014819907646.jpg |
| k_kasugai-6 | kekenjii | 2020-07掲載 | https://stat.ameba.jp/user_images/20200915/17/kekenjii/d9/e4/j/o0640036014819907672.jpg |
| k_kasugai-7 | kekenjii | 2020-07掲載 | https://stat.ameba.jp/user_images/20200915/17/kekenjii/d1/d7/j/o0640036014819907711.jpg |
| k_kasugai-8 | kekenjii | 2020-07掲載 | https://stat.ameba.jp/user_images/20200915/17/kekenjii/ef/03/j/o0640036014819907737.jpg |
| k_kasugai-9 | kekenjii | 2020-07掲載 | https://stat.ameba.jp/user_images/20200915/17/kekenjii/c7/d1/j/o0640036014819907769.jpg |
| k_kasugai-10 | kekenjii | 2020-07掲載 | https://stat.ameba.jp/user_images/20200915/17/kekenjii/e5/74/j/o0640036014819907790.jpg |
| k_kasugai-11 | kekenjii | 2020-07掲載 | https://stat.ameba.jp/user_images/20200915/17/kekenjii/f7/08/j/o0640036014819907844.jpg |
| k_kasugai-12 | kekenjii | 2020-07掲載 | https://stat.ameba.jp/user_images/20200915/17/kekenjii/fb/5a/j/o0640036014819907921.jpg |
| k_kasugai-13 | kekenjii | 2020-07掲載 | https://stat.ameba.jp/user_images/20200915/17/kekenjii/50/df/j/o0640036014819907947.jpg |
| k_kasugai-14 | kekenjii | 2020-07掲載 | https://stat.ameba.jp/user_images/20200915/17/kekenjii/ff/0f/j/o0640036014819907959.jpg |
| k_kasugai-15 | kekenjii | 2020-07掲載 | https://stat.ameba.jp/user_images/20200915/17/kekenjii/a9/ac/j/o0640036014819907986.jpg |
| k_kasugai-16 | kekenjii | 2020-07掲載 | https://stat.ameba.jp/user_images/20200915/17/kekenjii/fa/6c/j/o0640036014819908040.jpg |
| k_kasugai-17 | kekenjii | 2020-07掲載 | https://stat.ameba.jp/user_images/20200915/17/kekenjii/1c/0f/j/o0640036014819908129.jpg |
| k_kasugai-18 | kekenjii | 2020-07掲載 | https://stat.ameba.jp/user_images/20200915/17/kekenjii/3e/ae/j/o0640036014819908269.jpg |
| k_kasugai-19 | kekenjii | 2020-07掲載 | https://stat.ameba.jp/user_images/20200915/17/kekenjii/8e/fe/j/o0640036014819908396.jpg |
| k_kasugai-20 | kekenjii | 2020-07掲載 | https://stat.ameba.jp/user_images/20200915/17/kekenjii/ab/ca/j/o0640036014819908481.jpg |
| k_kasugai-21 | kekenjii | 2020-07掲載 | https://stat.ameba.jp/user_images/20200915/17/kekenjii/dd/9a/j/o0640036014819908507.jpg |
| k_kasugai-22 | kekenjii | 2020-07掲載 | https://stat.ameba.jp/user_images/20200915/17/kekenjii/9b/03/j/o0640036014819908591.jpg |
| k_kasugai-23 | kekenjii | 2020-07掲載 | https://stat.ameba.jp/user_images/20200915/17/kekenjii/5d/44/j/o0640036014819908679.jpg |
| k_kasugai-24 | kekenjii | 2020-07掲載 | https://stat.ameba.jp/user_images/20200915/17/kekenjii/f4/d3/j/o0640036014819908712.jpg |
| k_kasugai-25 | kekenjii | 2020-07掲載 | https://stat.ameba.jp/user_images/20200915/17/kekenjii/91/d1/j/o0640036014819908736.jpg |
| k_kasugai-26 | kekenjii | 2020-07掲載 | https://stat.ameba.jp/user_images/20200915/17/kekenjii/70/66/j/o0640036014819908773.jpg |
| k_kasugai-27 | kekenjii | 2020-07掲載 | https://stat.ameba.jp/user_images/20200915/17/kekenjii/4b/f7/j/o0640036014819908840.jpg |
| k_kasugai-28 | kekenjii | 2020-07掲載 | https://stat.ameba.jp/user_images/20200915/17/kekenjii/a9/89/j/o0640036014819908797.jpg |
| k_kasugai-29 | kekenjii | 2020-07掲載 | https://stat.ameba.jp/user_images/20200915/17/kekenjii/63/49/j/o0640036014819908870.jpg |
| k_kasugai-30 | kekenjii | 2020-07掲載 | https://stat.ameba.jp/user_images/20200915/17/kekenjii/7d/8a/j/o0640036014819908917.jpg |
| f_jinryo-1 | fujikawa-ex | 2023-12掲載 | https://stat.ameba.jp/user_images/20231230/01/fujikawa-ex/98/4b/j/o1994146215383172488.jpg |
| f_jinryo-2 | fujikawa-ex | 2023-12掲載 | https://stat.ameba.jp/user_images/20231230/01/fujikawa-ex/68/b1/j/o2048153615383172487.jpg |
| f_jinryo-3 | fujikawa-ex | 2023-12掲載 | https://stat.ameba.jp/user_images/20231230/01/fujikawa-ex/e5/92/j/o2048153615383172484.jpg |
| f_jinryo-4 | fujikawa-ex | 2023-12掲載 | https://stat.ameba.jp/user_images/20231230/01/fujikawa-ex/cb/69/j/o2048153615383172486.jpg |
| f_jinryo-5 | fujikawa-ex | 2023-12掲載 | https://stat.ameba.jp/user_images/20231230/01/fujikawa-ex/10/d0/j/o2048153615383172480.jpg |

取れなかったもの (要求の制限): JR-Kasugai-station-name-board、JR-Jinryo-station-platform、JR-Kozoji-station-platform、JR-Kozoji-station-name-board、Nissha switcher D45、Jinryo Syaryoku (どれも Commons にある)。

## 10. 未確認
- ホームの高さ (1.1 m) と、上屋・駅舎の正しい高さ。ここの数字は写真からの推定。
- 階段、エスカレーター、エレベーターの正しい s。特に高蔵寺。
- 停止位置目標の s と、両数ごとの全部の数。出発反応標識、車掌用モニターの有無と位置。
- 神領車両区: 車体洗浄機と洗浄線の場所、水色の建屋 (s 14295〜14333) の用途、独立した照明塔の有無、本線との高さの差。航空写真が欠けている s 12930〜13080。
- 東名高速の3本目の桁の用途。
- 高蔵寺に愛知環状鉄道の駅番号「23」入りの駅名標があるか。
- 春日井の側線の本数 (地図4本、写真3本) と、ふだんの貨車の数と時刻。
- 春日井の床にある青い長方形のシールの文字。
- 神領1番線の上屋の西端にある黒い機器の種類。
- 上屋の柱の正しい間隔 (3駅とも写真からの推定)。
- 神領車両区の、ふだんの留置の代表例 (航空写真は1日分だけ)。

## 11. 許可してほしいホスト
この担当で、通らなくて困ったホストは次だけ。急がない。
- jr-central.co.jp: 発車標 (2019-02) と駅番号 (2018年) の発表資料を直接読むため。今は検索結果の文だけ。
- Wikimedia (commons、upload、thumb) は通るが、短時間に多く取ると429で止まる。写真を足すときは、1枚ずつ15秒以上あける。
