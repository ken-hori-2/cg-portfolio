# 東京タワー — 実在の街ごと3DCGにして、制作過程を縦動画にする

国や OpenStreetMap の公開データから東京タワー周辺（半径約800m）を Blender で組み立て、
何もない画面から夜景になるまでを1本の縦動画（1080×1920、24fps）にするプロジェクト。Blender × Claude で制作。

<img src="docs/images/cover.jpg" alt="Tokyo Tower の表紙。左が制作画面、右が完成" width="320">

![動画の流れ](docs/images/reel_flow.jpg)

| 読みたいこと | 場所 |
|---|---|
| 動かし方 | このページ |
| 決めたこと、試したこと、失敗と直し方、調査結果 | [docs/制作記録.md](docs/制作記録.md) |
| 別の題材で同じことをする手順（Claude用スキル） | [realistic-city-cg](../../.claude/skills/realistic-city-cg/SKILL.md) / [blender-making-of-reel](../../.claude/skills/blender-making-of-reel/SKILL.md) |

## 必要なもの

- Blender 5.2（macOSの `/Applications/Blender 5.2.app` を前提にしている）、ffmpeg、Python 3 と `pip install pillow numpy`
- 字幕の書体は macOS 標準のもの（DIN Condensed、Avenir Next など）
- 空き容量: 街のデータ約150MB、連番PNGは1本あたり約1.5〜2.5GB
- 車・木・室外機などの小物は、有料アドオン DownTown Generator（DTG）から取り出す。**素材はこのリポジトリに含まれない**

## 最初から作り直す

このフォルダで実行する。有料素材、街のデータ、`.blend`、動画はGitに入れていないので、取得と生成から始まる。

```bash
mkdir -p data
python3 scripts/fetch_map.py data                            # 道路・緑地・標高
python3 scripts/fetch_tiles.py bldg2tex data/bldg2 200       # 写真つきの建物（最後の数字は上限MB）
python3 scripts/fetch_tiles.py bldg1 data/bldg1 60           # 箱の建物（LOD2がない所の補い）
python3 scripts/fetch_tiles.py tree3 data/tree3 10           # 樹木
python3 scripts/fetch_free_assets.py                         # Poly Haven の素材と Blender 公式ロゴ
```

DTGを持っている場合は小物を取り出す（ない場合の手順は下の「DTGがない場合」）。

```bash
B="/Applications/Blender 5.2.app/Contents/MacOS/Blender"
mkdir -p assets/dtg /tmp/dtg_sheet
"$B" --background --factory-startup --python-exit-code 1 --python scripts/extract_dtg.py -- /tmp/dtg_sheet
"$B" --background --factory-startup --python-exit-code 1 --python scripts/extract_details.py -- /tmp/dtg_sheet
```

街を組み立てて `.blend` に保存する（`blender/tokyo_tower_vNNN.blend`。既存は上書きしない）。

```bash
"$B" --background --factory-startup --python-exit-code 1 --python scripts/build.py --
```

## 動画を書き出す

```bash
caffeinate -i scripts/render_reel.sh          # 夕景版 600コマ（約3時間）
caffeinate -i scripts/render_reel.sh night    # 夜景版 684コマ（夕景版の518コマを再利用）
caffeinate -i scripts/render_reel.sh climb    # 道路を通って塔をのぼる版 910コマ（同上）
```

止まっても同じコマンドで続きから再開する。**見た目を変えた後は出力先も変える**（古いコマが混ざるため）。

仕上げ（道路と塔をのぼる版の例）:

