# 素材の使い分けとライセンス

## 選び方

| 素材 | 向いている所 | 費用・条件 |
|---|---|---|
| **DTG**（DownTown Generator） | 車、木、街灯、信号、屋上設備、室外機、シャッター、配管、マンホール | 有料。**再配布禁止**。Personal版は収益化・広告・仕事に使えない |
| **Poly Haven** | 外壁・コンクリート・アスファルト・金属の写真テクスチャ | CC0。商用可、表記不要、再配布可 |
| **Sketchfab** | 特定の車種や設備など、他にない1点物 | モデルごとに違う。ダウンロードに本人のログインが必要 |
| 自作（手続き生成） | 主役、窓割り、白線、縁石、日本式の信号 | 制約なし |

建物そのものをDTGで置き換えない。実在の建物が消えて「その街」でなくなる。遠景（1km以遠）の穴埋めなら使える。
欧米風の看板・標識・信号は、日本の街では浮く。信号は横型に作り直した。

## DTG

- 場所: `~/Library/Application Support/Blender/5.2/extensions/user_default/downtown_generator/dtg_library.blend`（約1GB）
- **丸ごと読み込まない。** 必要な物だけを取り出して軽い `.blend` に保存し、本編ではそれを読む。

```bash
B="/Applications/Blender 5.2.app/Contents/MacOS/Blender"
mkdir -p assets/dtg /tmp/dtg_sheet
"$B" --background --factory-startup --python-exit-code 1 --python scripts/extract_dtg.py -- /tmp/dtg_sheet      # 街の小物
"$B" --background --factory-startup --python-exit-code 1 --python scripts/extract_details.py -- /tmp/dtg_sheet  # 近景の小物
```

- 抽出の要点: 名前で選ぶ → モディファイアを適用 → 面を減らす（車は元の2〜4%） → 原点を底の中心に → 画像を512pxに。
  名前がないと `MISSING` と出る。DTGの版が変わったら名前を調べ直す。
- 書き出される一覧画像で、向きと見た目を確かめる。
- 同じ形はメッシュを共有して並べる。数千台・数千本でも軽い。
- 色替えは材質を差し替える。車は白・黒・銀・紺を中心にすると日本の街らしい。
- **ライセンス（2026年版のEULA）**: Personalは個人制作・学習・ポートフォリオまで。収益化した動画、広告、依頼仕事は
  Commercial以上が必要。素材・それを含む `.blend` は配らない。購入した版を本人に確かめてもらう。

## Poly Haven

```bash
python3 scripts/fetch_free_assets.py     # 使っている9種類とBlender公式ロゴを取得（約16MB）
```

- API: `https://api.polyhaven.com/files/<名前>` に解像度別のURLとmd5がある。拡散・法線（OpenGL）・粗さの3枚を取る。
- 1K（1024px）のJPGで足りた。広い範囲に繰り返すので、解像度より **実寸の合わせ方** が効く（1枚＝約2m四方）。
- 法線と粗さの画像は色空間を Non-Color にする。
- 名前の一覧は `https://api.polyhaven.com/assets?t=textures`。

## Sketchfab

今回は使っていない。使う時は:

1. 本人にログインしてダウンロードしてもらう（代わりにログインしない）。
2. ライセンスを1つずつ見る。CC BY は作者名の表記、CC BY-NC は商用不可、ND は改変不可、Editorial は報道用途のみ。
3. 作者名・題名・URL・ライセンスを `CREDITS.md` に控えてから組み込む。
4. 面の数と画像の大きさを確かめ、DTGと同じように軽くする。

## Gitに入れてよい物

| 入れる | 入れない |
|---|---|
| スクリプト、文書、自分で書き出した画像 | DTGの素材と、それを含む `.blend` |
| 取得元のURLと取得スクリプト | 取得し直せる街のデータ、テクスチャ、公式ロゴ |

公開リポジトリでは、入れてしまうと履歴に残る。`git add` の前に `git status` で1つずつ確かめる。
