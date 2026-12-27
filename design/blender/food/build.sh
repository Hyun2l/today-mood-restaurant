#!/bin/zsh
# 음식 모형을 다시 굽고 게임에 넣는다. 조각을 나눠 한꺼번에 구워 1분이 안 걸린다.
#   design/blender/food/build.sh
# 결과: design/blender/food.blend (원본), cafe/static/models/food.glb (게임이 읽는 것). 담는 법은 cafe/looks.py에 있다
set -e -o pipefail
here=${0:A:h}; baked=$(mktemp -d); blender=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}
bake() { SHARE=$3 $blender -b --factory-startup --python-exit-code 1 --python $here/$1.py -- $baked/$2.blend | grep BUILT }
bake ingredients a 0/3 & bake ingredients b 1/3 & bake ingredients c 2/3 & bake dishes d 0/1 &
bake cooked e 0/2 & bake cooked f 1/2 & bake plated g 0/2 & bake plated h 1/2 &
wait
baked_=($baked/*.blend); (( $#baked_ == 8 )) || { print -u2 "여덟 개 가운데 $#baked_개만 구워졌습니다"; exit 1 }
$blender -b --factory-startup --python-exit-code 1 --python $here/join.py -- $here/../food.blend $baked_ | grep 조각
$blender -b $here/../food.blend --python-exit-code 1 --python $here/../export.py | grep 내보냄
python3 $here/pack.py $here/../../../cafe/static/models/food.glb
rm -r $baked
