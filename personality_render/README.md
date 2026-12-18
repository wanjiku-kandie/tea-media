# "What your lounge collection says about you 😉": personality reel build

Output: `../TLC_LoungePersonalities.mp4` (34.8 s, 1080×1920, 30 fps; music only, no SFX; normalised to about −14 LUFS).
Every cut lands on the original track's beat grid (124 BPM, 1 beat = 14.5 frames).

| Beats | Time | Section |
|---|---|---|
| 0–8 | 0–3.9 s | Hook: WHAT YOUR **LOUNGE** COLLECTION SAYS ABOUT YOU 😉 |
| 8–10 | 3.9–4.8 s | "Meet the OAK & CANE collection" (groove kicks in) |
| 10–28 | 4.8–13.5 s | The Soft Life (sofa) · The Planner (armchair) · The Grounded One (coffee table) |
| 28–30 | 13.5–14.5 s | "Meet the BRUSHED GOLD collection" |
| 30–48 | 14.5–23.2 s | The Main Character (sofa) · The Icon (armchair) · The Dreamer (coffee table, over the bass drop-out) |
| 48–56 | 23.2–27.1 s | EVERY PIECE HAS A PERSONALITY. / YOUR EVENT SHOULD TOO. (groove returns) |
| 56–62 | 27.1–30.0 s | Six personality polaroids + "Let's curate yours. 😉" |
| 62–72 | 30.0–34.8 s | Brand end card (Curate your lounge · URL · WhatsApp · IG) |

Rebuild:
1. `SRC=<original reel .mp4> OUT=<clip dir> bash make_slowmo_clips.sh`: 8 optical-flow slow-motion takes.
2. `python3 render.py $SRC $OUT <fonts dir> emoji_wink.png video.mp4`
3. `python3 audio.py $SRC music.wav`: the reel's own track re-sequenced (src beats 0–36, 28–36, 36–40, 40–64).
4. `ffmpeg -i video.mp4 -i music.wav -map 0:v -map 1:a -c:v copy -af loudnorm=I=-14:TP=-1.5 -c:a aac -b:a 256k final.mp4`

Fonts (SIL OFL, github.com/google/fonts): Poppins Black/SemiBold, Instrument Serif Italic. They stand in for the brand's own typefaces.
Emoji: Twemoji 1f609 © Twitter/X and contributors, CC-BY 4.0 (github.com/jdecked/twemoji).
