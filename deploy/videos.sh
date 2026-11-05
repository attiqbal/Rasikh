#!/usr/bin/env bash
# Put the lecture videos on the server, behind the same lock as the app.
#   sudo deploy/videos.sh <folder you uploaded>   copy them in (any layout; see below)
#   sudo deploy/videos.sh status                  how many are in place, and disk space
#
# Accepts the render layout (examutor_<label>_720p.mp4 + examutor_<label>.vtt, in any
# subfolder) or already-renamed <label>.mp4/.vtt, and writes <label>.mp4/.vtt into
# /srv/examutor/videos (override with EXAMUTOR_VIDEO_HOST_DIR in deploy/.env). Only labels in
# content/sat/plans/video_catalogue.json are taken. No restart needed: the app checks the folder
# on each request, so a video shows as ready as soon as its file is there.
source "$(dirname "$0")/lib.sh"
need_root
dest="$( [ -f .env ] && env_value EXAMUTOR_VIDEO_HOST_DIR || true)"
dest="${dest:-/srv/examutor/videos}"
mkdir -p "$dest" && chmod 755 "$dest"

case "${1:-}" in
  status|"")
    echo "Videos in $dest: $(find "$dest" -maxdepth 1 -name '*.mp4' | wc -l) of" \
      "$(python3 -c 'import json,sys; print(sum(len(json.load(open(f))["videos"]) for f in sys.argv[1:]))' \
      "$REPO_DIR/content/sat/plans/video_catalogue.json" "$REPO_DIR/content/sat/videos/video_catalogue_extra.json") ($(du -sh "$dest" | cut -f1))"
    df -h "$dest" | tail -n1 | awk '{print "Disk: " $4 " free of " $2}'
    [ -n "${1:-}" ] || { echo; sed -n '2,4p' "$0"; } ;;
  *)
    src="$1"; [ -d "$src" ] || die "No such folder: $src"
    need=$(du -sm "$src" | cut -f1); free=$(df -Pm "$dest" | awk 'NR==2 {print $4}')
    [ "$free" -gt $((need + 2048)) ] || die "Not enough disk: need ~${need} MB + 2 GB spare, ${free} MB free."
    bash "$REPO_DIR/scripts/videos/import.sh" "$src" "$dest"
    chmod 644 "$dest"/*.mp4 "$dest"/*.vtt 2>/dev/null || true
    echo "Done. They are live now; you can delete the uploaded folder: rm -rf $src"
    bash "$0" status ;;
esac
