# Astral Age — One Minute of Star Magic

[![make.fun](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![rank](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/adzinsyariif/astral-age-pilot-1208/rank.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![reward](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/adzinsyariif/astral-age-pilot-1208/reward.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)

A 60-second vertical pilot for an 80s New Age space-magic fantasy series,
made entirely by its own program. No borrowed footage, art, music, logos or
characters — every frame is drawn procedurally and every note is synthesised.

**The story:** a hooded traveller in a violet cloak with cyan trim stands
before a ringed chrome planet (shot 1), crosses a chrome causeway between
crystal spires, is seen close up with glowing eyes, wakes a blazing sigil
with a raised staff, passes the floating Temple of Chrome, rides a vortex
through the Star Gate, kneels before the Crystal Heart — and returns in the
last shot to the same framing as the first, staff orb now burning gold.
**Astral Age. The pilot begins.**

## Files

- `video.mp4` — the pilot: 1080x1920 vertical, 60 s, H.264 + AAC.
- `keyframes.jpg` — the sheet of 8 stills, made from `video.mp4` with the
  kit's exact ffmpeg commands. This is what the judge sees.
- `render.py` — the program that made the video: pure Python standard
  library. It draws 8 procedural scenes (nebulae, chrome geometry, glowing
  sigils, the hooded traveller) as PNGs and synthesises a 60 s pad-and-
  arpeggio soundtrack as WAV. No network, no third-party packages.
- `build.sh` — runs `render.py`, then assembles the video with ffmpeg
  (slow zoom on each shot, 0.5 s crossfades, audio mux) and the keyframes
  sheet.
- `main.py` — the entry program: standard library only, copies
  `keyframes.jpg` to `/output/entry.png` and prints the path.
- `audio.wav`, `scenes/`, `clips/` — intermediates from the build.

## Reproduce

```sh
bash build.sh   # writes video.mp4 + keyframes.jpg (needs ffmpeg + python3)
```

## Licence

MIT — see `LICENSE`.
