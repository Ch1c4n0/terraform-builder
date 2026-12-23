#!/bin/sh
# Acha um Python que funcione (python3 ou python) e roda o hook. Sem Python, não atrapalha.
for p in python3 python; do
  if "$p" -c "" >/dev/null 2>&1; then exec "$p" "$(dirname "$0")/tf_hooks.py" "$@"; fi
done
exit 0
