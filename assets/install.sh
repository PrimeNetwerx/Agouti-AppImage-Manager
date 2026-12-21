#!/usr/bin/env bash
set -euo pipefail

R="https://raw.githubusercontent.com/primenetwerx/Agouti-Package-Manager/main"
fetch() { command -v curl >/dev/null 2>&1 && curl -fsSL "$1" -o "$2" || wget -qO "$2" "$1"; }

mkdir -p "$HOME/Applications" "$HOME/.local/share/icons/hicolor/128x128/apps" "$HOME/.local/share/applications"
fetch "$R/assets/agm.png" "$HOME/.local/share/icons/hicolor/128x128/apps/agouti-manager.png"
fetch "$R/agm.py" "$HOME/Applications/agm.py" && chmod +x "$HOME/Applications/agm.py"
fetch "$R/assets/agouti-agm.desktop" "$HOME/.local/share/applications/agouti-agm.desktop"

command -v gtk-update-icon-cache >/dev/null 2>&1 && gtk-update-icon-cache -q -t "$HOME/.local/share/icons/hicolor" || true
command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database -q "$HOME/.local/share/applications" || true
nohup python3 "$HOME/Applications/agm.py" >/dev/null 2>&1 &
