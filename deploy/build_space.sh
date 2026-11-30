#!/usr/bin/env bash
# Assemble a ready-to-push Hugging Face Space folder in deploy/space/
set -e
cd "$(dirname "$0")/.."
[ -f weights/best.pt ] || { echo "weights/best.pt missing: finish training first"; exit 1; }
OUT=deploy/space; rm -rf "$OUT"; mkdir -p "$OUT/weights" "$OUT/scripts"
cp -R app.py roadguard templates static "$OUT/"
cp scripts/seed_demo.py "$OUT/scripts/"
cp weights/best.pt "$OUT/weights/"
cp deploy/Dockerfile deploy/requirements.txt "$OUT/"
cp deploy/README_SPACE.md "$OUT/README.md"
mkdir -p "$OUT/uploads"
find "$OUT" -name __pycache__ -prune -exec rm -rf {} +
echo "Space ready in $OUT ($(du -sh $OUT | cut -f1))"
echo "Push: cd $OUT && git init && git lfs install && git lfs track '*.pt' && git add . && git commit -m 'RoadGuard AI' && git remote add origin https://huggingface.co/spaces/<user>/roadguard-ai && git push -u origin main"
