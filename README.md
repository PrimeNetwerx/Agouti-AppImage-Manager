# Agouti Package Manager

**A lightweight, single-file Python/GTK3 GUI for managing AppImages with AM and AppMan.**

![Agouti Package Manager Icon](assets/agm.png)

![Agouti Package Manager Screenshot](assets/screenshot.png)

---

## Why "Agouti"?

The agouti—the small, nimble cousin of the capybara—is known for moving fast, traveling light, and caching seeds across the forest floor so new life can grow. **Agouti Package Manager** (`agm.py`) follows that same philosophy: it stays out of your way, organizes your AppImages cleanly, and keeps your system snappy.

Originally built for **Agouti Linux** (formerly [PrimeNetwerx Linux](https://github.com/PrimeNetwerx/PrimeNetwerxLinux)), it was created as a simpler, faster alternative to heavier tools like AM-GUI—bringing a familiar, classic **Synaptic-style** workflow to modern AppImage management.

---

## Highlights

- **Single-File & Lightweight:** One self-contained Python/GTK3 script (`agm.py`) with no bloated frameworks, no `zenity`, and no `yad`.
- **Classic Synaptic-Style Interface:** Three-pane layout with category filtering, search (`Ctrl+F`), checkboxed installs/removals, undo (`Ctrl+Z`), staged apply confirmation (`Ctrl+Y`), and clickable screenshot previews.
- **Built for AM & AppMan:** Switch between [AppMan](https://github.com/ivan-hc/AppMan) (user-level, typically `~/Applications`) and [AM](https://github.com/ivan-hc/AM) (system-wide), with interactive PTY terminal support for prompts and upgrades (`Ctrl+U`).
- **Dual Catalog & Self-Update:** Supports website category discovery from [Portable Linux Apps](https://portable-linux-apps.github.io) or CLI `-l` caching, plus GitHub self-update checks.
- **Cross-Distro Ready:** Developed for Agouti Linux and tested on standard desktop distributions like CachyOS and Linux Mint.

---

## Requirements

- **Python 3** (pre-installed on most Linux distributions)
- **GTK 3 / PyGObject** (`python3-gi` on Debian/Ubuntu/Mint, `python-gobject` on Arch/CachyOS)
- **Optional image decoders:** Pillow (`PIL`), `ffmpeg`, or ImageMagick (`magick`/`convert`) for `.avif`/`.webp` icon and screenshot fallbacks.

> **Note on AM & AppMan:** Neither is a strict prerequisite before launching. Settings includes engine selection and an installer flow via `AM-INSTALLER` if you don't already have one set up.

---

### Quick Start

Install `agm.py`, its icon, and its desktop launcher in one command, then launch it:

```bash
bash -c 'set -e; R="https://raw.githubusercontent.com/primenetwerx/Agouti-Package-Manager/main"; fetch() { if command -v curl >/dev/null 2>&1; then curl -fsSL "$1" -o "$2"; else wget -qO "$2" "$1"; fi; }; mkdir -p "$HOME/Applications" "$HOME/.local/share/icons/hicolor/128x128/apps" "$HOME/.local/share/applications"; fetch "$R/agm.py" "$HOME/Applications/agm.py"; fetch "$R/assets/agm.png" "$HOME/.local/share/icons/hicolor/128x128/apps/agouti-manager.png"; fetch "$R/assets/agouti-agm.desktop" "$HOME/.local/share/applications/agouti-agm.desktop"; chmod +x "$HOME/Applications/agm.py"; command -v gtk-update-icon-cache >/dev/null 2>&1 && gtk-update-icon-cache -q -t "$HOME/.local/share/icons/hicolor" || true; command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database -q "$HOME/.local/share/applications" || true; nohup python3 "$HOME/Applications/agm.py" >/dev/null 2>&1 &'
```

(Downloads agm.py to ~/Applications, installs the agouti-manager icon to ~/.local/share/icons/hicolor/128x128/apps/, places agouti-agm.desktop in ~/.local/share/applications/, marks agm.py executable, refreshes icon/desktop caches if available, and launches it detached.)

---

## Acknowledgements

Agouti Package Manager is simply a lightweight graphical front end—the real heavy lifting happens underneath. Big thanks to:

- **[Ivan (`ivan-hc`)](https://github.com/ivan-hc)** — creator and maintainer of **[AM](https://github.com/ivan-hc/AM)** and **[AppMan](https://github.com/ivan-hc/AppMan)**.
- **[Portable Linux Apps](https://portable-linux-apps.github.io)** — the community maintaining the AppImage database, metadata, and ecosystem that makes browsing and installing apps effortless.

---

## Credits & License

Created and maintained by **Adrian Dukhie** at **[PrimeNetwerx](https://primenetwerx.com)**.  
Originally built for **[PrimeNetwerx Linux](https://github.com/PrimeNetwerx/PrimeNetwerxLinux)** *(transitioning to **Agouti Linux**)*.

Licensed under the **[GNU General Public License v3.0](LICENSE)** — free to use, modify, and share, provided attribution is kept and any distributed modifications remain open-source under GPLv3.
