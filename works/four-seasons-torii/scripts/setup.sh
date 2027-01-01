#!/bin/bash
# 素材(Poly Haven, 約350MB)・書体・Blender公式ロゴを取得する。取得済みは飛ばす。  usage: setup.sh
set -e; cd "$(dirname "$0")"; F="python3 -I fetch_polyhaven.py"
$F assets/tex 2k snow_02 sakura_bark rock_boulder_dry mossy_rock forest_ground_04 leafy_grass sparse_grass leaves_forest_ground red_plaster_weathered hinoki_planks rock_face_03 marble_cliff_01
$F --model assets/models 1k rock_moss_set_01 boulder_01 grass_medium_01 grass_medium_02 fern_02 fir_sapling_medium
$F --hdri assets/hdri 4k snow_field_puresky evening_road_01_puresky qwantani_night_puresky belfast_sunset_puresky
mkdir -p fonts logo; G=https://raw.githubusercontent.com/google/fonts/main/ofl
get(){ [ -s "$1" ] || { curl -sfL -o "$1.part" "$2"; mv "$1.part" "$1"; }; }
get fonts/BebasNeue-Regular.ttf $G/bebasneue/BebasNeue-Regular.ttf
get fonts/JetBrainsMono.ttf "$G/jetbrainsmono/JetBrainsMono%5Bwght%5D.ttf"
get fonts/ZenKakuGothicNew-Regular.ttf $G/zenkakugothicnew/ZenKakuGothicNew-Regular.ttf
get logo/kit.zip https://download.blender.org/branding/blender_logo_kit.zip
python3 -I - <<'P'
import zipfile
z=zipfile.ZipFile('logo/kit.zip'); n=next(x for x in z.namelist() if x.endswith('blender_logo_no_socket_white.png') and '__MACOSX' not in x)
open('logo/blender_logo_no_socket_white.png','wb').write(z.read(n)); print('logo OK')
P
