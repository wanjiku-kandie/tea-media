mk(){ ffmpeg -v error -y -ss $2 -t $3 -i "$SRC" -an -vf "setpts=$4*PTS,minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1" -c:v libx264 -crf 12 -preset fast $OUT/clips2/$1.mp4; echo done $1; }
mk oak_sofa 4.0 0.75 4.0 & mk gold_sofa 5.02 0.72 4.15 & mk oak_arm 7.85 0.8 3.75 & mk gold_arm 8.92 0.7 4.25 & wait
mk oak_table 11.72 0.8 3.75 & mk gold_table 12.72 0.7 4.25 & mk hero_tree 16.55 0.75 2.7 & mk hero_gold 17.55 0.75 2.7 & wait
