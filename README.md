# CG Portfolio

Blender で制作した 3D CG 作品をまとめたリポジトリです。

## 作品

### [四季の鳥居](works/four-seasons-torii/README.md)

池に立つ鳥居へゆっくり近づきながら、雪・桜・蛍・紅葉を旅する縦動画と、その制作過程版。
シーンも動きも音もコードで組み立てた、Blender × Claude の作品。

<a href="works/four-seasons-torii/README.md"><img src="works/four-seasons-torii/docs/images/cover.jpg" alt="四季の鳥居の表紙。左が制作画面、右が完成" width="280"></a>

[![四季の鳥居 — 冬から秋まで](works/four-seasons-torii/docs/images/seasons_flow.jpg)](works/four-seasons-torii/README.md)

[動画](https://github.com/ken-hori-2/cg-portfolio/releases/tag/four-seasons-v1.0) ・ [作り方とスクリプト](works/four-seasons-torii/README.md) ・ [制作記録](works/four-seasons-torii/docs/制作記録.md)

### [Tokyo Tower](works/tokyo-tower/README.md)

公開データ（PLATEAU・OpenStreetMap・国土地理院）から東京タワーと実在の街を組み立て、
何もない画面から夜景になるまでを縦動画にしたプロジェクト。Blender × Claude で制作。

<a href="works/tokyo-tower/README.md"><img src="works/tokyo-tower/docs/images/cover.jpg" alt="Tokyo Tower の表紙。左が制作画面、右が完成" width="280"></a>

[![Tokyo Tower — 組み立てから夜景まで](works/tokyo-tower/docs/images/reel_flow.jpg)](works/tokyo-tower/README.md)

[作り方とスクリプト](works/tokyo-tower/README.md) ・ [制作記録](works/tokyo-tower/docs/制作記録.md)

### [椅子からレースへ](works/chair-race/README.md)（絵コンテ）

誰もいないコースの真ん中で椅子に座る人の周りに、レースカーが組み上がり、そのまま走り出す縦動画。

### [水面の中だけ、春](works/torii-mirror/README.md)

雪の夜の鳥居。池に映る世界だけ、桜が咲いている。

### [RX-105 Ξ Gundam](works/rx-105-xi-gundam/README.md)

<a href="works/rx-105-xi-gundam/README.md"><img src="works/rx-105-xi-gundam/rx-105-xi-gundam-latest.png" alt="RX-105 Ξ Gundam" width="360"></a>

[作品ページ](works/rx-105-xi-gundam/README.md) ・ [アニメーション（mov）](works/rx-105-xi-gundam/rx-105-xi-gundam.mov)

## フォルダ構成

| 場所 | 中身 |
|---|---|
| [`works/`](works) | 作品ごとのフォルダ。それぞれの `README.md` に説明 |
| [`.claude/skills/`](.claude/skills/README.md) | 同じ作り方を別の題材で使うための Claude Code 用スキル |

動画（`.mov`）は Git LFS で管理しています。

## 出典

四季の鳥居：素材 [Poly Haven](https://polyhaven.com)（CC0） / 書体 Bebas Neue・JetBrains Mono・Zen Kaku Gothic New（SIL OFL 1.1）

Tokyo Tower：国土交通省 PLATEAU、国土地理院 標高タイルを加工して作成 / © OpenStreetMap contributors (ODbL)
