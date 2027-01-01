# CG Portfolio

Blender で制作した 3D CG 作品をまとめたリポジトリです。

## 作品

### [Tokyo Tower](works/tokyo-tower/README.md)

公開データ（PLATEAU・OpenStreetMap・国土地理院）から東京タワーと実在の街を組み立て、
何もない画面から夜景になるまでを縦動画にしたプロジェクト。Blender × Claude で制作。

<a href="works/tokyo-tower/README.md"><img src="works/tokyo-tower/docs/images/cover.jpg" alt="Tokyo Tower の表紙。左が制作画面、右が完成" width="280"></a>

[![Tokyo Tower — 組み立てから夜景まで](works/tokyo-tower/docs/images/reel_flow.jpg)](works/tokyo-tower/README.md)

[作り方とスクリプト](works/tokyo-tower/README.md) ・ [制作記録](works/tokyo-tower/docs/制作記録.md)

### [雪夜の無人駅](works/snow-station/README.md)（制作中）

山あいの架空の無人駅「ゆきまち」に、最終列車が入ってくる縦動画。Blender をコードだけで動かして制作。
現在は静止画まで完成しています。

<a href="works/snow-station/README.md"><img src="works/snow-station/docs/images/still_approach.jpg" alt="雪夜の無人駅。ホームに最終列車が入ってくる" width="280"></a>

[作り方とスクリプト](works/snow-station/README.md)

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

Tokyo Tower：国土交通省 PLATEAU、国土地理院 標高タイルを加工して作成 / © OpenStreetMap contributors (ODbL)

雪夜の無人駅：素材 [Poly Haven](https://polyhaven.com)（CC0） / 書体 Zen Maru Gothic（SIL OFL 1.1）
