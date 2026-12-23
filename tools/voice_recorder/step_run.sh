#!/bin/bash
# step_run.sh : records every line with the full Step-Audio-EditX; waits while the game is open, goes on after a stop
S=/e/TravelerStage/scratch; cd /e/AI/voices/stepx; export HF_HUB_OFFLINE=1
f=0; while true; do
  echo "voices: full model, all lines" > $S/GPU_BUSY
  venv/Scripts/python -X utf8 big.py E:/TravelerStage/scratch/voice/step_jobs.json E:/TravelerStage/scratch/voice/out_step >> $S/voice/step.log 2>&1; r=$?; rm -f $S/GPU_BUSY
  [ $r -eq 0 ] && { echo "ALL DONE" >> $S/voice/step.log; break; }
  [ -f $S/voice/STOP ] && { echo "stopped" >> $S/voice/step.log; break; }
  [ $r -eq 3 ] || { f=$((f+1)); [ $f -gt 12 ] && { echo "GAVE UP" >> $S/voice/step.log; break; }; }
  sleep 15
done
