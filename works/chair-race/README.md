# 椅子からレースへ（絵コンテ）

誰もいないサーキットの真ん中に、椅子に座った人がひとり。床が滑り込み、車輪が転がってきて、レースカーが周りに組み上がる。
そのまま時速約290kmの世界へ。走り去ったあとには、椅子だけが残る。

現在は**粗い模型での動く試し映像（14秒・仮の音つき）**まで。質感の作り込みと本番の描画はこれから。

![絵コンテ](docs/images/storyboard_v001.jpg)

## 作り直す

要: `pip install bpy pillow numpy`。`scripts/` で実行。

```bash
F=../../../.claude/skills/realistic-landscape/scripts/fetch_polyhaven.py
python3 -I $F --hdri assets/hdri 2k zwartkops_straight_sunset
python3 -I $F assets/tex 2k asphalt_track
python3 -I $F --model assets/models 1k SchoolChair_01
# 人体: https://download.blender.org/demo/asset-bundles/human-base-meshes/ の v1.4.1 を展開し、.blend を assets/body.blend に置く
python block.py assets assets/body.blend out 540 960 12            # 全12カット。末尾に 06 07 などを足すと、そのカットだけ
```

| ファイル | 役割 |
|---|---|
| `car.py` | 部品ごとに分かれたレースカーと、集まる順番 |
| `driver.py` | 座る人。骨と姿勢、スーツ、ヘルメット |
| `block.py` | コース、ライバル車、12カットの絵コンテ |
| `timeline.py` | カットの長さ、部品が来る時刻（映像と音で共通） |
| `anim.py` | 12カットの動き。`python anim.py assets assets/body.blend frames 360 640 8 0 336 1` |
| `sound.py` | 仮の音。`python sound.py snd.wav` |

## 出典

環境写真・路面・椅子: [Poly Haven](https://polyhaven.com)（CC0） / 人体: [Blender Human Base Meshes](https://www.blender.org/download/demo-files/)（CC0）。
車とコースは自作の架空の形で、実在の車種・チーム・大会とは関係ない。Blender × Claude で制作。
