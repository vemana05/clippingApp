#!/bin/zsh
# usage: [DAY=1] stills.sh <res> <samples> shot...   draws the stills at the same time and makes a sheet
cd "${0:a:h}/../.."; O="$PWD/output/town/look"; mkdir -p "$O"; PATH="$PATH:/Applications/Blender.app/Contents/MacOS"; R=$1; N=$2; shift 2; I=()
for s in $@; do (blender -b --python town/world/${SCRIPT:-lantern_town}.py -- $s "$O/$s${DAY:+_day}.png" --res $R --samples $N ${DAY:+--day} > "$O/$s${DAY:+_day}.log" 2>&1; echo "$s: $(grep -E 'RENDERED|^[A-Za-z]*Error:|line [0-9]+' "$O/$s${DAY:+_day}.log" | tail -3)") & ((++c % 6)) || wait; I+=(-i "$O/$s${DAY:+_day}.png"); done; wait
.bin/ffmpeg -loglevel error -y $I -filter_complex "hstack=$#,scale=-1:960" "$O/sheet.jpg"
# NOSHEETLIMIT: six at a time
