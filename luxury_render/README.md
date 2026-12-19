# TLC: "What your lounge collection says about you", luxury cut (hook option B)

Output: `../TLC_LoungePersonalities_Luxury.mp4`, 1080×1920, 30 fps, 44.5 s, music only, about −14 LUFS.

## Timeline (beats of the source track, 124 BPM; 1 beat = 0.483 s)

| Beats | Time | Section | Transition in |
|---|---|---|---|
| 0–6 | 0.0–2.9 s | Hook B: *Tell me where you sit… / …and I'll tell you who you are.* | (open on warm light leak) |
| 6–12 | 2.9–5.8 s | Title: WHAT YOUR *lounge collection* SAYS ABOUT YOU | chairs fade |
| 12–16 | 5.8–7.7 s | Chapter card: The Oak & Cane Collection | feathered vertical wipe |
| 16–24 | 7.7–11.6 s | N°01 The Soft Life (sofa) | dip through cream |
| 24–32 | 11.6–15.5 s | N°02 The Planner (armchair) | dissolve |
| 32–40 | 15.5–19.3 s | N°03 The Grounded One (coffee table) | luma dissolve |
| 40–44 | 19.3–21.3 s | Chapter card: The Brushed Gold Collection | light-leak dissolve |
| 44–52 | 21.3–25.1 s | N°04 The Main Character (sofa, gold sheen) | feathered horizontal wipe |
| 52–60 | 25.1–29.0 s | N°05 The Icon (armchair, gold sheen) | zoom-through |
| 60–68 | 29.0–32.9 s | N°06 The Dreamer (coffee table, gold sheen) | reflection bloom |
| 68–72 | 32.9–34.8 s | EVERY PIECE *has a personality.* | dissolve + leak (music returns) |
| 72–76 | 34.8–36.7 s | YOUR EVENT *should too.* | zoom-through |
| 76–84 | 36.7–40.6 s | Polaroid recap + *Let's curate yours.* | dip through cream |
| 84–92 | 40.6–44.5 s | Brand end card + ENQUIRE ON WHATSAPP | long dissolve |

Every transition is centred on a beat. There are no hard cuts and no sound effects.

## Rebuild
1. Make the slow-motion clips: `make_slowmo_clips.sh` (set `SRC` and `OUT`).
2. Audio: `python3 audio.py SRC.mp4 music.wav`. The audio is the source reel's own track, re-sequenced on its beat grid.
3. Video: `python3 render.py SRC.mp4 CLIPDIR FONTDIR video.mp4`.
4. Mux the video and music with `loudnorm=I=-14:TP=-1.5:LRA=11`, then encode in two passes at 9 Mbps.

The renderer adds the finishing in code: grade, halation, vignette, grain, light leaks, gold sheen and type.

Fonts (SIL Open Font License): Instrument Serif and Poppins, from google/fonts.

