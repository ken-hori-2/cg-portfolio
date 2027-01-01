# 素材の取得(Poly Haven, CC0・表記不要)

完成例の素材一式(約350MB)・書体・ロゴは `works/four-seasons-torii/scripts/setup.sh` でまとめて取得できる。中身は次のとおりで、新しい題材では素材名を差し替えて使う。

```bash
F=.claude/skills/realistic-landscape/scripts/fetch_polyhaven.py
python3 -I $F assets/tex 2k snow_02 sakura_bark rock_boulder_dry mossy_rock forest_ground_04 leafy_grass sparse_grass leaves_forest_ground red_plaster_weathered hinoki_planks rock_face_03 marble_cliff_01
python3 -I $F --model assets/models 1k rock_moss_set_01 boulder_01 grass_medium_01 grass_medium_02 fern_02 fir_sapling_medium
python3 -I $F --hdri assets/hdri 4k snow_field_puresky evening_road_01_puresky qwantani_night_puresky belfast_sunset_puresky
```

一覧: `https://api.polyhaven.com/assets?type=textures|models|hdris`(JSONのキーが素材名)

描画と編集:

```bash
VENV/bin/python seasons.py spring out 432 768 10 90 91 1     # 季節 出力先 幅 高さ サンプル 開始 終了 間隔
# 本番は render.sh / finish.sh / making.sh(references/reel.md)
```

## 役立った素材
- 和の題材: sakura_bark, japanese_cedar_bark, hinoki_planks, japanese_zelkova_bark, trident_maple_bark
- 都市・路地: asphalt系, cobblestone系, concrete系, red_brick系
- 実在の街や地形: PLATEAU(国交省の3D都市モデル)、国土地理院 標高タイル、OpenStreetMap(© OpenStreetMap contributors の表記が必要)
