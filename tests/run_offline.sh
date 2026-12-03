#!/usr/bin/env bash
# Execute only on a disposable Linux runner; never fall back without isolation.
set -euo pipefail
repo="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
python="${RUNNER_TEMP:?}/test-venv/bin/python"
reports="$RUNNER_TEMP/portable-reports"
mkdir -p "$reports"
sha="$(git -C "$repo" rev-parse HEAD)"
outer_net="$(readlink /proc/self/ns/net)"
uid="$(id -u)"
gid="$(id -g)"
test "$uid" -ne 0
for seed in 1 42 12345; do
  isolated="$(mktemp -d "$RUNNER_TEMP/portable-$seed-XXXXXX")"
  mkdir -p "$isolated/home" "$isolated/tmp" "$isolated/cache" "$isolated/data" "$isolated/config"
  # The Python preflight executes before building, pytest collection or application imports.
  # tee's status must never conceal the actual isolated process's failure (pipefail).
  sudo -n unshare --net -- setpriv \
    --reuid="$uid" --regid="$gid" --clear-groups \
    --bounding-set=-all --no-new-privs \
    env -i PATH="$(dirname "$python"):/usr/bin:/bin" \
      HOME="$isolated/home" TMPDIR="$isolated/tmp" \
      XDG_CACHE_HOME="$isolated/cache" XDG_DATA_HOME="$isolated/data" XDG_CONFIG_HOME="$isolated/config" \
      LANG=C.UTF-8 TZ=UTC USERNAME=unit-test USERDOMAIN=unit-test \
      PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED="$seed" PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 \
      EXPECTED_SHA="$sha" OUTER_NET_NS="$outer_net" \
      "$python" -I -B "$repo/tests/offline_runner.py" "$seed" "$reports" \
      2>&1 | tee "$reports/seed-$seed.log"
  rm -rf -- "$isolated"
done
