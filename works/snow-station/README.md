# 雪夜の無人駅に最終列車

山あいの架空の無人駅「ゆきまち」に、最終列車が入ってくる縦動画。Blender（bpy / Cycles）をコードだけで動かして制作。
縦1080×1920・12秒・24fps・音つき。動画ファイルはリポジトリに入れていない。下の画像は完成動画から切り出したコマ。

| 列車が来る | 線路脇 | 遠ざかる尾灯 |
|---|---|---|
| ![](docs/images/still_approach.jpg) | ![](docs/images/still_wheels.jpg) | ![](docs/images/still_taillight.jpg) |

本物らしさの工夫: 排雪板と車輪が巻き上げる雪煙（塊の粒＋低く流れる粉雪の体積）、車体に積もった雪（ボイラーの上は熱でまだらに溶け残る）、前照灯の光の筋、遠くほど霞む霧、線路脇の枯れ草。煙専用の照明（ライトリンク）は、重なっている霧の体積も対象に含めないと、煙に四角い陰が出る。

## 構図案（初期）

Bの「軒下から」を採用して作り込んだ。A・Cは作り込む前の画像。

| A 線路から | B 軒下から | C 俯瞰 |
|---|---|---|
| ![A](docs/images/composition_A_track.jpg) | ![B](docs/images/composition_B_platform.jpg) | ![C](docs/images/composition_C_overview.jpg) |

## 再現方法

`scripts/` で実行（要: `pip install bpy pillow numpy`）。

```bash
python3 fetch_polyhaven.py assets/tex 2k snow_02 weathered_planks old_planks_02 rusty_metal_02 rusty_metal_04 rust_coarse_01 metal_plate_02 rusty_painted_metal
python3 fetch_polyhaven.py --hdri assets/hdri 4k snow_field_puresky
python3 fetch_polyhaven.py assets/tex 1k japanese_cedar_bark concrete_floor_worn_001 gravel_stones
python3 fetch_polyhaven.py --model assets/models 1k fir_sapling_medium painted_wooden_bench wooden_bucket_01
curl -L -o jp.ttf https://raw.githubusercontent.com/google/fonts/main/ofl/zenmarugothic/ZenMaruGothic-Bold.ttf
JFONT=$PWD/jp.ttf python eki.py out 1080 1920 32 B   # 出力先 幅 高さ サンプル数 カメラ（4コアCPUで約8分）
python3 grade.py out/B.png out/B_graded.png

# 動画（12秒・288コマ・3カット）。最後の3つは 開始 終了 間隔。描けたコマは飛ばすので再開できる（4コアCPUで約4時間半）
JFONT=$PWD/jp.ttf python anim.py out/frames 540 960 10 0 288 1
python3 assemble.py out/frames out/snow_station.mp4 1 1080 1920   # 間隔 幅 高さ（要 ffmpeg）

# 音。REAL に CC0 の録音を置いたフォルダ（470646.mp3 578759.mp3 870876.mp3）を渡す。省くと全部を合成した版になる
REAL=$PWD/assets/sound python3 sound.py out/sound.wav 1.15
ffmpeg -i out/snow_station.mp4 -i out/sound.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k out/snow_station_sound.mp4
```

## 制作過程リール「STEAM & SNOW / MIDNIGHT TRAIN」（28.5秒）

完成 → 巻き戻し → 駅 → 機関車 → 質感 → 照明 → 完成。体裁は [tokyo-tower](../tokyo-tower/README.md) にそろえた。

![制作過程の流れ](docs/images/making_flow.jpg)

BGMは `mk/bgm.py` が計算で作るチルハウス（エレピの和音と深い低音が中心。120BPM・ニ短調、既存の曲やループは不使用）。1拍=12コマなので、場面の変わり目がすべて拍の頭に来る。汽笛の録音はド#・ミ・ソに近く、盛り上がり直前のA7の和音に重ねている。字幕のモデル名は環境変数 `AI_NAME`、題名は `TITLE`（例 `LAST TRAIN`、`夜汽車/NIGHT/TRAIN`。後者だけ Shippori.ttf を使う）で変えられる。

`fonts/` に BebasNeue-Regular.ttf / Montserrat.ttf / JetBrainsMono.ttf / ZenKakuGothicNew-Regular.ttf / Shippori.ttf（ShipporiMinchoB1-ExtraBold）（Google Fonts）と、[Blender公式ロゴ](https://download.blender.org/branding/)の透明な白版 `blender_logo.png` を置く。完成動画の連番は `final_v/` を参照する。

```bash
export EKI_ANIM=1 JFONT=$PWD/jp.ttf
python mk/make.py mk/d1 720 1280 6 D 84 85 1       # 駅の視点の色分け
python mk/make.py mk/c2 540 960 10 C               # 質感・月明かり・灯り・前照灯の4枚
python mk/make.py mk/d1 720 1280 6 D 140 188 1     # 線路脇
TS=3/2 python mk/make.py mk/d1 720 1280 6 B 0 96 1       # 機関車の組み立て
TS=4/3 python mk/make.py mk/d1 720 1280 6 A 0 144 1       # 駅の組み立て（全部で約55分）。TS は早回しの倍率
python3 mk/reel.py out/making.mp4                  # 字幕とロゴ（--still=秒,秒 で一覧画像）
REAL=$PWD/assets/sound python3 mk/reel_sound.py out/making.wav   # 効果音+BGM
python3 mk/cover.py out/cover.jpg                  # 表紙（左=制作画面、右=完成）
```

## 出典

素材: [Poly Haven](https://polyhaven.com)（CC0） / 書体: Zen Maru Gothic（SIL OFL 1.1）。駅舎・機関車・信号機・地形は自作の形状。

録音（すべて CC0、Freesound）: [470646](https://freesound.org/s/470646/) ralph.whitehead（排気） / [578759](https://freesound.org/s/578759/) Stek59（走行音） / [870876](https://freesound.org/s/870876/) CHallSmith（汽笛）。継ぎ目の音・地鳴り・風は numpy の合成。音源ファイルはリポジトリに入れていない。

制作過程の映像は、制作手順を再現したもの。画面収録ではない。
