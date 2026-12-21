# Agouti Package Manager

**A lightweight, single-file Python/GTK3 GUI for managing AppImages with AM and AppMan.**

![Agouti Package Manager Icon](assets/agm.png)

![Agouti Package Manager Screenshot](assets/screenshot.png)


## Why "Agouti"?
The agouti - the small, nimble cousin of the capybara - is known for moving fast, traveling light, and caching seeds across the forest floor so new life can grow. **Agouti Package Manager** (`agm.py`) follows that same philosophy: it stays out of your way, organizes your AppImages cleanly, and keeps your system snappy.

Built for **Agouti Linux** (formerly <a href="https://github.com/PrimeNetwerx/PrimeNetwerx-Linux" target="_blank" rel="noopener noreferrer">PrimeNetwerx Linux</a>), it was created as a simpler, faster alternative to heavier tools like AM-GUI, bringing a familiar, classic **Synaptic-style** workflow to modern AppImage management that works on almost any Linux desktop.


## Highlights
- **Single-File & Lightweight:** One self-contained Python/GTK3 script (`agm.py`) with no bloated frameworks, no `zenity`, and no `yad`.
- **Classic Synaptic-Style Interface:** Three-pane layout with category filtering, search (`Ctrl+F`), checkboxed installs/removals, undo (`Ctrl+Z`), staged apply confirmation (`Ctrl+Y`), and clickable screenshot previews.
- **Built for AM & AppMan:** Switch between <a href="https://github.com/ivan-hc/AppMan" target="_blank" rel="noopener noreferrer">AppMan</a> (user-level, typically `~/Applications`) and <a href="https://github.com/ivan-hc/AM" target="_blank" rel="noopener noreferrer">AM</a> (system-wide), with interactive PTY terminal support for prompts and upgrades (`Ctrl+U`).
- **Dual Catalog & Self-Update:** Supports website category discovery from <a href="https://portable-linux-apps.github.io" target="_blank" rel="noopener noreferrer">Portable Linux Apps</a> or CLI `-l` caching, plus GitHub self-update checks.
- **Cross-Distro Ready:** Developed for Agouti Linux and tested on standard desktop distributions like CachyOS and Linux Mint.


## Requirements
- **Python 3** (pre-installed on most Linux distributions)
- **GTK 3 / PyGObject** (`python3-gi` on Debian/Ubuntu/Mint, `python-gobject` on Arch/CachyOS)
- **Optional image decoders:** Pillow (`PIL`), `ffmpeg`, or ImageMagick (`magick`/`convert`) for `.avif`/`.webp` icon and screenshot fallbacks.
- **AM / AppMan:** Neither is a strict prerequisite before launching. Settings include engine selection and an installer flow via `AM-INSTALLER` if you don't already have one set up.


## Quick Start (Installation)
Copy/paste the following one line command to download and install `agm.py`, its icon, and desktop launcher:

```bash
curl -fsSL https://raw.githubusercontent.com/PrimeNetwerx/Agouti-Package-Manager/main/assets/install.sh | sh
```
*Downloads `agm.py` to `~/Applications`, installs the `agouti-manager` icon to `~/.local/share/icons/hicolor/128x128/apps/`, places `agouti-agm.desktop` in `~/.local/share/applications/`, marks `agm.py` executable, and refreshes icon/desktop caches if available.*


## Acknowledgements
Agouti Package Manager is a snappy, lightweight graphical front end - the real heavy lifting happens underneath. Big thanks to:

- <a href="https://github.com/ivan-hc" target="_blank" rel="noopener noreferrer">Ivan-HC</a> - creator and maintainer of <a href="https://github.com/ivan-hc/AM" target="_blank" rel="noopener noreferrer">AM</a> and <a href="https://github.com/ivan-hc/AppMan" target="_blank" rel="noopener noreferrer">AppMan</a>.
- <a href="https://portable-linux-apps.github.io" target="_blank" rel="noopener noreferrer">Portable Linux Apps</a> - the community maintaining the AppImage database, metadata, and ecosystem that makes browsing and installing apps effortless.


## Credits & License
Created and maintained by <strong><a href="https://primenetwerx.com/adrian" target="_blank" rel="noopener noreferrer">Adrian Dukhie</a></strong> of <strong><a href="https://primenetwerx.com" target="_blank" rel="noopener noreferrer">PrimeNetwerx</a></strong>.

Licensed under the <strong><a href="LICENSE" target="_blank" rel="noopener noreferrer">GNU General Public License v3.0</a></strong> — free to use, modify, and share, provided attribution is kept and any distributed modifications remain open-source under GPLv3.
