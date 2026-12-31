# 雪夜の無人駅（制作中）

山あいの架空の無人駅「ゆきまち」に、最終列車が入ってくる縦動画。Blender（bpy / Cycles）をコードだけで動かして制作。
現在は**構図案**の段階です。

| A 線路から | B 軒下から | C 俯瞰 |
|---|---|---|
| ![A](docs/images/composition_A_track.jpg) | ![B](docs/images/composition_B_platform.jpg) | ![C](docs/images/composition_C_overview.jpg) |

## 再現方法

`scripts/` で実行（要: `pip install bpy pillow numpy`）。

```bash
python3 fetch_polyhaven.py assets/tex 1k snow_02 japanese_cedar_bark weathered_planks old_planks_02 rusty_metal_02 concrete_floor_worn_001
python3 fetch_polyhaven.py --model assets/models 1k fir_sapling_medium painted_wooden_bench wooden_bucket_01
curl -L -o jp.ttf https://raw.githubusercontent.com/google/fonts/main/ofl/zenmarugothic/ZenMaruGothic-Bold.ttf
JFONT=$PWD/jp.ttf python eki.py out 540 960 12 A,B,C   # 出力先 幅 高さ サンプル数 カメラ
python3 grade.py out/A.png out/A_graded.png
```

## 出典

素材: [Poly Haven](https://polyhaven.com)（CC0） / 書体: Zen Maru Gothic（SIL OFL 1.1）。駅舎・機関車・信号機・地形は自作の形状。
