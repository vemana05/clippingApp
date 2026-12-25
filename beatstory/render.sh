#!/bin/zsh
# Draws one shot of a film.  beatstory/render.sh <film script> <shot> <frames folder> [size 0-1] [samples] [f=N ...]
#   beatstory/render.sh rani_film cradle /tmp/rani 1 48
B="${0:a:h}"; mkdir -p "$3/$2"; O="${3:a}/$2"
"${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}" -b --factory-startup -P "$B/$1.py" -- "$2" "$O" "${4:-1}" "${NTH:-1}" "${5:-48}" "${@:6}" > "$O.log" 2>&1
grep -hE 'BUILT|DONE|Error|line ' "$O.log" | grep -vi buffer | tail -5
