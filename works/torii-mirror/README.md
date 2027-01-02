# 雪の鳥居。でも水面の中だけ、桜が咲いている（試作中）

現実は雪の夜。池に映る世界だけが春、という縦の作品。現在は**8秒のリール（1080×1920・24fps・音つき・ループ）まで完成。**

![完成した1コマ](docs/images/final.jpg)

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

動画（8秒、途切れずループ）。現実では雪が1粒、水面の中では桜の花びらが1枚落ち、水面で出会って波紋になる。

```bash
python mirror.py base winter anim 360 640 8 0 212 2       # 1コマおき。2つを同時に動かして約30分
python mirror.py reflect spring anim 360 640 8 0 212 2
python assemble.py anim motion.mp4 2 540 960               # 間隔 幅 高さ
```

静止画v002は動きを入れる前の版で描いた。今の版で波紋の入った絵は 66 コマ目あたり（開始 終了 間隔 を `66 67 1`）。

本番は `720 1280 10 0 212 1` で2つとも描き、`python assemble.py final silent.mp4 1 1080 1920` でまとめる。
4コアのCPUで1コマ50秒前後、全部で約4時間。途中で止まっても、描けたコマは飛ばして続きから始まる。

音は `python3 sound.py 出力の頭`。雪は下がる音、花びらは上がる音で、着水の瞬間に水滴と鈴で出会う（8秒で輪になる）。

冒頭に一言だけ入れた版は `python caption.py silent.mp4 音.wav 出力.mp4 書体.ttf`（言葉は最後に足せる）。

季節の名前を変えれば、ほかの組み合わせ（秋の鳥居に冬の水面など）も描ける設計。試したのは冬と春だけ。

## 試作の記録

| 版 | 変えた点 |
|---|---|
| [v001](docs/images/draft_v001.jpg) | 最初の成立版。桜が「ピンクの木」に見えた |
| [v002](docs/images/draft_v002.jpg) | 花を淡い色に、黒い枝を手前に追加、花だけを下から照らす光、波紋を1つ。反射の強さを1.9→1.6倍へ |

試し映像 v002: 雪を雪片の形に、花びらの面をこちら向きに、ループは2粒目の波紋が画面全体へ広がる形に変更（v001は重ねただけで灯籠が二重に見えた）。
切り替わりの約0.5秒は、手前の灯籠の位置が変わる。動きの心地よさは、再生して確かめる。

## 出典

素材: [Poly Haven](https://polyhaven.com)（CC0）。架空の風景。Blender × Claude で制作。
