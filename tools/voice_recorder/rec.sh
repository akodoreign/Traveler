# rec.sh ARGS : waits until the game is closed, then records; goes on by itself after a pause
cd /e/AI/voices; export HF_HOME=E:/AI/voices/hf
for k in $(seq 200); do
  voxcpm/venv/Scripts/python -X utf8 synth_vox.py "$@" >> rec.log 2>&1; r=$?
  [ $r -eq 0 ] && { echo finished >> rec.log; break; }
  [ $r -eq 3 ] || { f=$((f+1)); [ $f -gt 4 ] && { echo "gave up after errors" >> rec.log; break; }; }
  [ -f /e/TravelerStage/scratch/voice/STOP ] && break
  sleep 10
done
