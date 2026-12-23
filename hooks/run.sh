#!/bin/sh
# Finds a working Python (python3 or python) and runs the hook. Without Python it does nothing.
for p in python3 python; do
  if "$p" -c "" >/dev/null 2>&1; then exec "$p" "$(dirname "$0")/tf_hooks.py" "$@"; fi
done
exit 0
