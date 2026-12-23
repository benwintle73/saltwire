#!/bin/sh
# contact sheet: tools/dev/sheet.sh out.jpg a.png b.png ... (2 columns)
o=$1; shift; n=$#; a=""; for f in "$@"; do a="$a -i $f"; done
r=$(( (n+1)/2 )); ffmpeg -v error -y $a -filter_complex "$(i=0; while [ $i -lt $n ]; do printf '[%s:v]scale=960:-1[v%s];' $i $i; i=$((i+1)); done; i=0; while [ $i -lt $n ]; do printf '[v%s]' $i; i=$((i+1)); done)xstack=inputs=$n:fill=black:layout=$(i=0; while [ $i -lt $n ]; do [ $i -gt 0 ] && printf '|'; [ $((i%2)) = 0 ] && x=0 || x=w0; y=0; j=0; while [ $j -lt $((i/2)) ]; do [ $j = 0 ] && y=h0 || y="$y+h0"; j=$((j+1)); done; printf '%s_%s' $x "$y"; i=$((i+1)); done)" -frames:v 1 -q:v 3 $o
