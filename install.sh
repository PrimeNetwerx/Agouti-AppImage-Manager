#!/bin/sh
#curl -fsSL https://raw.githubusercontent.com/PrimeNetwerx/Agouti-AppImage-Manager/main/install.sh | sh
set -eu

R="https://raw.githubusercontent.com/PrimeNetwerx/Agouti-AppImage-Manager/main"
mkdir -p "$HOME/.local/bin" "$HOME/.local/share/icons/hicolor/128x128/apps" "$HOME/.local/share/applications"

curl -fsSL "$R/assets/agouti-manager.png" -o "$HOME/.local/share/icons/hicolor/128x128/apps/agouti-manager.png"
curl -fsSL "$R/agouti-manager.py" -o "$HOME/.local/bin/agouti-manager.py" && chmod +x "$HOME/.local/bin/agouti-manager.py"
curl -fsSL "$R/assets/agouti-manager.desktop" -o "$HOME/.local/share/applications/agouti-manager.desktop"

gtk-update-icon-cache -q -t "$HOME/.local/share/icons/hicolor" 2>/dev/null || true
update-desktop-database -q "$HOME/.local/share/applications" 2>/dev/null || true

echo
echo "Installation complete. You can now launch the Agouti AppImage Manager from your application menu."
echo
