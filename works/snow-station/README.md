# 雪夜の無人駅に最終列車

山あいの架空の無人駅「ゆきまち」に、最終列車が入ってくる縦動画。Blender（bpy / Cycles）をコードだけで動かして制作。
縦1080×1920・12秒・24fps・音つき。動画ファイルはリポジトリに入れていない。下の画像は完成動画から切り出したコマ。

| 列車が来る | 線路脇 | 遠ざかる尾灯 |
|---|---|---|
| ![](docs/images/still_approach.jpg) | ![](docs/images/still_wheels.jpg) | ![](docs/images/still_taillight.jpg) |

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

# 音（汽笛・排気・継ぎ目・蒸気・風を numpy で合成。素材音源なし。タイミングは列車の位置の式から計算）
python3 sound.py out/sound.wav 1.25
ffmpeg -i out/snow_station.mp4 -i out/sound.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k out/snow_station_sound.mp4
```

## 出典

素材: [Poly Haven](https://polyhaven.com)（CC0） / 書体: Zen Maru Gothic（SIL OFL 1.1）。駅舎・機関車・信号機・地形は自作の形状。
