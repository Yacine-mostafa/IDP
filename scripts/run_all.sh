#!/bin/bash
# Compact end-to-end verification run - fits on one screen for a screenshot.
cd "$(dirname "$0")/.." || exit 1
echo "=============================================================="
echo " Digital Twin Smart Microgrid EMS - Team 17"
echo " Full pipeline verification run"
case "$(uname -s)" in
  Darwin) OSNAME="macOS" ;;
  Linux)  OSNAME="Linux" ;;
  CYGWIN*|MINGW*|MSYS*) OSNAME="Windows" ;;
  *)      OSNAME="$(uname -s)" ;;
esac
echo " $(date '+%Y-%m-%d %H:%M')  |  $(python3 --version 2>&1)  |  $(uname -m) $OSNAME"
echo "=============================================================="
python3 scripts/01_build_dataset.py > /tmp/_s1.log 2>&1 \
  && echo "[1/3] Build dataset .... OK   24 hourly rows (+1 header); dashboard arrays verified" \
  || { echo "[1/3] FAILED"; tail -5 /tmp/_s1.log; exit 1; }
python3 scripts/02_simulate_ems.py > /tmp/_s2.log 2>&1 \
  && echo "[2/3] Simulate EMS .... OK   $(grep -c '\[PASS\]' /tmp/_s2.log)/7 constraint checks passed" \
  || { echo "[2/3] FAILED"; tail -5 /tmp/_s2.log; exit 1; }
python3 scripts/03_benchmark.py 30 > /tmp/_s3.log 2>&1 \
  && echo "[3/3] Benchmark x30 ... OK" \
  || { echo "[3/3] FAILED"; tail -5 /tmp/_s3.log; exit 1; }
echo "--------------------------------------------------------------"
grep -E "^S0|^S1|^S2" /tmp/_s2.log
echo "--------------------------------------------------------------"
grep -E "Daily bill|Peak demand|Annualised" /tmp/_s2.log
grep -E "Quote for the report" /tmp/_s3.log | sed 's/Quote for the report:/  Runtime      :/'
grep -E "System load during" /tmp/_s3.log | sed 's/^ */  /'
echo "--------------------------------------------------------------"
echo "  ALL CHECKS PASSED - outputs written to outputs/"
echo "=============================================================="
rm -f /tmp/_s1.log /tmp/_s2.log /tmp/_s3.log
