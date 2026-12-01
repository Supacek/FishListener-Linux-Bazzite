#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"

# Match the system ydotool service socket when the app is launched from KDE.
if [[ -z "${YDOTOOL_SOCKET:-}" && -S /tmp/.ydotool_socket ]]; then
  export YDOTOOL_SOCKET=/tmp/.ydotool_socket
fi

if ! python3 -c 'import tkinter' >/dev/null 2>&1; then
  echo "Chybí Tkinter. Na Bazzite doinstaluj: sudo rpm-ostree install python3-tkinter a restartuj."
  read -r -p "Enter pro zavření…" _ || true
  exit 1
fi

if [[ ! -d .venv ]]; then
  python3 -m venv .venv
fi
if ! .venv/bin/python -c 'import numpy' >/dev/null 2>&1; then
  echo "Instaluji NumPy do lokální složky aplikace…"
  .venv/bin/python -m pip install 'numpy>=1.26,<3'
fi
exec .venv/bin/python app.py
