mk(){ ffmpeg -v error -y -ss $2 -t $3 -i "/root/.claude/uploads/b2966091-f224-543b-ac46-3f172a3e4b96/17652229-TLC_Exhibition_Reel_-_v10_Pick_a_side_-_Oak_or_Gold_Full_HD.mp4" -an -vf "setpts=$4*PTS,minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1" -c:v libx264 -crf 12 -preset fast /tmp/claude-0/s/987488993001/scratchpad/clips/$1.mp4; echo done $1; }
mk oak_sofa 4.0 0.75 2.7 & mk gold_sofa 5.05 0.7 2.9 & wait
mk oak_arm 7.85 0.75 2.7 & mk gold_arm 8.95 0.65 3.1 & wait
mk oak_table 11.75 0.75 2.7 & mk gold_table 12.75 0.65 3.1 & wait
