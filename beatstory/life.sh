#!/bin/zsh
# Thumb-to-the-beat films, start to finish. Read THUMB_PLAYBOOK.md first. <film> is "life", or "<name>_life" for <name>_life_film.py
#   beatstory/life.sh test   <film> <frames folder> <scene>:<beat>[,<beat>...] ...    a few small pictures (beats on the scene's own clock, see FILM)
#   beatstory/life.sh draw   <film> <frames folder> [size 0-1] [samples]              every scene, three at a time; carries on where it stopped
#   beatstory/life.sh finish <film> <frames folder> <song.wav> <name.mp4>             words, arrows, beat hits, music and the checks
B="${0:a:h}"; R="${B:h}"; CMD=$1; F=$2; O=${3:a}; [ $# -ge 3 ] && [ -f "$B/${F}_film.py" ] || { sed -n 2,5p "$0"; exit 1; }; shift 3; PY="$R/venv/bin/python"; export B F O
BPM=$(grep -m1 '^LOOK' "$B/${F}_film.py" | sed -E 's/.*bpm=([0-9.]+).*/\1/'); export BPM
zmodload zsh/mathfunc
case $CMD in
test) print -l -- "$@" | xargs -P 3 -I{} zsh -c 'zmodload zsh/mathfunc; q={}; n=${q%%:*}; a=(); for b in ${(s:,:)${q#*:}}; do a+=(f=$(( int(b * 1800 / BPM) ))); done; "$B/render.sh" ${F}_film $n "$O" .5 12 $a | sed "s/^/$n: /"' ;;
draw) export SZ=${1:-1} SM=${2:-28}
  "$PY" -c "import re,sys; s=open(sys.argv[1]).read(); e=eval(re.search(r'^EDIT = (.*)$', s, re.M)[1]); print('\n'.join(dict.fromkeys(x[2] for x in e)))" "$B/${F}_film.py" | xargs -P 3 -I{} zsh -c '"$B/render.sh" ${F}_film {} "$O" $SZ $SM --keep | sed "s/^/{}: /"' ;;
finish) mkdir -p "$R/output/beat_stories"; V="$R/output/beat_stories/${2:t}"; [ -d "${O}_graded" ] && rm -rf "${O}_graded"
  cd "$R" && FFMPEG="$R/.bin/ffmpeg" "$PY" "$B/finish_war.py" $F "$O" "$1" 0.0 "$V" || exit 1
  "$PY" "$B/captions.py" | grep "^$F "; "$PY" "$B/check_beats.py" "${V:t}" $BPM $(grep -m1 '^LOOK' "$B/${F}_film.py" | sed -E 's/.*lead=([0-9.]+).*/\1/') | tail -1; echo "$V" ;;
*) sed -n 2,5p "$0" ;;
esac
