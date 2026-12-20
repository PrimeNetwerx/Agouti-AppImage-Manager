# Agouti Package Manager

**A lightweight, single-file Python/GTK3 GUI for managing AppImages with AM and AppMan.**

---

## Why "Agouti"?

The agouti—the small, nimble cousin of the capybara—is famous for moving fast, traveling light, and caching seeds across the forest floor so new life can grow. **Agouti Package Manager** (`agm.py`) follows that same philosophy: it stays out of your way, caches and organizes AppImages cleanly, and keeps your system fast.

Originally built for **Agouti Linux** (formerly [PrimeNetwerx Linux](https://github.com/PrimeNetwerx/PrimeNetwerxLinux)), it was created as a simpler, snappier alternative to heavier tools like AM-GUI—bringing a familiar, classic **Synaptic-style** workflow to modern AppImage management.

---

## Highlights

* **Single-File & Lightweight:** One self-contained Python/GTK3 script (`agm.py`) with no bloated frameworks, no `zenity`, and no `yad`.
* **Classic Synaptic-Style Interface:** Browse by category, search quickly, inspect app details, and queue installs or removals cleanly.
* **Built for AM & AppMan:** Designed to work smoothly with both [AM](https://github.com/ivan-hc/AM) (system-wide) and [AppMan](https://github.com/ivan-hc/AppMan) (user-level).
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
