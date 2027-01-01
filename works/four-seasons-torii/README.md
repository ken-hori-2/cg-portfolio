# 四季の鳥居 — 同じ場所で、季節が巡る縦動画

池に立つ鳥居へゆっくり近づきながら、冬・春・夏・秋を旅する縦動画（1080×1920、24fps）と、その制作過程版。
シーンも動きも音も、コードで組み立てている。場所は架空。Blender × Claude で制作。

<img src="docs/images/cover.jpg" alt="四季の鳥居の表紙。左が制作画面、右が完成" width="320">

## 動画

[リリースのページ](https://github.com/ken-hori-2/cg-portfolio/releases/tag/four-seasons-v1.0)からダウンロードできる。

| 動画 | 長さ | 内容 |
|---|---|---|
| `four-seasons-reel-14s.mp4` | 14秒 | 本編。雪 → 桜 → 蛍 → 紅葉。最後は冒頭の冬へつながる |
| `four-seasons-making-28s.mp4` | 28秒 | 制作過程版。何もない空間から組み上がり、四季へ |
| `four-seasons-reel-14s-clean.mp4` | 14秒 | 本編の字幕なし・音なし |

**本編**

![本編の流れ](docs/images/seasons_flow.jpg)

**制作過程版**

![制作過程版の流れ](docs/images/making_flow.jpg)

決めたこと、つまずきと直し方、時間割は [docs/制作記録.md](docs/制作記録.md) にまとめた。
別の題材で同じことをする手順は、Claude用スキル [realistic-landscape](../../.claude/skills/realistic-landscape/SKILL.md) にある。

## 作り直す

必要なもの: Python 3.13、ffmpeg、空き容量 約3GB。Blender本体とGPUはなくてもよい（`bpy` をCPUで動かす）。
素材・書体・連番・動画はGitに入れていないので、取得と描画から始まる。このフォルダで実行する。

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install bpy pillow numpy
P="$PWD/.venv/bin/python"
bash scripts/setup.sh                                          # 素材・書体・Blender公式ロゴ（約350MB）

# 本編
bash scripts/render.sh "$P" frames winter spring summer autumn  # 400コマ
bash scripts/finish.sh frames                                   # scripts/four_seasons_walk.mp4

# 制作過程版（本編の連番を使うので、本編のあとに）
bash scripts/making.sh "$P" mk_frames frames                    # scripts/four_seasons_making.mp4

# 表紙
python scripts/cover.py scripts/mk_frames scripts/frames cover.jpg
```

- 止まっても同じコマンドで続きから再開する。**見た目を変えた後は出力先も変える**（古いコマが混ざるため）。
- 1コマだけ試す: `python scripts/seasons.py spring out 432 768 10 90 91 1`（季節 出力先 幅 高さ サンプル 開始 終了 間隔）
- 連番と動画は `scripts/` の中にできる。

## スクリプト

| ファイル | 役割 |
|---|---|
| `setup.sh` `fetch_polyhaven.py` | 素材・書体・ロゴの取得 |
| `seasons.py` | シーン全体。形は四季で共通にし、色・光・空・粒子だけを切り替える |
| `erosion.py` | 山の浸食 |
| `grade.py` | 色の仕上げ |
| `assemble.py` | 四季をつなぐ（鳥居から広がる切り替え） |
| `hud.py` | 字幕、ロゴ、進行バー |
| `sound.py` | 本編のBGMと効果音の合成 |
| `render.sh` `finish.sh` | 本編の描画と書き出し |
| `mk_time.py` | 制作過程版の時間割。描画・字幕・音がすべてここを見る |
| `making.py` | 制作過程版の3D。`seasons.py` を読み込み、段階ごとに見せる |
| `mk_video.py` `mk_sound.py` | 制作過程版の合成と字幕、音 |
| `making.sh` | 制作過程版の描画から書き出しまで |
| `cover.py` | 表紙 |

## 出典とライセンス

- テクスチャ・3Dモデル・HDRI: [Poly Haven](https://polyhaven.com/)（CC0）
- 書体: Bebas Neue / JetBrains Mono / Zen Kaku Gothic New（いずれも SIL OFL 1.1）
- Blenderロゴは[公式データ](https://download.blender.org/branding/)を無加工で使用。Claudeはロゴを使わず文字だけで示す
- BGMと効果音は計算で合成したオリジナル

鳥居・灯籠・地形・広葉樹は自作の形状。作業画面風の場面は画面録画ではなく、制作手順を再現した映像。