## Brand-type version: `../TLC_LoungePersonalities_Luxury_BrandType.mp4`
This is the same cut with new type only, rendered by `render_brandtype.py`.
- **Font:** all on-screen text is set in **Figtree** (SIL OFL; included here as `Figtree.ttf`), weights 400–800, with tight tracking. Figtree is the closest open-licence match to the wordmark in the Lounge Collective logo. If you have the logo's original font file, swap it in through the `F_*` constants.
- **Colours:** black (#141312) with two metallic gold gradients:
  - **antique gold** on the cream backgrounds;
  - **champagne gold**, with a soft shadow, over footage.
- **Gold accents:** "sit…", "who you are.", *lounge*, "YOU", "Collection", the N° numbers, the six personality names, "has a personality." / "should too.", "yours.", and ENQUIRE ON WHATSAPP.

## Glass-caption version: `../TLC_LoungePersonalities_Luxury_Glass.mp4`
This is the brand-type version with new captions, rendered by `render_glass.py`.
- **No numbering:** each caption reads COLLECTION · PIECE, then the name, then the traits.
- **Frosted-glass card:** the solid cream band is replaced by a card with rounded corners, a fine white edge and a soft shadow. The frost is a blurred, cream-tinted mirror of the scene just above the card, so the source's burned-in labels never show through.
- **Legible gold:** the names and the closing lines sit on the glass in Figtree ExtraBold, with a deeper antique-gold gradient.

## Minimal version: `../TLC_LoungePersonalities_Luxury_Minimal.mp4`
This version is rendered by `render_minimal.py` from clips that `delabel.py` has cleaned.
- **No numbering:** the chapter cards read "The Oak & Cane Collection" and "The Brushed Gold Collection".
- **No caption boxes:** names are in soft champagne gold and descriptions in white (Figtree), with only a diffuse shadow.
- **Caption timing:** each caption enters about 0.25 s into its shot, holds for about 3 s, then fades out completely before the transition.
- **Label removal:** the source's burned-in labels are painted out by `delabel.py`, using OpenCV Telea inpainting plus texture borrowed from below each label. The fill is clean over carpet and upholstery. A soft smudge remains on the gold lattice tables and the coffee-table slats. Clean source exports would remove it.

## Final versions (client-ready)
| File | Music | Length |
|---|---|---|
| `../TLC_LoungePersonalities_Final_OriginalMusic.mp4` | source reel track, 124 BPM | 44.5 s |
| `../TLC_LoungePersonalities_Final_NewMusic.mp4` | original instrumental generated with vidIQ (royalty-free), 120 BPM | 48.0 s |

Both are rendered by `render_final.py`. Changes from the minimal version:
- larger recap polaroids;
- larger hook chairs, with their cut-out background matched to the paper;
- captions moved up, clear of Instagram's username and caption overlay.

To render the new-music version: `BPM=119.95 END_BEAT=96 python3 render_final.py ...`, with audio from `audio_newtrack.py new_track_120bpm.mp3 music.wav`. `beat.py` measures a track's tempo, first-beat offset and per-beat energy.

## Platform versions (new 120 BPM track, 48 s)
| File | Size | For |
|---|---|---|
| `../TLC_LoungePersonalities_Final_NewMusic.mp4` | 1080×1920 | Instagram Reels (master) |
| `../TLC_LoungePersonalities_Feed_1x1.mp4` | 1080×1080 | Instagram/Facebook feed, square |
| `../TLC_LoungePersonalities_Feed_3x4.mp4` | 1080×1440 | Instagram feed, the new 3:4 grid size |
| `../TLC_LoungePersonalities_TikTok_9x16.mp4` | 1080×1920 | TikTok: captions clear of the right-hand buttons and bottom caption area |
| `../TLC_LoungePersonalities_Story_9x16.mp4` | 1080×1920 | Stories: captions clear of the top ~250 px and bottom ~340 px |

All five are rendered by `render_formats.py`: `FMT=reel|tiktok|story|square|feed34 BPM=119.95 END_BEAT=96 python3 render_formats.py SRC CLIPDIR FONTDIR OUT`.
- **Per-format layout:** every format has its own layout (`LAY`), not a crop of the 9:16 master.
- **Footage framing:** each shot is re-framed per format (`WIN`).
- **End card:** in the shorter formats, the brand card is scaled whole so all contact details stay visible.

## Label patches removed (all versions)

The source footage has "1 Oak & Cane" / "2 Brushed Gold" labels burned in (x 64–717, y 1400–1553). Earlier cuts painted them out, which left a soft, blurry patch that read as a glass caption box. This version removes every patch:

- **Coffee table (The Grounded One), Planner armchair:** `plate_fill.py` matches each frame to the source's split-screen footage of the same piece (SIFT + RANSAC homography) and fills the label area with that real footage.
- **Soft Life sofa:** the inpainted fill over plain carpet (`delabel.py`) was already clean and is kept.
- **Gold pieces and both closing shots:** reframed in `render_formats.py` (`frame_safe`) to use only the picture above y 1392, so nothing is painted. The frame is right-anchored so the corner logo stays whole; the 9:16 versions get a gentle 1.38× push-in on these shots.

Render: `FMT=reel|square|feed34|tiktok|story BPM=119.95 END_BEAT=96 python3 render_formats.py SRC clips4 fonts out.mp4 previews/` (leave out BPM / END_BEAT for the original track). Encode: `encode.sh render.mp4 music.wav <bitrate> final.mp4`.

## Planner armchair seam fix

The clean-plate fill on the Planner armchair left a visible lighter rectangle on the seat: the split-screen footage is shot from a different angle, so it never quite lined up. `seg_fill.py` replaces it for that clip. Nothing foreign is pasted in. It finds the cushion's edge just above and below the label in every frame, then fills the cushion side only from cushion pixels and the carpet/wood side only from those, with a soft edge between them. A full-resolution correction matches every border pixel, and faint real fabric grain is added. The result is checked to be steadier frame to frame than the surrounding footage.
