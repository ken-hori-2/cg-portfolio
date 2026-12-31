# 雪夜の無人駅（制作中）

山あいの架空の無人駅「ゆきまち」に、最終列車が入ってくる縦動画。Blender（bpy / Cycles）をコードだけで動かして制作。
現在は**静止画**まで完成。次は動画化。

![雪夜の無人駅](docs/images/still_platform.jpg)

## 構図案（初期）

Bの「軒下から」を採用して作り込んだ。A・Cは作り込む前の画像。

| A 線路から | B 軒下から | C 俯瞰 |
|---|---|---|
| ![A](docs/images/composition_A_track.jpg) | ![B](docs/images/composition_B_platform.jpg) | ![C](docs/images/composition_C_overview.jpg) |

## 再現方法

`scripts/` で実行（要: `pip install bpy pillow numpy`）。

```bash
python3 fetch_polyhaven.py assets/tex 2k snow_02 weathered_planks old_planks_02 rusty_metal_02
python3 fetch_polyhaven.py assets/tex 1k japanese_cedar_bark concrete_floor_worn_001
python3 fetch_polyhaven.py --model assets/models 1k fir_sapling_medium painted_wooden_bench wooden_bucket_01
curl -L -o jp.ttf https://raw.githubusercontent.com/google/fonts/main/ofl/zenmarugothic/ZenMaruGothic-Bold.ttf
JFONT=$PWD/jp.ttf python eki.py out 1080 1920 32 B   # 出力先 幅 高さ サンプル数 カメラ（4コアCPUで約8分）
python3 grade.py out/B.png out/B_graded.png
```

## 出典

素材: [Poly Haven](https://polyhaven.com)（CC0） / 書体: Zen Maru Gothic（SIL OFL 1.1）。駅舎・機関車・信号機・地形は自作の形状。
