# Agouti AppImage Manager

**A lightweight, single-file Python/GTK3 GUI for managing AppImages with AM and AppMan.**

![Agouti AppImage Manager Icon](assets/agouti-manager.png)

![Agouti AppImage Manager Screenshot](assets/screenshot.png)


## Why "Agouti"?
The agouti - the small, nimble cousin of the capybara - is known for moving fast, traveling light, and caching seeds across the forest floor so new life can grow. **Agouti AppImage Manager** (`agouti-manager.py`) follows that same philosophy: it stays out of your way, organizes your AppImages cleanly, and keeps your system snappy.

Originally built for **Agouti Linux** (formerly [PrimeNetwerx Linux](https://github.com/PrimeNetwerx/PrimeNetwerx-Linux)), it was created as a simpler, faster alternative to heavier tools like AM-GUI, bringing a familiar, classic **Synaptic-style** workflow to modern AppImage management that works on almost any Linux desktop.

## Who Is This For?

- **New Linux & AppImage users:** Skip hunting down project pages, manually marking files executable, and setting up extra tools like AppImageLauncher. Get automatic desktop/menu integration from one simple window.
- **Users who miss Synaptic:** Prefer a fast, classic three-pane GUI for checking off, staging, and undoing changes instead of memorizing CLI flags or running heavier front ends.
- **Lightweight & older-hardware setups:** Built for *Agouti Linux* and minimal desktops where avoiding Snap, Flatpak, `zenity`, `yad`, and bloated frameworks matters.
- **IT techs, lab admins & distro-hoppers:** Ideal for portable USB/RAM environments and standard desktops alike (tested on Debian, Arch, and Slackware derivatives) with clean `~/Applications` user-space installs via AppMan or system-wide management via AM.
- **Minimalist sysadmins:** Handy if you want a single-file Python/GTK3 tool you can inspect, drop onto a machine in seconds with one command, and run alongside Portable Linux Apps.

## Highlights
- **Single-File & Lightweight:** One self-contained Python/GTK3 script (`agm.py`) with no bloated frameworks, no `zenity`, and no `yad`.
- **Classic Synaptic-Style Interface:** Three-pane layout with category filtering, search (`Ctrl+F`), checkboxed installs/removals, undo (`Ctrl+Z`), staged apply confirmation (`Ctrl+Y`), and clickable screenshot previews.
- **Built for AM & AppMan:** Switch between [AppMan](https://github.com/ivan-hc/AppMan) (user-level, typically `~/Applications`) and [AM](https://github.com/ivan-hc/AM) (system-wide), with interactive PTY terminal support for prompts and upgrades (`Ctrl+U`).
- **Dual Catalog & Self-Update:** Supports website category discovery from [Portable Linux Apps](https://portable-linux-apps.github.io) or CLI `-l` caching, plus GitHub self-update checks.
- **Cross-Distro Ready:** Developed for Agouti Linux and tested on standard desktop distributions like Debian, Arch, and Slackware derivatives.


## Requirements
- **Python 3** (pre-installed on most Linux distributions)
- **GTK 3 / PyGObject** (`python3-gi` on Debian/Ubuntu/Mint, `python-gobject` on Arch/CachyOS)
- **Optional image decoders:** Pillow (`PIL`), `ffmpeg`, or ImageMagick (`magick`/`convert`) for `.avif`/`.webp` icon and screenshot fallbacks.
- **AM / AppMan:** Not a strict prerequisite. Settings include engine selection and an installer if you don't already have either one set up.


## Quick Start (Installation)
Copy/paste the following one-line command to download and install `agm.py`, its icon, and desktop launcher:

```bash
curl -fsSL https://raw.githubusercontent.com/PrimeNetwerx/Agouti-AppImage-Manager/main/install.sh | sh
```
*Downloads `agm.py` to `~/Applications`, installs the `agouti-manager` icon to `~/.local/share/icons/hicolor/128x128/apps/`, places `agouti-agm.desktop` in `~/.local/share/applications/`, marks `agm.py` executable, and refreshes icon/desktop caches if available.*


## Acknowledgements
Agouti AppImage Manager is a snappy, lightweight graphical front end - the real heavy lifting happens underneath. Big thanks to:

- Ivan ([ivan-hc](https://github.com/ivan-hc)) - creator and maintainer of [AM](https://github.com/ivan-hc/AM) and [AppMan](https://github.com/ivan-hc/AppMan).
- [Portable Linux Apps](https://portable-linux-apps.github.io) - the community maintaining the AppImage database, metadata, and ecosystem that makes browsing and installing apps effortless.


## Credits & License
Created and maintained by [Adrian Dukhie](https://primenetwerx.com/adrian) of [PrimeNetwerx](https://primenetwerx.com).  

Licensed under the [GNU General Public License v3.0](LICENSE) - free to use, modify, and share, provided attribution is kept and any distributed modifications remain open-source under GPLv3.
