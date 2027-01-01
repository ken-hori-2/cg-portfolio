# 雪の鳥居。でも水面の中だけ、桜が咲いている（試作中）

現実は雪の夜。池に映る世界だけが春、という縦の作品。現在は**静止画の試作（v002）**まで。動画はこれから。
[四季の鳥居](../four-seasons-torii/README.md)のシーンを読み込み、水辺・鳥居の位置・カメラだけを変えて使う。

<img src="docs/images/draft_v002.jpg" alt="雪の夜の鳥居。水面には桜と青空が映り、波紋が1つ広がっている" width="360">

## 作り方

冬の景色（水面の反射だけ消したもの）と、春の景色が水面に映った反射だけを別々に描き、光の量のまま足す。
波のゆがみ、角度による反射の強さ、手前の物の隠れ方は計算どおりになる。
反射は見やすさのため、強さ1.6倍・彩度1.35倍にしている（物理どおりではない演出）。

```bash
# 先に ../four-seasons-torii の手順で素材を取得する。pip install bpy pillow numpy OpenEXR
cd scripts
python mirror.py base winter out 720 1280 20 0 1 1       # 4コアCPUで約1分半〜2分半
python mirror.py reflect spring out 720 1280 20 0 1 1     # 約45秒
python combine.py out/base_winter_0000.exr out/reflect_spring_0000.exr draft.png 1.6 .9 1.35 1080 1920
```

季節の名前を変えれば、ほかの組み合わせ（秋の鳥居に冬の水面など）も描ける設計。試したのは冬と春だけ。

## 試作の記録

| 版 | 変えた点 |
|---|---|
| [v001](docs/images/draft_v001.jpg) | 最初の成立版。桜が「ピンクの木」に見えた |
| [v002](docs/images/draft_v002.jpg) | 花を淡い色に、黒い枝を手前に追加、花だけを下から照らす光、波紋を1つ。反射の強さを1.9→1.6倍へ |

## 出典

素材: [Poly Haven](https://polyhaven.com)（CC0）。架空の風景。Blender × Claude で制作。