```bash
"$B" --background --factory-startup --python scripts/rigview.py -- --no-save --cut=night --climb --range=1-0 --out="$PWD/data/rig_climb" --rig=584-852
python3 ../../.claude/skills/blender-making-of-reel/scripts/check_frames.py data/reel_road 1 910 --cut=49 --seam=566 --loop
python3 scripts/captions.py data/reel_road /tmp/reel.mp4 --cut=night --climb
scripts/mix_audio.sh /tmp/sound.wav      # BGM＋効果音。効果音だけにするなら sfx_soft.py を使い、同じ loudnorm をかける
# 1.5倍速版: scripts/mix_audio.sh /tmp/fast.wav --x1.5 --hold=1 の後、python3 scripts/speed_up.py <完成動画> /tmp/fast.wav <出力.mp4> 1
ffmpeg -n -i /tmp/reel.mp4 -i /tmp/sound.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -shortest renders/reel_road_v001.mp4
```

低画質で動きだけ見る時は、`timelapse.py` に `--size=360x640 --samples=6 --step=3` を渡す。

## スクリプト

| ファイル | 役割 |
|---|---|
| `fetch_map.py` `fetch_tiles.py` `fetch_queue.sh` | 道路・標高、建物・樹木の取得。`fetch_queue.sh` は回線が遅い時に、URL一覧（`data/queue.txt`）を続きから取る |
| `fetch_free_assets.py` | Poly Haven のテクスチャと Blender 公式ロゴの取得 |
| `extract_dtg.py` `extract_details.py` | DTGから街の小物・近景の小物を取り出して軽くする |
| `city.py` | 座標合わせ、地形、建物の読み込み、道路、樹木 |
| `tower.py` | 高さ333mの塔の生成 |
| `props.py` | 車・木・街灯・信号・屋上設備の配置 |
| `build.py` | 全体の組み立て、空気のかすみ、窓明かり、照明、カメラ |
| `night.py` | 夕暮れから夜への変化 |
| `timelapse.py` | 組み立ての見せ方、時間割、カメラ、連番の書き出し |
| `traffic.py` | 車の走行、航空障害灯の点滅 |
| `street.py` | 道路と車の近景 |
| `finish.py` | 近くの建物と塔の作り込み |
| `rigview.py` | 小窓用の、カメラを外から見た映像 |
| `captions.py` | 字幕、ロゴ、進行バー、小窓、巻き戻し |
| `sfx_soft.py`（現行） `sfx.py`（初版） | 効果音の合成 |
| `bgm.py` | チルハウス調のオリジナルBGMの合成 |
| `mix_audio.sh` | BGMと効果音を作って重ねる |
| `speed_up.py` | 完成動画を1.5倍速（36コマ/秒）にし、最後だけ減速して延ばす |
| `cover.py` | リールの表紙（2案） |
| `render_reel.sh` | 本番の書き出し |

主な切り替え: `--cut=night`（夜まで）、`--climb`（道路と塔をのぼる場面）、`--plain-street` / `--plain-finish`（近景の作り込みを外して比べる）。

## DTGがない場合

`assets/dtg/props.blend` がなければ、小物なしの街（木と街灯は簡易な形）を組み立てる作りになっている。
車を走らせて道路を通る版（`--climb`）は、DTGから取り出した車の材質を使うので動かない。使うには、別の車のモデルを
`props.py` の `load()` が読む形（`CAR_` で始まる材質を持つ車）に合わせて用意する。

> この切り替えはコードで確かめただけで、DTGなしの環境で通しては動かしていない。

## 出典とライセンス

- 出典：国土交通省 [PLATEAU](https://www.mlit.go.jp/plateau/)（港区 2025年度）、国土地理院 標高タイルを加工して作成
- © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors（ODbL）
- 外壁と舗装のテクスチャ: [Poly Haven](https://polyhaven.com/)（CC0）
- 車・樹木・室外機などの小物: DownTown Generator。**素材の再配布は禁止**。素材と、それを含む `.blend` をGitや他人に渡さない。
  Personal版は収益化・広告・仕事の案件に使えない
- Blenderロゴは [公式データ](https://download.blender.org/branding/) を無加工で使用。Claudeはロゴを使わず文字だけで示す

車や設備の配置、塔と建物の細部、道幅、約1kmより遠い街並みは近似で、実際とは異なる。作業画面風の場面は、制作手順を再現した映像。
