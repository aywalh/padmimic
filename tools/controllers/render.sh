#!/bin/sh
# render.sh FOLDER [width] [samples]: renders every missing design, one after the other at low priority
cd "$(dirname "$0")" || exit 1
B="${BLENDER:-/c/Program Files/Blender Foundation/Blender 5.2/blender.exe}"
"$B" -b --factory-startup -t 6 -P build.py -- "$1" "${2:-864}" "${3:-64}" 2>&1 | grep --line-buffered -E "BILD|MODELL|Error:|line [0-9]+, in|Traceback"
python sheet.py "$1" "$1.png" 8 288
