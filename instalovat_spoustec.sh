#!/usr/bin/env bash
set -euo pipefail
APP_DIR="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
mkdir -p "$HOME/.local/share/applications"
cat > "$HOME/.local/share/applications/fish-listener-linux.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Fish Listener Linux
Comment=Automatické rybaření pro Linux
Exec=$APP_DIR/spustit.sh
Path=$APP_DIR
Icon=$APP_DIR/assets/fish.ico
Terminal=false
Categories=Game;Utility;
EOF
chmod +x "$HOME/.local/share/applications/fish-listener-linux.desktop"
update-desktop-database "$HOME/.local/share/applications" >/dev/null 2>&1 || true
echo "Spouštěč je přidaný do nabídky aplikací KDE."
