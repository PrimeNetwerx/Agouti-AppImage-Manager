#!/bin/sh
set -eu

R="https://raw.githubusercontent.com/PrimeNetwerx/Agouti-AppImage-Manager/main"
mkdir -p "$HOME/Applications" "$HOME/.local/share/icons/hicolor/128x128/apps" "$HOME/.local/share/applications"

curl -fsSL "$R/assets/agm.png" -o "$HOME/.local/share/icons/hicolor/128x128/apps/agouti-manager.png"
curl -fsSL "$R/agm.py" -o "$HOME/Applications/agm.py" && chmod +x "$HOME/Applications/agm.py"
curl -fsSL "$R/assets/agouti-agm.desktop" -o "$HOME/.local/share/applications/agouti-agm.desktop"

gtk-update-icon-cache -q -t "$HOME/.local/share/icons/hicolor" 2>/dev/null || true
update-desktop-database -q "$HOME/.local/share/applications" 2>/dev/null || true

echo "Setup complete. You can now launch the Agouti AppImage Manager from your application menu."
