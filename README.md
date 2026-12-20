# Agouti Package Manager

**A lightweight, single-file Python/GTK3 GUI for managing AppImages with AM and AppMan.**

---

## Why "Agouti"?

The agouti—the small, nimble cousin of the capybara—is known for moving fast, traveling light, and caching seeds across the forest floor so new life can grow. **Agouti Package Manager** (`agm.py`) follows that same philosophy: it stays out of your way, organizes your AppImages cleanly, and keeps your system snappy.

Originally built for **Agouti Linux** (formerly [PrimeNetwerx Linux](https://github.com/PrimeNetwerx/PrimeNetwerxLinux)), it was created as a simpler, faster alternative to heavier tools like AM-GUI—bringing a familiar, classic **Synaptic-style** workflow to modern AppImage management.

---

## Highlights

* **Single-File & Lightweight:** One self-contained Python/GTK3 script (`agm.py`) with no bloated frameworks, no `zenity`, and no `yad`.
* **Classic Synaptic-Style Interface:** Browse by category, search quickly, inspect app details, and queue installs or removals cleanly.
* **Built for AM & AppMan:** Designed to work seamlessly with both [AM](https://github.com/ivan-hc/AM) (system-wide) and [AppMan](https://github.com/ivan-hc/AppMan) (user-level).
* **Cross-Distro Ready:** Developed for Agouti Linux and tested on standard desktop distributions like CachyOS and Linux Mint.

---

## Requirements

* **Python 3** (pre-installed on most Linux distributions)
* **GTK 3 / PyGObject** (`python3-gi` on Debian/Ubuntu/Mint, `python-gobject` on Arch/CachyOS)

> **Note on AM & AppMan:** Neither is a strict prerequisite before launching. Upcoming updates will include a **one-click option inside Agouti Package Manager** to install AM or AppMan directly if you don't already have them set up.

---

## Quick Start

For now, download `agm.py` and run it directly:

```bash
python3 agm.py
```

*(A one-line `curl`/`wget` installer that places `agm.py` into `~/Applications` and creates a `.desktop` menu launcher is on the roadmap.)*

---

## Roadmap

* [ ] One-line `curl`/`wget` installer with automatic `.desktop` shortcut creation
* [ ] Built-in one-click installer for **AM** and **AppMan**
* [ ] Screenshots and Agouti branding assets

---

## Acknowledgements

Agouti Package Manager is simply a lightweight graphical front end—the real heavy lifting happens underneath. Big thanks to:

* **[Ivan (`ivan-hc`)](https://github.com/ivan-hc)** — creator and maintainer of **[AM](https://github.com/ivan-hc/AM)** and **[AppMan](https://github.com/ivan-hc/AppMan)**.
* **[Portable Linux Apps](https://portable-linux-apps.github.io)** — the community maintaining the AppImage database, metadata, and ecosystem that makes browsing and installing apps effortless.

---

## Credits & License

Created and maintained by **Adrian Dukhie** at **[PrimeNetwerx](https://primenetwerx.com)**.  
Originally built for **[PrimeNetwerx Linux](https://github.com/PrimeNetwerx/PrimeNetwerxLinux)** *(transitioning to **Agouti Linux**)*.

Licensed under the **[GNU General Public License v3.0](LICENSE)** — free to use, modify, and share, provided attribution is kept and any distributed modifications remain open-source under GPLv3.
