#!/usr/bin/env bash
set -e
cd -- "$(dirname -- "$0")"
if ! command -v python3 >/dev/null 2>&1; then
  echo 'Instala Python 3.11 o posterior. En Pop!_OS/Ubuntu necesitas tambien python3-venv.'
  exit 1
fi
exec python3 iniciar.py "$@"
