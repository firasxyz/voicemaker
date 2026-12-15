#!/usr/bin/env bash
# run_gate.sh <N>: runs every acceptance script for gates 0..N, in order.
# Gates are cumulative, so passing gate N proves gates 0..N-1 still pass.
# Each script exits 0 on pass. The first failure stops the run.
set -u
N="${1:?usage: run_gate.sh <gate number>}"
cd "$(dirname "$0")/../.."
g=0
while [ "$g" -le "$N" ]; do
  found=0
  for s in tests/acceptance/gate"$g"/*.sh; do
    [ -e "$s" ] || continue
    found=1
    echo "== gate $g: $(basename "$s")"
    bash "$s" || { echo "FAILED: gate $g, $(basename "$s")"; exit 1; }
  done
  [ "$found" -eq 1 ] || { echo "FAILED: gate $g has no acceptance scripts"; exit 1; }
  g=$((g+1))
done
echo "GATES 0..$N: ALL PASSED"
