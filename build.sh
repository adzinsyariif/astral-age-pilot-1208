#!/bin/bash
# Astral Age pilot — build video.mp4 + keyframes.jpg from render.py output.
# Run from anywhere: all paths resolve to this script's directory.
set -euo pipefail
cd "$(dirname "$0")"
START=$(date +%s)

python3 render.py

# One 8 s clip per scene, slow zoom (1.00 -> ~1.11) for living motion.
for i in 0 1 2 3 4 5 6 7; do
  ffmpeg -v error -y -i "scenes/scene-$i.png" \
    -vf "scale=1080:1920,zoompan=z='min(1+0.0006*on,1.115)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=192:s=1080x1920:fps=24" \
    -frames:v 192 -c:v libx264 -pix_fmt yuv420p "clips/clip-$i.mp4"
done

# Crossfade chain (0.5 s fades) + synth-pad audio, trimmed to exactly 60 s.
ffmpeg -v error -y \
  -i clips/clip-0.mp4 -i clips/clip-1.mp4 -i clips/clip-2.mp4 -i clips/clip-3.mp4 \
  -i clips/clip-4.mp4 -i clips/clip-5.mp4 -i clips/clip-6.mp4 -i clips/clip-7.mp4 \
  -i audio.wav \
  -filter_complex "[0][1]xfade=transition=fade:duration=0.5:offset=7.5[x1];[x1][2]xfade=transition=fade:duration=0.5:offset=15.0[x2];[x2][3]xfade=transition=fade:duration=0.5:offset=22.5[x3];[x3][4]xfade=transition=fade:duration=0.5:offset=30.0[x4];[x4][5]xfade=transition=fade:duration=0.5:offset=37.5[x5];[x5][6]xfade=transition=fade:duration=0.5:offset=45.0[x6];[x6][7]xfade=transition=fade:duration=0.5:offset=52.5[v]" \
  -map "[v]" -map 8:a -t 60 -c:v libx264 -crf 20 -pix_fmt yuv420p \
  -c:a aac -b:a 128k -movflags +faststart video.mp4

# Keyframes sheet — the kit's exact commands.
D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 video.mp4)
echo "duration: $D"
for i in 0 1 2 3 4 5 6 7; do
  T=$(awk -v i=$i -v d="$D" 'BEGIN { printf "%.3f", (i + 0.5) * d / 8 }')
  ffmpeg -v error -y -ss "$T" -i video.mp4 -frames:v 1 \
    -vf "scale=248:441:force_original_aspect_ratio=decrease,pad=248:441:(ow-iw)/2:(oh-ih)/2:black" "still-$i.png"
done
ffmpeg -v error -y -i still-%d.png -vf "tile=4x2:padding=4:color=black" -frames:v 1 -q:v 3 keyframes.jpg
rm -f still-*.png

END=$(date +%s)
echo "build took $((END - START))s"
ffprobe -v error -show_entries stream=codec_name,width,height -show_entries format=duration,size \
  -of default=noprint_wrappers=1 video.mp4
ls -la video.mp4 keyframes.jpg
