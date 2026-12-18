# Plan B render: how this video was built

Rebuilds `TLC_PickASide_PlanB.mp4` from the original reel (`TLC_Exhibition_Reel_-_v10_Pick_a_side_-_Oak_or_Gold_Full_HD.mp4`).

1. `make_slowmo_clips.sh` cuts six 0.65–0.75 s hero shots and slows them to ~2 s with optical-flow interpolation (ffmpeg `minterpolate`). Edit the source path at the top of the script first.
2. `render.py SRC clips/ fonts/ out_video.mp4` composites every frame (text, chips, sunburst, polaroids, search bar, whip blurs) on the original's 124 BPM grid (1 beat = 14.5 frames).
3. `audio.py SRC out.wav` re-sequences the original reel's own music to the new structure and adds synthesised SFX.
4. Mux: `ffmpeg -i out_video.mp4 -i out.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -shortest final.mp4`

Fonts (SIL Open Font License, from github.com/google/fonts): Poppins Black / ExtraBold / SemiBold / Medium, and Instrument Serif Italic. They stand in for the brand's own typefaces; swap in the real ones if you have the font files.
