#!/usr/bin/env bash
# Waits for training to finish, then runs everything after it. No Claude needed.
cd "$(dirname "$0")/.."
LOG=overnight.log
echo "[$(date '+%H:%M')] waiting for training to finish" > $LOG
# Tonight: stop after YOLO11n (YOLOv8n is trained another day)
until grep -qE "Traceback|Done: .*yolo11n" train.log; do sleep 15; done
if ! grep -q Traceback train.log; then
  pkill -f scripts/train.py; sleep 3
  rm -rf runs/train/yolov8n
  echo "[$(date '+%H:%M')] YOLO11n done; stopped before YOLOv8n (train it later)" >> $LOG
fi
if grep -q Traceback train.log; then
  echo "[$(date '+%H:%M')] TRAINING FAILED - see train.log" >> $LOG
  osascript -e 'display notification "Training stopped with an error. Ask Claude to check overnight.log." with title "RoadGuard AI" sound name "Basso"'
  exit 1
fi
echo "[$(date '+%H:%M')] training done, running after_training.sh" >> $LOG
if caffeinate -i scripts/after_training.sh >> $LOG 2>&1; then STATUS="All steps finished"; else STATUS="after_training.sh had an error - ask Claude to check overnight.log"; fi
{
  echo "RoadGuard AI - overnight summary ($(date '+%d %b %H:%M'))"
  echo "Status: $STATUS"; echo
  echo "Model comparison:"; cat results/model_comparison.csv 2>/dev/null; echo
  echo "Robustness:"; cat results/robustness.csv 2>/dev/null; echo
  echo "India vs Czech:"; cat results/local_domain.csv 2>/dev/null; echo
  echo "End-to-end test:"; cat results/e2e_report.txt 2>/dev/null; echo
  echo "Online deployment:"; if [ -f deploy/space_url.txt ]; then cat deploy/space_url.txt; else grep -E "SKIPPED|PUBLISH FAILED" $LOG | tail -1; fi; echo
  echo "App model: weights/best.pt"; echo "Charts: results/   Report: docs/RoadGuard_AI_Project_Report.pdf"
} > MORNING_SUMMARY.txt
echo "[$(date '+%H:%M')] $STATUS" >> $LOG
osascript -e "display notification \"$STATUS. Open MORNING_SUMMARY.txt\" with title \"RoadGuard AI\" sound name \"Glass\""
