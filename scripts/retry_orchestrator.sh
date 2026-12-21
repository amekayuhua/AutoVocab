#!/bin/bash
# Optional Bash helper for retrying pending uploads (run from project root).
# Re-runs main.py --push-only every 10 seconds, up to 10 times, with a 403
# circuit breaker and a final temp.txt state report.
# Usage: bash scripts/retry_orchestrator.sh [/path/to/project/root]
set -u
ROOT="${1:-$(pwd)}"
cd "$ROOT" || { echo "cannot cd to $ROOT"; exit 1; }

VENV_PY=".venv/Scripts/python.exe"   # Windows-created venv: use Scripts/python.exe (WSL interop); .venv/bin/python does NOT exist
PUSHER="main.py"
MAX_RETRIES=10
LOG=/tmp/pusher_log.txt

retry=0
while [ -f output/temp.txt ]; do
  retry=$((retry+1))
  if [ "$retry" -gt "$MAX_RETRIES" ]; then
    echo "=== RETRY_LIMIT_REACHED: exceeded $MAX_RETRIES retries ==="
    break
  fi
  echo "=== RETRY $retry / $MAX_RETRIES : sleeping 10s ==="
  sleep 10
  echo "=== RUN $retry ==="
  PYTHONIOENCODING=utf-8 "$VENV_PY" "$PUSHER" --push-only > "$LOG" 2>&1
  rc=$?
  echo "exit_code=$rc"
  # 403 circuit breaker — stop everything immediately
  if grep -q "403" "$LOG"; then
    echo "=== 403_FORBIDDEN_DETECTED: CIRCUIT BREAKER — stopping all retries ==="
    iconv -f GBK -t UTF-8 "$LOG" 2>/dev/null || cat "$LOG"
    break
  fi
  # Decode GBK logs (Windows python.exe prints GBK even with PYTHONIOENCODING=utf-8)
  iconv -f GBK -t UTF-8 "$LOG" 2>/dev/null || cat "$LOG"
done

echo "=== FINAL STATE ==="
if [ -f output/temp.txt ]; then
  echo "temp.txt STILL EXISTS with $(wc -c < output/temp.txt) bytes — unsynced entries remain for next run"
  echo "remaining entries:"
  PYTHONIOENCODING=utf-8 "$VENV_PY" -c "import json; d=json.load(open('output/temp.txt',encoding='utf-8')); print(len(d)); [print('-',k) for k in d]" 2>/dev/null | tr -d '\r'
else
  echo "temp.txt REMOVED — pipeline complete"
fi
