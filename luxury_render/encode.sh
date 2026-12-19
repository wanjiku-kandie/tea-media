#!/bin/bash
# usage: enc10.sh in.mp4 music.wav bitrate out.mp4
set -e
in=$1; mus=$2; br=$3; out=$4; tag=$(basename $out .mp4)
ffmpeg -v error -y -i "$in" -i "$mus" -map 0:v -map 1:a -af loudnorm=I=-14:TP=-1.5:LRA=11 -ar 48000 -c:a aac -b:a 256k -c:v copy -shortest mux_$tag.mp4
ffmpeg -v error -y -i mux_$tag.mp4 -c:v libx264 -preset slow -b:v $br -maxrate 12M -bufsize 18M -pix_fmt yuv420p -pass 1 -passlogfile pl_$tag -an -f mp4 /dev/null
ffmpeg -v error -y -i mux_$tag.mp4 -c:v libx264 -preset slow -b:v $br -maxrate 12M -bufsize 18M -pix_fmt yuv420p -pass 2 -passlogfile pl_$tag -c:a copy -movflags +faststart "$out"
echo "$out $(du -m $out | cut -f1)MB"
