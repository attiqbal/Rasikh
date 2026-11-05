#!/usr/bin/env bash
# Copy rendered lecture videos into web/public/videos so a dev box can play them.
#
#   scripts/videos/import.sh <folder with the rendered videos> [destination folder]
#
# The destination defaults to web/public/videos (dev box). The private server passes its own
# folder (deploy/videos.sh).
#
# Accepts the render layout (examutor_<label>_720p.mp4 and examutor_<label>.vtt, in any
# subfolder) and writes <label>.mp4 and <label>.vtt, the names the app asks for. Only labels in
# content/sat/plans/video_catalogue.json and videos/video_catalogue_extra.json are copied (the vertical
# 9:16 cuts are for social, not the app, and are not copied). The folder is git-ignored: video files never
# go in the repo. Then run scripts/dev.sh restart; the app shows these videos as ready and
# every other video as "coming".
set -euo pipefail
src="${1:?Usage: scripts/videos/import.sh <folder with the rendered videos>}"
root="$(cd "$(dirname "$0")/../.." && pwd)"
dest="${2:-$root/web/public/videos}"
mkdir -p "$dest"
labels="$(python3 -c 'import json,sys; [print(v["label"]) for f in sys.argv[1:] for v in json.load(open(f))["videos"]]' \
  "$root/content/sat/plans/video_catalogue.json" "$root/content/sat/videos/video_catalogue_extra.json")"
copied=0; missing=()
for label in $labels; do
  mp4="$(find "$src" -type f \( -name "examutor_${label}_720p.mp4" -o -name "${label}.mp4" \) | sort | tail -n 1)"
  if [ -z "$mp4" ]; then missing+=("$label"); continue; fi
  install -m 0644 "$mp4" "$dest/$label.mp4"
  vtt="$(find "$src" -type f \( -name "examutor_${label}.vtt" -o -name "${label}.vtt" \) | sort | tail -n 1)"
  [ -n "$vtt" ] && install -m 0644 "$vtt" "$dest/$label.vtt"
  copied=$((copied + 1))
done
echo "Copied $copied videos to $dest"
if [ "${#missing[@]}" -gt 0 ]; then
  echo "Not found (${#missing[@]}): ${missing[*]}"
fi
