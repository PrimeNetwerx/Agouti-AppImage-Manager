#!/usr/bin/env python3

```python
# Agouti Package Manager (agm.py)
# Copyright (C) 2026 Adrian Dukhie / PrimeNetwerx (https://primenetwerx.com)
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.

import html
import io
import json
import os
import pty
import re
import select
import shutil
import signal
import subprocess
import tempfile
import threading
import time
import urllib.parse
import urllib.request

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Pango", "1.0")
from gi.repository import Gtk, Gdk, GdkPixbuf, GLib, Pango

APP_SHORT_NAME = "Agouti Package Manager"
APP_FULL_NAME = "Agouti AppImage Package Manager"
APP_AUTHOR = "Adrian Dukhie"
APP_VERSION = "0.6.9"
APP_WEBSITE = "https://primenetwerx.com/linux"
PRIMENETWERX_URL = "https://primenetwerx.com"

CONFIG_DIR = os.path.expanduser("~/.config/agouti")
ICONS_CACHE_DIR = os.path.join(CONFIG_DIR, "icons")
SHOTS_CACHE_DIR = os.path.join(CONFIG_DIR, "screenshots")
DATA_FILE = os.path.join(CONFIG_DIR, "agouti_data.json")
APPMAN_CONFIG_FILE = os.path.expanduser("~/.config/appman/appman-config")
AM_CONFIG_FILE = os.path.expanduser("~/.config/am/config")

BASE_WEB_URL = "https://portable-linux-apps.github.io"
APPS_INDEX_URL = f"{BASE_WEB_URL}/en/apps.html"
APP_PAGE_TEMPLATE = f"{BASE_WEB_URL}/en/app/{{name}}.html"
AM_INSTALLER_URL = "https://raw.githubusercontent.com/ivan-hc/AM/main/AM-INSTALLER"

CACHE_MAX_AGE_DAYS = 30
IGNORED_INSTALL_DIRS = {"modules", "appman", "am"}

TOOLBAR_ICON_SIZE = Gtk.IconSize.register("agouti-toolbar-24", 24, 24)
APP_WINDOW_ICON_CANDIDATES = (
    "appimagekit-app-outlet",
    "application-x-appimage",
    "appimage",
    "package-x-generic",
    "application-x-executable",
    "system-run",
)
INSTALLED_TOGGLE_ICON_CANDIDATES = (
    "install",
    "AppImage",
    "appimagekit-AppImage",
    "appimagekit-appimage",
    "package-x-generic",
    "emblem-default",
)
UPGRADE_BUTTON_ICON_CANDIDATES = (
    "system-upgrade",
    "software-update-available",
    "system-software-update",
    "emblem-synchronizing",
    "view-refresh",
)
UNDO_BUTTON_ICON_CANDIDATES = (
    "edit-undo",
    "undo",
    "go-previous",
    "view-restore",
)
SETTINGS_ICON_CANDIDATES = (
    "preferences-system",
    "emblem-system",
    "configure",
    "gtk-preferences",
)
ABOUT_ICON_CANDIDATES = (
    "dialog-information",
    "help-about",
    "info",
    "gtk-about",
)

BORDERLESS_CSS = """
button, togglebutton {
    border: none;
    border-width: 0;
    background-image: none;
    box-shadow: none;
    outline: none;
}
button:hover, togglebutton:hover,
button:active, togglebutton:active,
button:checked, togglebutton:checked {
    border: none;
    border-width: 0;
    box-shadow: none;
}
frame > border,
paned > separator,
entry {
    border-width: 0;
    box-shadow: none;
}
"""

PKG_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9._+-]{0,63}$")
ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
PROMPT_CUE_RE = re.compile(
    r"(\[[yYnN/]+\]|\([yYnN/]+\)|\b(enter|select|choose|password|sudo|type\s+\d+|press|remove|delete|confirm)\b|[?:]\s*$)",
    re.I,
)


def non_interactive_env():
    env = os.environ.copy()
    env["TERM"] = "xterm-256color"
    env["PAGER"] = "cat"
    env["LESS"] = "-R"
    env["MANPAGER"] = "cat"
    return env


def decode_cli_bytes(raw_bytes):
    if not raw_bytes:
        return ""
    try:
        return raw_bytes.decode("utf-8")
    except UnicodeDecodeError:
        return raw_bytes.decode("cp1252", errors="replace")


def resolve_icon_name(candidates):
    theme = Gtk.IconTheme.get_default()
    for name in candidates:
        if theme.has_icon(name):
            return name
    return None


def _parse_shell_like_path_config(cfg_path, keys):
    if not cfg_path or not os.path.isfile(cfg_path):
        return None
    try:
        with open(cfg_path, "r", encoding="utf-8", errors="ignore") as f:
            for raw in f:
                line = raw.strip()
                if not line or line.startswith("#"):
                    continue
                if "=" in line:
                    k, val = line.split("=", 1)
                    key_clean = k.strip().lower()
                    if key_clean in keys:
                        candidate = val.strip().strip('"').strip("'")
                        expanded = os.path.expanduser(candidate)
                        if expanded.startswith("/"):
                            return expanded
    except OSError:
        pass
    return None


def detect_apps_directory(engine="appman"):
    eng = (engine or "appman").lower()
    if eng == "am":
        configured = _parse_shell_like_path_config(
            AM_CONFIG_FILE,
            {"appsdir", "apps_dir", "amdir", "am_dir", "installdir", "install_dir", "path"},
        )
        if configured:
            return configured
        for cand in ("/opt", "/usr/local/share/applications"):
            if os.path.isdir(cand):
                return cand
        return "/opt"

    configured = _parse_shell_like_path_config(
        APPMAN_CONFIG_FILE,
        {"appsdir", "apps_dir", "appmandir", "appman_dir", "path"},
    )
    if configured:
        return configured
    return os.path.expanduser("~/Applications")


def scan_installed_apps(apps_dir, engine="appman"):
    installed = set()
    if not apps_dir or not os.path.isdir(apps_dir):
        return installed
    eng = (engine or "appman").lower()
    try:
        for entry in os.listdir(apps_dir):
            if entry in IGNORED_INSTALL_DIRS or entry.startswith("."):
                continue
            full_path = os.path.join(apps_dir, entry)
            if not os.path.isdir(full_path):
                continue
            low_name = entry.lower()
            if eng == "am" and apps_dir.rstrip("/") == "/opt":
                has_am_marker = (
                    os.path.isfile(os.path.join(full_path, "remove"))
                    or os.path.isfile(os.path.join(full_path, "AM-updater"))
                    or os.path.isfile(os.path.join(full_path, ".am"))
                    or os.path.isfile(os.path.join(full_path, f"{low_name}.AppImage"))
                )
                if not has_am_marker:
                    continue
            if _is_valid_pkg_name(low_name):
                installed.add(low_name)
    except OSError:
        pass
    return installed


def prune_old_cache_files(max_age_days=CACHE_MAX_AGE_DAYS):
    if max_age_days <= 0:
        return 0
    cutoff = time.time() - (max_age_days * 86400)
    pruned = 0
    for folder in (ICONS_CACHE_DIR, SHOTS_CACHE_DIR):
        if not os.path.isdir(folder):
            continue
        try:
            for fname in os.listdir(folder):
                fpath = os.path.join(folder, fname)
                if not os.path.isfile(fpath):
                    continue
                try:
                    st = os.stat(fpath)
                    if st.st_mtime < cutoff:
                        os.remove(fpath)
                        pruned += 1
                except OSError:
                    pass
        except OSError:
            pass
    return pruned


def fetch_url_text(url, timeout=10):
    req = urllib.request.Request(
        url,
        headers={"User-Agent": f"Agouti-Package-Manager/{APP_VERSION} (+{APP_WEBSITE})"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read()
    return decode_cli_bytes(raw)


def fetch_url_bytes(url, timeout=12):
    req = urllib.request.Request(
        url,
        headers={"User-Agent": f"Agouti-Package-Manager/{APP_VERSION}"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def _is_valid_pkg_name(token):
    if not token:
        return False
    low = token.strip().lower()
    if "." in low and low.split(".")[-1] in {
        "html", "htm", "php", "sh", "py", "js", "css", "json", "xml",
        "png", "jpg", "jpeg", "webp", "avif", "svg", "gif", "tar", "gz", "xz", "zip", "7z"
    }:
        return False
    return bool(PKG_NAME_RE.match(low))


def parse_cli_list_line(raw_line, apps, last_name):
    clean = ANSI_RE.sub("", raw_line)
    stripped = clean.strip()
    if not stripped or stripped == ":":
        return last_name

    low = stripped.lower()
    if (
        low.startswith("you have installed ")
        or low.startswith("list of the ")
        or "list all installable programs" in low
        or "--all" in low
        or "tput: no value for $term" in low
    ):
        return None

    if not stripped.startswith("◆"):
        if last_name in apps:
            extra = stripped
            if extra and extra not in apps[last_name]["desc"]:
                apps[last_name]["desc"] = f"{apps[last_name]['desc']} {extra}".strip()
        return last_name

    body = stripped.lstrip("◆").strip()
    if " : " in body:
        raw_name, raw_desc = body.split(" : ", 1)
    elif ":" in body:
        raw_name, raw_desc = body.split(":", 1)
    else:
        raw_name, raw_desc = body, ""

    name_part = raw_name.strip()
    if not name_part or any(ch.isspace() for ch in name_part):
        return None

    name = name_part.lower()
    if not _is_valid_pkg_name(name):
        return None

    desc = raw_desc.strip() or f"Portable AppImage package '{name}'."
    apps[name] = {
        "name": name,
        "ver": "",
        "cat": "Uncategorized",
        "desc": desc,
        "icon_url": None,
        "shot_url": None,
    }
    return name


def _emoji_for_category(cat_name):
    c = (cat_name or "").strip().lower()
    if not c or c == "all":
        return "🐾"
    if c == "uncategorized":
        return "📁"
    mapping = (
        (("ai",), "🤖"),
        (("android",), "📱"),
        (("appimage", "portable", "metapackage"), "📦"),
        (("audio",), "🎵"),
        (("comic", "graphic"), "🎨"),
        (("command line",), "🖥️"),
        (("communication",), "💬"),
        (("disk", "file manager", "system monitor"), "💽"),
        (("education",), "🎓"),
        (("emulator", "game", "steam"), "🎮"),
        (("finance", "wallet"), "💰"),
        (("gnome", "kde", "virtual machine", "wine"), "🪟"),
        (("internet", "web app", "web browser", "youtube"), "🌐"),
        (("office",), "🗂️"),
        (("password",), "🔐"),
        (("video",), "🎬"),
    )
    for keywords, emoji in mapping:
        if any(kw in c for kw in keywords):
            return emoji
    return "📂"


def _icon_candidates_for_category(cat_name):
    c = (cat_name or "").strip().lower()
    if not c or c == "all":
        return ["view-grid-symbolic", "applications-other", "folder"]
    if c == "uncategorized":
        return ["folder", "inode-directory"]
    mapping = (
        (("ai",), ["applications-science", "system-run", "folder"]),
        (("android",), ["phone", "smartphone", "applications-other", "folder"]),
        (("appimage", "portable", "metapackage"), ["package-x-generic", "applications-other", "folder"]),
        (("audio",), ["applications-multimedia", "audio-x-generic", "folder"]),
        (("comic", "graphic"), ["applications-graphics", "image-x-generic", "folder"]),
        (("command line",), ["utilities-terminal", "terminal", "folder"]),
        (("communication",), ["mail-message-new", "internet-mail", "user-available", "folder"]),
        (("disk", "file manager", "system monitor"), ["drive-harddisk", "system-file-manager", "utilities-system-monitor", "folder"]),
        (("education",), ["applications-education", "accessories-dictionary", "folder"]),
        (("emulator", "game", "steam"), ["applications-games", "input-gaming", "folder"]),
        (("finance", "wallet"), ["accessories-calculator", "applications-office", "folder"]),
        (("gnome", "kde", "virtual machine", "wine"), ["computer", "applications-system", "folder"]),
        (("internet", "web app", "web browser", "youtube"), ["applications-internet", "web-browser", "folder"]),
        (("office",), ["applications-office", "x-office-document", "folder"]),
        (("password",), ["dialog-password", "security-high", "preferences-system-privacy", "folder"]),
        (("video",), ["video-x-generic", "applications-multimedia", "folder"]),
    )
    for keywords, candidates in mapping:
        if any(kw in c for kw in keywords):
            return candidates
    return ["folder", "inode-directory"]


def format_category_label(cat_name, show_emojis=True):
    clean_name = (cat_name or "Uncategorized").strip() or "Uncategorized"
    if not show_emojis:
        return clean_name
    emoji = _emoji_for_category(clean_name)
    return f"{emoji}  {clean_name}"


def _normalize_category_label(raw_label, slug=""):
    cleaned = re.sub(r"\s+", " ", html.unescape(str(raw_label or ""))).strip()
    cleaned = re.sub(r"[\u200b-\u200f\u202a-\u202e\ufeff]", "", cleaned).strip()
    s = (slug or "").strip().lower()

    canonical_by_slug = {
        "ai": "AI",
        "android": "Android",
        "appimage-on-the-fly": "Appimage ON The Fly",
        "appimages": "Appimages",
        "audio": "Audio",
        "comic": "Comic",
        "command-line": "Command Line",
        "communication": "Communication",
        "disk": "Disk",
        "education": "Education",
        "emulator": "Emulator",
        "emulators": "Emulator",
        "file-manager": "File Manager",
        "file-managers": "File Manager",
        "finance": "Finance",
        "game": "Game",
        "games": "Game",
        "gnome": "GNOME",
        "graphic": "Graphic",
        "graphics": "Graphic",
        "internet": "Internet",
        "kde": "KDE",
        "metapackages": "Metapackages",
        "office": "Office",
        "password": "Password",
        "system-monitor": "System Monitor",
        "video": "Video",
        "web-app": "Web App",
        "web-browser": "Web Browser",
        "youtube": "YouTube",
    }
    if s in canonical_by_slug:
        return canonical_by_slug[s]

    low = cleaned.lower()
    singular_map = {
        "emulators": "Emulator",
        "file managers": "File Manager",
        "games": "Game",
        "graphics": "Graphic",
        "web apps": "Web App",
        "web browsers": "Web Browser",
        "command-line": "Command Line",
    }
    if low in singular_map:
        return singular_map[low]

    if not cleaned or len(cleaned) > 40:
        return s.replace("-", " ").title() if s else "Uncategorized"
    return cleaned


def _clean_catalog_text(value):
    if value is None:
        return ""
    txt = html.unescape(str(value))
    txt = re.sub(r"[\u200b-\u200f\u202a-\u202e\ufeff]", "", txt)
    txt = re.sub(r"\s+", " ", txt).strip()
    txt = re.sub(r"\.{2,}$", ".", txt)
    return txt


def _record_category_membership(key, cat_label, slug_to_cat, web_apps, cat_members=None, desc=None):
    """Records `cat_label` for `key` while preserving all categories an app belongs to."""
    if cat_members is not None:
        bucket = cat_members.setdefault(key, [])
        if cat_label not in bucket:
            bucket.append(cat_label)
    if key not in slug_to_cat:
        slug_to_cat[key] = cat_label
    if key not in web_apps:
        web_apps[key] = {
            "name": key,
            "ver": "",
            "cat": cat_label,
            "cats": [cat_label],
            "desc": desc or f"AppImage listed under {cat_label} on portable-linux-apps.github.io.",
            "icon_url": f"{BASE_WEB_URL}/icons/{key}.webp",
            "shot_url": None,
        }
    else:
        cats_list = web_apps[key].setdefault("cats", [])
        if cat_label not in cats_list:
            cats_list.append(cat_label)
        if desc and (
            not web_apps[key].get("desc")
            or web_apps[key]["desc"].startswith("AppImage listed under ")
        ):
            web_apps[key]["desc"] = desc


def _parse_json_items_into_catalog(payload, cat_label, slug_to_cat, web_apps, cat_members=None):
    """Handle JSON payloads formatted as {slug: {description...}}, [{name/slug, description...}], or wrapper dicts."""
    if isinstance(payload, dict):
        for wrapper in ("apps", "packages", "items", "data", "programs"):
            if wrapper in payload and isinstance(payload[wrapper], (dict, list)):
                payload = payload[wrapper]
                break

    count = 0
    if isinstance(payload, dict):
        for pkg_slug, meta in payload.items():
            key = _clean_catalog_text(pkg_slug).lower()
            if not _is_valid_pkg_name(key):
                continue
            if isinstance(meta, dict):
                desc = _clean_catalog_text(meta.get("description") or meta.get("desc") or meta.get("summary") or "")
            else:
                desc = _clean_catalog_text(meta)
            _record_category_membership(key, cat_label, slug_to_cat, web_apps, cat_members, desc=desc or None)
            count += 1
    elif isinstance(payload, list):
        for item in payload:
            if isinstance(item, dict):
                raw_name = item.get("name") or item.get("slug") or item.get("pkg") or item.get("id") or ""
                key = _clean_catalog_text(raw_name).lower()
                desc = _clean_catalog_text(item.get("description") or item.get("desc") or item.get("summary") or "")
            else:
                key = _clean_catalog_text(item).lower()
                desc = ""
            if not _is_valid_pkg_name(key):
                continue
            _record_category_membership(key, cat_label, slug_to_cat, web_apps, cat_members, desc=desc or None)
            count += 1
    return count


def _parse_html_apps_into_catalog(cat_html, cat_label, slug_to_cat, web_apps, cat_members=None):
    """
    Extract app slugs and optional descriptions from category HTML pages.
    # FIXME: If category pages on portable-linux-apps.github.io use a specific card/table/grid
    # markup for certain categories (e.g., internet, metapackages, office, password), refine here.
    """
    seen_in_page = set()
    count = 0

    anchor_re = re.compile(r'<a\b[^>]*href=["\x27]([^"\x27#?]+)["\x27][^>]*>(.*?)</a>', re.I | re.S)
    for href, inner_html in anchor_re.findall(cat_html):
        clean_href = html.unescape(href.strip())
        m = re.search(r"(?:^|[/:\\#?]|(?:\.\./)+)app/([a-z0-9._+-]+?)(?:\.html)?$", clean_href, re.I)
        if not m:
            continue
        key = _clean_catalog_text(m.group(1)).lower()
        if not _is_valid_pkg_name(key):
            continue
        plain_text = _clean_catalog_text(re.sub(r"<[^>]+>", " ", inner_html))
        desc = None
        if plain_text and plain_text.lower() != key:
            if len(plain_text) <= 240 and not plain_text.lower().startswith("categories"):
                desc = plain_text
        _record_category_membership(key, cat_label, slug_to_cat, web_apps, cat_members, desc=desc)
        if key not in seen_in_page:
            seen_in_page.add(key)
            count += 1

    for app_slug in re.findall(
        r'''(?:^|["\x27=:/\?#\s]|(?:\.\./)+)app/([a-z0-9._+-]+)(?:\.html)?(?=["\x27?#&\s/<]|$)''',
        cat_html,
        re.I,
    ):
        key = _clean_catalog_text(app_slug).lower()
        if not _is_valid_pkg_name(key):
            continue
        _record_category_membership(key, cat_label, slug_to_cat, web_apps, cat_members)
        if key not in seen_in_page:
            seen_in_page.add(key)
            count += 1

    for attr_val in re.findall(
        r'\bdata-(?:app|pkg|package|slug)=["\x27]([^"\x27]+)["\x27]',
        cat_html,
        re.I,
    ):
        key = _clean_catalog_text(attr_val).lower()
        if _is_valid_pkg_name(key):
            _record_category_membership(key, cat_label, slug_to_cat, web_apps, cat_members)
            if key not in seen_in_page:
                seen_in_page.add(key)
                count += 1

    return count


def _collect_category_links_from_html(html_text, page_url, skip_slugs, seen_urls, seen_slugs, cat_entries):
    """Collects category page/JSON links from an HTML page."""
    link_re = re.compile(r'<a\b[^>]*href=["\x27]([^"\x27#?]+)["\x27][^>]*>(.*?)</a>', re.I | re.S)
    for href, title_txt in link_re.findall(html_text):
        raw_href = html.unescape(href.strip())
        if not raw_href or raw_href.startswith("#") or raw_href.lower().startswith(("mailto:", "javascript:")):
            continue
        full_url = urllib.parse.urljoin(page_url, raw_href)
        parsed = urllib.parse.urlparse(full_url)
        if parsed.netloc and "portable-linux-apps.github.io" not in parsed.netloc:
            continue
        clean_path = parsed.path.rstrip("/")
        if "/app/" in clean_path or not clean_path or clean_path == "/":
            continue
        if not re.search(r"/(?:en/)?(?:categories/)?[a-z0-9._-]+\.(?:html|json)$", clean_path, re.I):
            continue

        slug = os.path.splitext(os.path.basename(clean_path))[0].lower()
        if not slug or slug in skip_slugs or slug in seen_slugs:
            continue
        if full_url in seen_urls:
            continue
        seen_urls.add(full_url)
        seen_slugs.add(slug)

        raw_label = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", title_txt))).strip()
        cat_label = _normalize_category_label(raw_label, slug=slug)
        cat_entries.append((full_url, cat_label, slug))


def discover_site_categories_and_apps(status_cb=None, log_cb=None):
    skip_slugs = {
        "apps", "new", "faq", "wiki", "index", "recent", "search",
        "about", "contact", "contribute", "donate", "en", "categories", "all",
    }
    ordered_cats = []
    slug_to_cat = {}
    web_apps = {}
    cat_members = {}

    if status_cb:
        status_cb("Fetching categories from portable-linux-apps.github.io...")

    index_html = fetch_url_text(APPS_INDEX_URL, timeout=12)

    seen_urls = set()
    seen_slugs = set()
    cat_entries = []
    _collect_category_links_from_html(
        index_html, APPS_INDEX_URL, skip_slugs, seen_urls, seen_slugs, cat_entries
    )

    idx = 0
    while idx < len(cat_entries):
        cat_url, cat_label, slug = cat_entries[idx]
        idx += 1
        total_cats = len(cat_entries)

        if cat_label not in ordered_cats:
            ordered_cats.append(cat_label)
        if status_cb:
            status_cb(f"Scanning category {idx}/{total_cats}: {cat_label}...")

        loaded_count = 0
        # TODO: Confirm whether category JSON feeds use `/categories/<slug>.json` or
        # `/en/categories/<slug>.json` on the live site; HTML pages are parsed as fallback/supplement.
        for json_url in (
            f"{BASE_WEB_URL}/categories/{slug}.json",
            f"{BASE_WEB_URL}/en/categories/{slug}.json",
            f"{BASE_WEB_URL}/{slug}.json",
        ):
            try:
                raw_json = fetch_url_text(json_url, timeout=10)
                payload = json.loads(raw_json)
                added = _parse_json_items_into_catalog(
                    payload, cat_label, slug_to_cat, web_apps, cat_members
                )
                if added > 0:
                    loaded_count = added
                    break
            except Exception:
                continue

        for html_url in (
            cat_url,
            f"{BASE_WEB_URL}/en/{slug}.html",
            f"{BASE_WEB_URL}/{slug}.html",
        ):
            try:
                cat_html = fetch_url_text(html_url, timeout=10)
                _collect_category_links_from_html(
                    cat_html, html_url, skip_slugs, seen_urls, seen_slugs, cat_entries
                )
                added = _parse_html_apps_into_catalog(
                    cat_html, cat_label, slug_to_cat, web_apps, cat_members
                )
                if added > 0:
                    loaded_count = max(loaded_count, added)
                    break
            except Exception as exc:
                if log_cb and loaded_count == 0:
                    log_cb(f"  [category page note ({cat_label} @ {html_url}): {exc}]")

        if log_cb:
            member_total = sum(1 for k, v in cat_members.items() if cat_label in v)
            if loaded_count == 0:
                log_cb(f"  [warning: 0 items parsed for category '{cat_label}' (slug={slug})]")
            else:
                log_cb(f"  [category '{cat_label}': parsed {loaded_count} ref(s), {member_total} unique app(s)]")

    return ordered_cats, slug_to_cat, web_apps


def extract_media_urls_from_app_page(app_name):
    slug = urllib.parse.quote(app_name.strip().lower())
    page_url = APP_PAGE_TEMPLATE.format(name=slug)
    page_html = fetch_url_text(page_url, timeout=10)

    icon_url = None
    shot_url = None

    for raw_url in re.findall(r'(?:src|href)=["\']([^"\']+)["\']', page_html, re.I):
        full = urllib.parse.urljoin(page_url, html.unescape(raw_url.strip()))
        low = full.lower()
        if not any(ext in low for ext in (".avif", ".webp", ".png", ".jpg", ".jpeg")):
            continue
        if "no-icon" in low or "contribute_ss" in low:
            continue
        if ("/icons/" in low or f"/{slug}" in low) and not icon_url:
            icon_url = full
        if ("pla-shots" in low or "/shots/" in low or "screenshot" in low or "shot" in low) and not shot_url:
            shot_url = full

    if not icon_url:
        icon_url = f"{BASE_WEB_URL}/icons/{slug}.webp"

    return icon_url, shot_url


def _decode_pixbuf_with_fallbacks(file_path):
    if not file_path or not os.path.isfile(file_path):
        return None
    try:
        pb = GdkPixbuf.Pixbuf.new_from_file(file_path)
        if pb:
            return pb
    except Exception:
        pass

    try:
        from PIL import Image
        with Image.open(file_path) as im:
            im = im.convert("RGBA")
            buf = io.BytesIO()
            im.save(buf, format="PNG")
            loader = GdkPixbuf.PixbufLoader.new_with_type("png")
            loader.write(buf.getvalue())
            loader.close()
            pb = loader.get_pixbuf()
            if pb:
                return pb
    except Exception:
        pass

    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
        tmp_png = tmp.name

    try:
        converters = []
        if shutil.which("ffmpeg"):
            converters.append(["ffmpeg", "-y", "-loglevel", "error", "-i", file_path, tmp_png])
        if shutil.which("magick"):
            converters.append(["magick", file_path, tmp_png])
        if shutil.which("convert"):
            converters.append(["convert", file_path, tmp_png])

        for cmd in converters:
            try:
                res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)
                if res.returncode == 0 and os.path.isfile(tmp_png) and os.path.getsize(tmp_png) > 0:
                    pb = GdkPixbuf.Pixbuf.new_from_file(tmp_png)
                    if pb:
                        return pb
            except Exception:
                pass
    finally:
        if os.path.isfile(tmp_png):
            try:
                os.remove(tmp_png)
            except OSError:
                pass

    return None


def _looks_like_real_prompt(lines):
    if not lines:
        return False
    non_warn = [
        ln for ln in lines
        if not ln.lower().startswith("warning:")
        and "is not in path" not in ln.lower()
        and not set(ln) <= {"=", "-", "*"}
    ]
    if not non_warn:
        return False
    tail = non_warn[-1]
    if PROMPT_CUE_RE.search(tail):
        return True
    for ln in non_warn[-4:]:
        if re.search(r"^\s*\d+\.\s+.+", ln) and any(
            k in " ".join(non_warn[-6:]).lower() for k in ("install", "select", "choose", "option", "local", "system", "language")
        ):
            return True
    return False


def _terminate_proc_group(proc):
    if not proc or proc.poll() is not None:
        return
    try:
        os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
    except Exception:
        try:
            proc.terminate()
        except Exception:
            pass


def themed_icon_button(icon_names, tooltip_text, toggle=False):
    btn = Gtk.ToggleButton() if toggle else Gtk.Button()
    btn.set_relief(Gtk.ReliefStyle.NONE)
    chosen = resolve_icon_name(icon_names)
    img = (
        Gtk.Image.new_from_icon_name(chosen, TOOLBAR_ICON_SIZE)
        if chosen
        else Gtk.Image.new_from_icon_name("system-run", TOOLBAR_ICON_SIZE)
    )
    btn.set_image(img)
    btn.set_always_show_image(True)
    btn.set_tooltip_text(tooltip_text)
    return btn


def _make_action_button(label_text, emoji_prefix, icon_candidates):
    btn = Gtk.Button()
    row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
    row.set_halign(Gtk.Align.CENTER)

    icon_name = resolve_icon_name(icon_candidates)
    if icon_name:
        img = Gtk.Image.new_from_icon_name(icon_name, Gtk.IconSize.BUTTON)
        row.pack_start(img, False, False, 0)
    elif emoji_prefix:
        emo = Gtk.Label(label=emoji_prefix)
        row.pack_start(emo, False, False, 0)

    lbl = Gtk.Label(label=label_text)
    row.pack_start(lbl, False, False, 0)
    btn.add(row)
    return btn


class AgoutiGtkWindow(Gtk.Window):
    def __init__(self):
        super().__init__(title=APP_SHORT_NAME)
        self.set_default_size(1060, 640)
        self.connect("destroy", self._on_destroy)
        self.connect("key-press-event", self._on_key_press)

        os.makedirs(ICONS_CACHE_DIR, exist_ok=True)
        os.makedirs(SHOTS_CACHE_DIR, exist_ok=True)
        prune_old_cache_files(CACHE_MAX_AGE_DAYS)

        app_icon = resolve_icon_name(APP_WINDOW_ICON_CANDIDATES)
        if app_icon:
            Gtk.Window.set_default_icon_name(app_icon)
            self.set_icon_name(app_icon)

        default_cli = "appman" if shutil.which("appman") else ("am" if shutil.which("am") else "appman")
        self.cli_cmd = default_cli
        self.show_category_emojis = True
        self.catalog_source = "web_first"
        self.site_category_order = []

        self.apps_dir = detect_apps_directory(self.cli_cmd)
        self.apps = []
        self.current_cat = "All"
        self.busy = False
        self.selected_name = None
        self._current_shot_path = None
        self._updating_list = False
        self._initial_split_set = False
        self._pulse_source_id = None

        self._active_proc = None
        self._active_pty_master_fd = None
        self._waiting_for_input = False

        self._base_css = Gtk.CssProvider()
        self._base_css.load_from_data(BORDERLESS_CSS.encode("utf-8"))
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(), self._base_css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

        self._state_css = Gtk.CssProvider()
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(), self._state_css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

        self._build_ui()
        self._load_cached_or_initial_data()
        self.connect("configure-event", self._on_first_configure)

    def _close_active_pty(self):
        fd = self._active_pty_master_fd
        self._active_pty_master_fd = None
        if fd is not None:
            try:
                os.close(fd)
            except OSError:
                pass

    def _on_destroy(self, _win):
        _terminate_proc_group(self._active_proc)
        self._close_active_pty()
        Gtk.main_quit()

    def _reset_panes(self):
        alloc = self.get_allocation()
        width = alloc.width if alloc.width > 100 else 1060
        cat_w = 205
        desc_w = max(380, int(width * 0.37))
        pkg_w = max(260, width - cat_w - desc_w - 32)
        self.left_paned.set_position(cat_w)
        self.pkg_desc_paned.set_position(pkg_w)

    def _start_progress_pulse(self):
        self._stop_progress_pulse()
        self.progress.set_pulse_step(0.12)
        self.progress.pulse()

        def _tick():
            if not self.busy:
                self._pulse_source_id = None
                return False
            self.progress.pulse()
            return True

        self._pulse_source_id = GLib.timeout_add(120, _tick)

    def _stop_progress_pulse(self, final_fraction=0.0):
        if self._pulse_source_id is not None:
            GLib.source_remove(self._pulse_source_id)
            self._pulse_source_id = None
        self.progress.set_fraction(final_fraction)

    def _on_first_configure(self, _win, event):
        if not self._initial_split_set and event.width > 100:
            self._initial_split_set = True
            self._reset_panes()

    def _on_key_press(self, _win, event):
        mods = event.state & Gtk.accelerator_get_default_mod_mask()
        if mods != Gdk.ModifierType.CONTROL_MASK:
            return False

        keyval = Gdk.keyval_to_lower(event.keyval)
        if keyval == Gdk.KEY_q:
            self._on_destroy(self)
            return True
        if keyval == Gdk.KEY_f:
            self.ent_search.grab_focus()
            return True
        if keyval == Gdk.KEY_r:
            if not self.busy:
                self._on_refresh(self.btn_refresh)
            return True
        if keyval == Gdk.KEY_u:
            if not self.busy:
                self._on_upgrade(self.btn_upgrade)
            return True
        if keyval == Gdk.KEY_i:
            if not self.busy:
                self.btn_installed.set_active(not self.btn_installed.get_active())
            return True
        if keyval == Gdk.KEY_z:
            if not self.busy:
                self._on_undo(self.btn_undo)
            return True
        if keyval == Gdk.KEY_t:
            self.btn_term.set_active(not self.btn_term.get_active())
            return True
        if keyval == Gdk.KEY_y:
            if not self.busy:
                self._on_apply(self.btn_apply)
            return True
        return False

    def _build_ui(self):
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        root.set_border_width(8)
        self.add(root)

        top = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        root.pack_start(top, False, False, 0)

        self.btn_refresh = themed_icon_button(["view-refresh", "reload"], "Refresh catalog (Ctrl+R)")
        self.btn_refresh.connect("clicked", self._on_refresh)
        top.pack_start(self.btn_refresh, False, False, 0)

        self.btn_upgrade = themed_icon_button(
            UPGRADE_BUTTON_ICON_CANDIDATES,
            "Upgrade installed packages (Ctrl+U)"
        )
        self.btn_upgrade.connect("clicked", self._on_upgrade)
        top.pack_start(self.btn_upgrade, False, False, 0)

        self.btn_installed = themed_icon_button(
            INSTALLED_TOGGLE_ICON_CANDIDATES,
            "Show installed only (Ctrl+I)",
            toggle=True
        )
        self.btn_installed.connect("toggled", lambda *_: self._refresh_list())
        top.pack_start(self.btn_installed, False, False, 0)

        self.btn_term = themed_icon_button(
            ["utilities-terminal", "terminal"],
            "Toggle terminal output (Ctrl+T)",
            toggle=True
        )
        self._term_sig = self.btn_term.connect("toggled", self._on_term_toggled)
        top.pack_start(self.btn_term, False, False, 0)

        self.btn_undo = themed_icon_button(UNDO_BUTTON_ICON_CANDIDATES, "Undo pending selections (Ctrl+Z)")
        self.btn_undo.connect("clicked", self._on_undo)
        top.pack_start(self.btn_undo, False, False, 0)

        self.btn_apply = themed_icon_button(["emblem-ok", "gtk-apply"], "Apply staged changes (Ctrl+Y)")
        self.btn_apply.connect("clicked", self._on_apply)
        top.pack_start(self.btn_apply, False, False, 0)

        self.ent_search = Gtk.SearchEntry()
        self.ent_search.set_placeholder_text("Search")
        self.ent_search.set_tooltip_text("Search all packages (Ctrl+F)")
        self.ent_search.set_width_chars(24)
        self.ent_search.connect("search-changed", lambda *_: self._refresh_list())
        top.pack_start(self.ent_search, False, False, 4)

        self.btn_about = themed_icon_button(ABOUT_ICON_CANDIDATES, "About Agouti Package Manager")
        self.btn_about.connect("clicked", self._on_show_about)
        top.pack_end(self.btn_about, False, False, 0)

        self.btn_settings = themed_icon_button(SETTINGS_ICON_CANDIDATES, "Settings")
        self.btn_settings.connect("clicked", self._on_open_settings)
        top.pack_end(self.btn_settings, False, False, 0)

        self.left_paned = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL)
        root.pack_start(self.left_paned, True, True, 0)

        cat_frame = Gtk.Frame(label="Categories")
        cat_frame.set_size_request(145, -1)
        cat_sw = Gtk.ScrolledWindow()
        cat_sw.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        self.cat_list = Gtk.ListBox()
        self.cat_list.connect("row-selected", self._on_cat_selected)
        cat_sw.add(self.cat_list)
        cat_frame.add(cat_sw)
        self.left_paned.pack1(cat_frame, resize=False, shrink=False)

        self.pkg_desc_paned = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL)
        self.left_paned.pack2(self.pkg_desc_paned, resize=True, shrink=False)

        pkg_frame = Gtk.Frame(label="Packages")
        pkg_frame.set_size_request(220, -1)
        pkg_sw = Gtk.ScrolledWindow()
        pkg_sw.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)

        self.store = Gtk.ListStore(bool, str)
        self.tree = Gtk.TreeView(model=self.store)

        toggle_renderer = Gtk.CellRendererToggle()
        toggle_renderer.connect("toggled", self._on_toggle_cell)
        col_chk = Gtk.TreeViewColumn("✓", toggle_renderer, active=0)
        col_chk.set_sizing(Gtk.TreeViewColumnSizing.FIXED)
        col_chk.set_fixed_width(40)
        self.tree.append_column(col_chk)

        col_pkg = Gtk.TreeViewColumn("Package", Gtk.CellRendererText(), text=1)
        col_pkg.set_expand(True)
        self.tree.append_column(col_pkg)

        self.tree.get_selection().connect("changed", self._on_pkg_selected)
        pkg_sw.add(self.tree)
        pkg_frame.add(pkg_sw)
        self.pkg_desc_paned.pack1(pkg_frame, resize=True, shrink=False)

        desc_frame = Gtk.Frame(label="Description")
        desc_frame.set_size_request(300, -1)
        desc_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        desc_box.set_border_width(10)
        desc_frame.add(desc_box)

        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        self.img_app = Gtk.Image.new_from_icon_name("application-x-executable", Gtk.IconSize.DIALOG)
        header.pack_start(self.img_app, False, False, 0)

        meta = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        self.lbl_title = Gtk.Label(label="Select a package", xalign=0)
        self.lbl_title.set_ellipsize(Pango.EllipsizeMode.END)
        self.lbl_title.set_max_width_chars(28)
        self.lbl_title.get_style_context().add_class("title-4")
        self.lbl_cat = Gtk.Label(label="", xalign=0)
        self.lbl_cat.set_ellipsize(Pango.EllipsizeMode.END)
        self.lbl_cat.set_opacity(0.7)
        meta.pack_start(self.lbl_title, False, False, 0)
        meta.pack_start(self.lbl_cat, False, False, 0)
        header.pack_start(meta, True, True, 0)
        desc_box.pack_start(header, False, False, 0)

        desc_box.pack_start(Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL), False, False, 2)

        self.txt_desc = Gtk.TextView()
        self.txt_desc.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        self.txt_desc.set_editable(False)
        self.txt_desc.set_cursor_visible(False)
        desc_sw = Gtk.ScrolledWindow()
        desc_sw.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        desc_sw.add(self.txt_desc)
        desc_box.pack_start(desc_sw, True, True, 0)

        self.shot_event_box = Gtk.EventBox()
        self.shot_event_box.set_above_child(True)
        self.shot_event_box.add_events(Gdk.EventMask.BUTTON_PRESS_MASK)
        self.shot_event_box.set_tooltip_text("Click screenshot to enlarge")
        self.shot_event_box.connect("button-press-event", self._on_shot_clicked)
        self.img_shot = Gtk.Image()
        self.img_shot.set_halign(Gtk.Align.CENTER)
        self.shot_event_box.add(self.img_shot)
        self.shot_event_box.set_no_show_all(True)
        self.shot_event_box.hide()
        desc_box.pack_end(self.shot_event_box, False, False, 4)

        self.pkg_desc_paned.pack2(desc_frame, resize=False, shrink=False)

        self.revealer = Gtk.Revealer()
        self.revealer.set_transition_type(Gtk.RevealerTransitionType.SLIDE_DOWN)
        self.revealer.set_reveal_child(False)

        term_frame = Gtk.Frame(label="Terminal Output")
        term_outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        term_outer.set_border_width(6)
        term_sw = Gtk.ScrolledWindow()
        term_sw.set_size_request(-1, 145)
        self.txt_term = Gtk.TextView()
        self.txt_term.set_editable(False)
        self.txt_term.set_monospace(True)
        self.term_buf = self.txt_term.get_buffer()
        term_sw.add(self.txt_term)
        term_outer.pack_start(term_sw, True, True, 0)

        input_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.ent_term_input = Gtk.Entry()
        self.ent_term_input.set_placeholder_text("Type input for running command and press Enter...")
        self.ent_term_input.connect("activate", self._on_terminal_input_activate)
        self.btn_term_send = Gtk.Button(label="Send")
        self.btn_term_send.set_relief(Gtk.ReliefStyle.NONE)
        self.btn_term_send.connect("clicked", self._on_terminal_input_activate)
        self.btn_term_stop = Gtk.Button(label="Stop")
        self.btn_term_stop.set_relief(Gtk.ReliefStyle.NONE)
        self.btn_term_stop.connect("clicked", self._on_stop_active_process)
        input_row.pack_start(self.ent_term_input, True, True, 0)
        input_row.pack_start(self.btn_term_send, False, False, 0)
        input_row.pack_start(self.btn_term_stop, False, False, 0)
        term_outer.pack_start(input_row, False, False, 0)

        term_frame.add(term_outer)
        self.revealer.add(term_frame)
        root.pack_start(self.revealer, False, False, 0)

        bottom = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.lbl_status = Gtk.Label(label="Ready.", xalign=0)
        self.progress = Gtk.ProgressBar()
        self.progress.set_size_request(240, -1)
        bottom.pack_start(self.lbl_status, True, True, 0)
        bottom.pack_end(self.progress, False, False, 0)
        root.pack_start(bottom, False, False, 0)

        self._apply_busy_css()

    def _send_input_to_active_proc(self, reply):
        payload = (reply + "\n").encode("utf-8")
        master_fd = self._active_pty_master_fd
        proc = self._active_proc
        if master_fd is not None:
            os.write(master_fd, payload)
            return True
        if proc and proc.poll() is None and proc.stdin:
            proc.stdin.write(payload)
            proc.stdin.flush()
            return True
        return False

    def _on_terminal_input_activate(self, _widget):
        reply = self.ent_term_input.get_text()
        self.ent_term_input.set_text("")
        proc = self._active_proc
        if proc and proc.poll() is None:
            try:
                if self._send_input_to_active_proc(reply):
                    self._log(f"> {reply if reply else '<ENTER>'}")
                    self._waiting_for_input = False
            except Exception as exc:
                self._log(f"[input error: {exc}]")

    def _on_stop_active_process(self, _btn):
        proc = self._active_proc
        if proc and proc.poll() is None:
            _terminate_proc_group(proc)
            self._close_active_pty()
            self._waiting_for_input = False
            self._log("^C (process stopped)")

    def _on_shot_clicked(self, _box, event):
        if getattr(event, "type", None) != Gdk.EventType.BUTTON_PRESS or event.button != 1 or not self._current_shot_path:
            return False
        pixbuf = self._load_pixbuf_scaled(self._current_shot_path, 920, 620)
        if not pixbuf:
            return False

        dlg = Gtk.Dialog(
            title=f"Screenshot — {self.selected_name or 'Preview'}",
            transient_for=self,
            modal=True,
            flags=0,
        )
        btn_close = _make_action_button("Close", "❌", ["window-close", "gtk-close"])
        dlg.add_action_widget(btn_close, Gtk.ResponseType.CLOSE)

        box = dlg.get_content_area()
        box.set_border_width(12)
        img = Gtk.Image.new_from_pixbuf(pixbuf)
        box.pack_start(img, True, True, 0)

        dlg.show_all()
        dlg.run()
        dlg.destroy()
        return True

    def _on_show_about(self, _btn):
        dlg = Gtk.Dialog(title=f"About {APP_SHORT_NAME}", transient_for=self, modal=True, flags=0)
        btn_close = _make_action_button("Close", "✓", ["emblem-ok", "window-close"])
        dlg.add_action_widget(btn_close, Gtk.ResponseType.CLOSE)

        area = dlg.get_content_area()
        area.set_border_width(16)
        area.set_spacing(10)

        title_lbl = Gtk.Label(xalign=0)
        title_lbl.set_markup(
            f"<big><b>{html.escape(APP_FULL_NAME)}</b></big>  "
            f"<span alpha='70%'>v{html.escape(APP_VERSION)}</span>"
        )
        area.pack_start(title_lbl, False, False, 0)

        desc_lbl = Gtk.Label(
            label=(
                "A lightweight GTK 3 package manager GUI frontend acting as a wrapper around the "
                "appman / am engine for managing portable AppImage applications.\n\n"
                "Named after the agouti—a small, nimble relative of the capybara that gets along "
                "easily with other animals—built for fast, friendly everyday use."
            ),
            xalign=0,
        )
        desc_lbl.set_line_wrap(True)
        desc_lbl.set_max_width_chars(56)
        area.pack_start(desc_lbl, False, False, 0)

        area.pack_start(Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL), False, False, 2)

        links_lbl = Gtk.Label(xalign=0)
        links_lbl.set_use_markup(True)
        links_lbl.set_markup(
            f'Project page: <a href="{html.escape(APP_WEBSITE)}">{html.escape(APP_WEBSITE)}</a>\n'
            f'© 2026 {html.escape(APP_AUTHOR)}\n'
            f'© 2026 PrimeNetwerx (<a href="{html.escape(PRIMENETWERX_URL)}">primenetwerx.com</a>)'
        )
        area.pack_start(links_lbl, False, False, 0)

        dlg.show_all()
        dlg.run()
        dlg.destroy()

    def _on_open_settings(self, _btn):
        dlg = Gtk.Dialog(title="Settings", transient_for=self, modal=True, flags=0)
        btn_ok = _make_action_button("OK", "✓", ["emblem-ok", "object-select", "gtk-ok"])
        btn_cancel = _make_action_button("Cancel", "❌", ["window-close", "process-stop", "gtk-cancel"])
        dlg.add_action_widget(btn_ok, Gtk.ResponseType.OK)
        dlg.add_action_widget(btn_cancel, Gtk.ResponseType.CANCEL)

        area = dlg.get_content_area()
        area.set_border_width(14)
        area.set_spacing(10)

        eng_hdr = Gtk.Label(xalign=0)
        eng_hdr.set_markup("<b>Engine</b>")
        area.pack_start(eng_hdr, False, False, 0)

        rb_appman = Gtk.RadioButton.new_with_label(None, "appman (User space)")
        rb_am = Gtk.RadioButton.new_with_label_from_widget(rb_appman, "am (System-wide)")
        if self.cli_cmd == "am":
            rb_am.set_active(True)
        else:
            rb_appman.set_active(True)

        lbl_appman_help = Gtk.Label(
            label="Installs AppImages for the current user (typically ~/Applications) without requiring root.",
            xalign=0,
            margin_start=20,
        )
        lbl_appman_help.set_line_wrap(True)
        lbl_appman_help.set_max_width_chars(56)
        lbl_appman_help.set_opacity(0.8)

        lbl_am_help = Gtk.Label(
            label="Installs AppImages system-wide and requires root / sudo privileges.",
            xalign=0,
            margin_start=20,
        )
        lbl_am_help.set_line_wrap(True)
        lbl_am_help.set_max_width_chars(56)
        lbl_am_help.set_opacity(0.8)

        area.pack_start(rb_appman, False, False, 0)
        area.pack_start(lbl_appman_help, False, False, 0)
        area.pack_start(rb_am, False, False, 0)
        area.pack_start(lbl_am_help, False, False, 0)

        btn_install_engine = Gtk.Button(label="Install Selected Engine")
        btn_install_engine.set_halign(Gtk.Align.START)
        area.pack_start(btn_install_engine, False, False, 4)

        area.pack_start(Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL), False, False, 2)

        src_hdr = Gtk.Label(xalign=0)
        src_hdr.set_markup("<b>Catalog Source</b>")
        area.pack_start(src_hdr, False, False, 0)

        rb_cli_first = Gtk.RadioButton.new_with_label(None, "appman / am list + website categories")
        rb_web_first = Gtk.RadioButton.new_with_label_from_widget(
            rb_cli_first, "Website first (appman / am list fallback) (Default)"
        )
        if self.catalog_source == "web_first":
            rb_web_first.set_active(True)
        else:
            rb_cli_first.set_active(True)

        area.pack_start(rb_cli_first, False, False, 0)
        area.pack_start(rb_web_first, False, False, 0)

        chk_emoji = Gtk.CheckButton(label="Show category emoji icons")
        chk_emoji.set_active(self.show_category_emojis)
        area.pack_start(chk_emoji, False, False, 4)

        def _selected_engine_choice():
            return "am" if rb_am.get_active() else "appman"

        def _on_install_engine_clicked(_b):
            chosen_eng = _selected_engine_choice()
            dlg.response(Gtk.ResponseType.CANCEL)
            self._install_engine(chosen_eng)

        btn_install_engine.connect("clicked", _on_install_engine_clicked)

        dlg.show_all()
        resp = dlg.run()
        chosen_eng = _selected_engine_choice()
        chosen_source = "web_first" if rb_web_first.get_active() else "cli_first"
        chosen_emoji = chk_emoji.get_active()
        dlg.destroy()

        if resp == Gtk.ResponseType.OK:
            engine_changed = chosen_eng != self.cli_cmd
            source_changed = chosen_source != self.catalog_source
            emoji_changed = chosen_emoji != self.show_category_emojis

            self.cli_cmd = chosen_eng
            self.catalog_source = chosen_source
            self.show_category_emojis = chosen_emoji
            self.apps_dir = detect_apps_directory(self.cli_cmd)

            self._rescan_installed_for_current_engine()
            self._populate_categories()
            self._refresh_list()
            self._save_cache()

            if source_changed:
                self._on_refresh(None)
            elif engine_changed:
                self.lbl_status.set_text(
                    f"Switched engine to {self.cli_cmd} ({self.apps_dir}). Rescanned installed apps."
                )
            elif emoji_changed:
                self.lbl_status.set_text("Updated category emoji display setting.")

    def _reveal_terminal_for_input(self):
        self._set_terminal_open(True)
        self.ent_term_input.grab_focus()
        return False

    def _run_interactive_command(self, cmd_args, use_bash_c=False, auto_choice=None, auto_choice_keywords=()):
        env = non_interactive_env()
        master_fd, slave_fd = pty.openpty()

        def _preexec():
            os.setsid()
            try:
                import fcntl, termios
                fcntl.ioctl(slave_fd, termios.TIOCSCTTY, 0)
            except Exception:
                pass

        argv = ["bash", "-c", cmd_args] if use_bash_c else cmd_args
        proc = subprocess.Popen(
            argv,
            stdin=slave_fd,
            stdout=slave_fd,
            stderr=slave_fd,
            env=env,
            preexec_fn=_preexec,
            close_fds=True,
        )
        os.close(slave_fd)

        self._active_proc = proc
        self._active_pty_master_fd = master_fd
        self._waiting_for_input = False

        is_remove_cmd = (not use_bash_c) and ("-r" in cmd_args)
        last_output_time = time.monotonic()
        last_partial_time = None
        partial_buf = ""
        lines = []
        auto_sent = False
        remove_nudge_sent = False

        def _clean_chunk(text):
            return ANSI_RE.sub("", text.replace("\r\n", "\n").replace("\r", "\n"))

        def _emit_line(line_txt):
            nonlocal last_output_time, last_partial_time
            s = line_txt.strip()
            if not s or "tput: no value for $term" in s.lower():
                return
            last_output_time = time.monotonic()
            last_partial_time = None
            self._waiting_for_input = False
            lines.append(s)
            GLib.idle_add(self._log, f"  {s}")

        while proc.poll() is None:
            now = time.monotonic()
            readable, _, _ = select.select([master_fd], [], [], 0.2)
            if readable:
                try:
                    chunk = os.read(master_fd, 4096)
                except OSError:
                    break
                if not chunk:
                    break
                clean_txt = _clean_chunk(decode_cli_bytes(chunk))
                combined = partial_buf + clean_txt
                parts = combined.split("\n")
                partial_buf = parts.pop() if parts else ""
                for completed in parts:
                    _emit_line(completed)
                if partial_buf.strip():
                    last_partial_time = time.monotonic()
                    last_output_time = time.monotonic()
                continue

            recent_check = list(lines[-8:])
            if partial_buf.strip():
                recent_check.append(partial_buf.strip())
            has_yn_prompt = any("[y/n]" in ln.lower() or "(y/n)" in ln.lower() for ln in recent_check)

            if is_remove_cmd and has_yn_prompt and not remove_nudge_sent and (now - last_output_time) >= 0.4:
                remove_nudge_sent = True
                try:
                    if self._send_input_to_active_proc("y"):
                        self._waiting_for_input = False
                        GLib.idle_add(self._log, "> y (auto-confirmed remove)")
                        last_output_time = time.monotonic()
                        last_partial_time = None
                        partial_buf = ""
                        continue
                except Exception:
                    pass

            if is_remove_cmd and not remove_nudge_sent and not has_yn_prompt and (now - last_output_time) >= 2.2:
                remove_nudge_sent = True
                try:
                    if self._send_input_to_active_proc(""):
                        GLib.idle_add(self._log, "> <ENTER> (auto-nudge for silent remove)")
                        last_output_time = time.monotonic()
                        last_partial_time = None
                        partial_buf = ""
                        continue
                except Exception:
                    pass

            recent = list(lines[-16:])
            if partial_buf.strip():
                recent.append(partial_buf.strip())

            joined_low = " ".join(recent[-10:]).lower()
            if (
                auto_choice is not None
                and not auto_sent
                and auto_choice_keywords
                and any(kw in joined_low for kw in auto_choice_keywords)
                and (now - last_output_time) >= 1.0
            ):
                auto_sent = True
                try:
                    self._send_input_to_active_proc(auto_choice)
                    GLib.idle_add(self._log, f"> {auto_choice} (auto-selected)")
                    last_output_time = time.monotonic()
                    last_partial_time = None
                    partial_buf = ""
                    continue
                except Exception:
                    pass

            partial_waiting = (
                partial_buf.strip() != ""
                and last_partial_time is not None
                and (now - last_partial_time) >= 1.2
            )
            quiet_waiting = (now - last_output_time) >= 3.5 and len(lines) > 0

            if not self._waiting_for_input and (
                partial_waiting
                or ((now - last_output_time) >= 2.0 and _looks_like_real_prompt(recent))
                or quiet_waiting
            ):
                if partial_buf.strip():
                    p_txt = partial_buf.strip()
                    partial_buf = ""
                    last_partial_time = None
                    lines.append(p_txt)
                    GLib.idle_add(self._log, f"  {p_txt}")
                self._waiting_for_input = True
                GLib.idle_add(self._reveal_terminal_for_input)
                last_output_time = time.monotonic()

        drain_deadline = time.monotonic() + 1.0
        while time.monotonic() < drain_deadline:
            readable, _, _ = select.select([master_fd], [], [], 0.05)
            if not readable:
                break
            try:
                chunk = os.read(master_fd, 4096)
            except OSError:
                break
            if not chunk:
                break
            clean_txt = _clean_chunk(decode_cli_bytes(chunk))
            combined = partial_buf + clean_txt
            parts = combined.split("\n")
            partial_buf = parts.pop() if parts else ""
            for completed in parts:
                _emit_line(completed)

        if partial_buf.strip():
            _emit_line(partial_buf)

        try:
            rc = proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            _terminate_proc_group(proc)
            try:
                rc = proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                rc = proc.returncode if proc.returncode is not None else 1
        self._close_active_pty()
        self._active_proc = None
        self._waiting_for_input = False
        return rc

    def _install_engine(self, engine_name):
        eng = "am" if engine_name == "am" else "appman"
        target_choice = "1" if eng == "am" else "2"
        self._log(f"$ curl -s {AM_INSTALLER_URL} | bash  [target: {eng}, option {target_choice}]")

        def run_installer():
            self._set_busy(True)
            self._start_progress_pulse()
            self.lbl_status.set_text(f"Installing {eng} engine...")

            cmd_str = (
                f'curl -fsSL "{AM_INSTALLER_URL}" -o /tmp/AM-INSTALLER && '
                f'chmod +x /tmp/AM-INSTALLER && /tmp/AM-INSTALLER; '
                f'rm -f /tmp/AM-INSTALLER'
            )
            try:
                self._run_interactive_command(
                    cmd_str,
                    use_bash_c=True,
                    auto_choice=target_choice,
                    auto_choice_keywords=("local installation", "system installation"),
                )
            except Exception as exc:
                GLib.idle_add(self._log, f"  [installer error: {exc}]")

            def done():
                self.cli_cmd = eng
                self.apps_dir = detect_apps_directory(self.cli_cmd)
                self._rescan_installed_for_current_engine()
                self._save_cache()
                self._refresh_list()
                self._set_busy(False)
                self._stop_progress_pulse(1.0)
                GLib.timeout_add(1500, lambda: self.progress.set_fraction(0.0) or False)
                self.lbl_status.set_text(f"Engine setup finished ({self.cli_cmd}).")

            GLib.idle_add(done)

        threading.Thread(target=run_installer, daemon=True).start()

    def _rescan_installed_for_current_engine(self):
        self.apps_dir = detect_apps_directory(self.cli_cmd)
        installed_set = scan_installed_apps(self.apps_dir, self.cli_cmd)
        existing_names = {a["name"] for a in self.apps}
        for name in sorted(installed_set):
            if name not in existing_names and _is_valid_pkg_name(name):
                self.apps.append({
                    "name": name,
                    "ver": "",
                    "cat": "Uncategorized",
                    "desc": f"Installed via {self.cli_cmd} in {self.apps_dir}.",
                    "icon_url": f"{BASE_WEB_URL}/icons/{name}.webp",
                    "shot_url": None,
                    "installed": True,
                    "checked": True,
                })
        for a in self.apps:
            is_inst = a["name"] in installed_set
            a["installed"] = is_inst
            a["checked"] = is_inst

    def _apply_busy_css(self):
        css = "list, treeview { opacity: 0.55; }" if self.busy else "list, treeview { opacity: 1.0; }"
        self._state_css.load_from_data(css.encode("utf-8"))

    def _save_cache(self):
        try:
            payload = {
                "updated_at": time.time(),
                "engine": self.cli_cmd,
                "catalog_source": self.catalog_source,
                "show_category_emojis": self.show_category_emojis,
                "site_category_order": self.site_category_order,
                "apps_dir": self.apps_dir,
                "apps": [
                    {
                        "name": a["name"],
                        "ver": a.get("ver", ""),
                        "cat": a.get("cat", "Uncategorized"),
                    "cats": list(a.get("cats") or [a.get("cat", "Uncategorized")]),
                    "cats": list(a.get("cats") or [a.get("cat", "Uncategorized")]),
                        "desc": a.get("desc", ""),
                        "icon_url": a.get("icon_url"),
                        "shot_url": a.get("shot_url"),
                        "installed": bool(a.get("installed", False)),
                    }
                    for a in self.apps
                ],
            }
            with open(DATA_FILE, "w", encoding="utf-8") as f:
                json.dump(payload, f, indent=2)
        except OSError:
            pass

    def _load_cached_or_initial_data(self):
        if os.path.isfile(DATA_FILE):
            try:
                with open(DATA_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                saved_eng = data.get("engine")
                if saved_eng in ("appman", "am"):
                    self.cli_cmd = saved_eng
                saved_src = data.get("catalog_source", "web_first")
                if saved_src in ("cli_first", "web_first"):
                    self.catalog_source = saved_src
                if isinstance(data.get("show_category_emojis"), bool):
                    self.show_category_emojis = data["show_category_emojis"]
                if isinstance(data.get("site_category_order"), list):
                    self.site_category_order = [str(c) for c in data["site_category_order"]]
            except Exception:
                pass

        self.apps_dir = detect_apps_directory(self.cli_cmd)
        installed_set = scan_installed_apps(self.apps_dir, self.cli_cmd)

        if os.path.isfile(DATA_FILE):
            try:
                with open(DATA_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                cached_apps = data.get("apps", [])
                if len(cached_apps) > len(installed_set):
                    self.apps = []
                    for item in cached_apps:
                        name = item["name"].lower()
                        if not _is_valid_pkg_name(name):
                            continue
                        is_inst = name in installed_set
                        self.apps.append({
                            "name": name,
                            "ver": item.get("ver", ""),
                            "cat": item.get("cat") or "Uncategorized",
                            "desc": item.get("desc", ""),
                            "icon_url": item.get("icon_url") or f"{BASE_WEB_URL}/icons/{name}.webp",
                            "shot_url": item.get("shot_url"),
                            "installed": is_inst,
                            "checked": is_inst,
                        })
                    self._populate_categories()
                    self._refresh_list()
                    self.lbl_status.set_text(
                        f"Loaded {len(self.apps)} cached apps ({len(installed_set)} installed)."
                    )
                    return
            except Exception:
                pass

        self.apps = [
            {
                "name": name,
                "ver": "",
                "cat": "Uncategorized",
                "desc": f"Installed AppImage in {self.apps_dir}.",
                "icon_url": f"{BASE_WEB_URL}/icons/{name}.webp",
                "shot_url": None,
                "installed": True,
                "checked": True,
            }
            for name in sorted(installed_set)
        ]
        self._populate_categories()
        self._refresh_list()
        self._on_refresh(None)

    def _ordered_category_names(self):
        ordered = ["All"]
        for c in self.site_category_order:
            norm = _normalize_category_label(c)
            if norm and norm not in ordered:
                ordered.append(norm)
        present = {_normalize_category_label(a.get("cat") or "Uncategorized") for a in self.apps}
        for c in sorted(present):
            if c and c not in ordered:
                ordered.append(c)
        return ordered

    def _build_category_row_widget(self, cat_name):
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        box.set_margin_start(8)
        box.set_margin_end(8)
        box.set_margin_top(5)
        box.set_margin_bottom(5)

        if self.show_category_emojis:
            icon_name = resolve_icon_name(_icon_candidates_for_category(cat_name))
            if icon_name:
                img = Gtk.Image.new_from_icon_name(icon_name, Gtk.IconSize.MENU)
                box.pack_start(img, False, False, 0)
            else:
                emo = Gtk.Label(label=_emoji_for_category(cat_name))
                box.pack_start(emo, False, False, 0)

        lbl = Gtk.Label(label=cat_name, xalign=0)
        lbl.set_ellipsize(Pango.EllipsizeMode.END)
        box.pack_start(lbl, True, True, 0)
        return box

    def _populate_categories(self):
        prev_cat = self.current_cat
        for child in list(self.cat_list.get_children()):
            self.cat_list.remove(child)

        cats = self._ordered_category_names()
        for c in cats:
            row = Gtk.ListBoxRow()
            row._cat_name = c
            row.add(self._build_category_row_widget(c))
            self.cat_list.add(row)
        self.cat_list.show_all()

        target_idx = cats.index(prev_cat) if prev_cat in cats else 0
        target_row = self.cat_list.get_row_at_index(target_idx)
        if target_row:
            self.cat_list.select_row(target_row)

    def _refresh_list(self):
        self._updating_list = True
        q = self.ent_search.get_text().strip().lower()
        only_inst = self.btn_installed.get_active()
        selected_cat = (self.current_cat or "All").strip()
        selected_cat_low = selected_cat.lower()
        self.store.clear()

        rows = [
            a for a in self.apps
            if (
                q
                or selected_cat_low == "all"
                or any(
                    (c or "Uncategorized").strip().lower() == selected_cat_low
                    for c in (a.get("cats") or [a.get("cat") or "Uncategorized"])
                )
            )
            and (not only_inst or a["installed"])
            and (not q or q in a["name"].lower() or q in (a.get("desc") or "").lower())
        ]

        for a in rows:
            self.store.append([a["checked"], a["name"]])
        self._updating_list = False

    def _on_cat_selected(self, _listbox, row):
        if row is None or self.busy:
            return
        cat_name = getattr(row, "_cat_name", None)
        if cat_name:
            self.current_cat = cat_name
            self._refresh_list()

    def _on_toggle_cell(self, _renderer, path):
        if self.busy:
            return
        it = self.store.get_iter(path)
        name = self.store.get_value(it, 1)
        new_val = not self.store.get_value(it, 0)
        self.store.set_value(it, 0, new_val)
        for a in self.apps:
            if a["name"] == name:
                a["checked"] = new_val
                break

    def _download_cached_media(self, url, target_dir, prefix):
        if not url:
            return None
        parsed = urllib.parse.urlparse(url)
        ext = os.path.splitext(parsed.path)[1].lower()
        if ext not in (".avif", ".webp", ".png", ".jpg", ".jpeg"):
            ext = ".webp"
        safe_prefix = re.sub(r"[^a-z0-9._-]", "_", prefix.lower())
        local_path = os.path.join(target_dir, f"{safe_prefix}{ext}")
        if os.path.isfile(local_path) and os.path.getsize(local_path) > 0:
            return local_path
        try:
            data = fetch_url_bytes(url, timeout=10)
            if not data:
                return None
            with open(local_path, "wb") as f:
                f.write(data)
            return local_path
        except Exception:
            return None

    def _load_pixbuf_scaled(self, file_path, max_w, max_h):
        pb = _decode_pixbuf_with_fallbacks(file_path)
        if not pb:
            return None
        try:
            w, h = pb.get_width(), pb.get_height()
            scale = min(max_w / max(1, w), max_h / max(1, h), 1.0)
            if scale < 1.0:
                pb = pb.scale_simple(max(1, int(w * scale)), max(1, int(h * scale)), GdkPixbuf.InterpType.BILINEAR)
            return pb
        except Exception:
            return None

    def _find_cached_file_by_prefix(self, folder, prefix):
        if not os.path.isdir(folder):
            return None
        safe_prefix = re.sub(r"[^a-z0-9._-]", "_", prefix.lower())
        for ext in (".avif", ".webp", ".png", ".jpg", ".jpeg"):
            cand = os.path.join(folder, f"{safe_prefix}{ext}")
            if os.path.isfile(cand) and os.path.getsize(cand) > 0:
                return cand
        return None

    def _update_description_media_async(self, app):
        self.img_app.set_from_icon_name("application-x-executable", Gtk.IconSize.DIALOG)
        self._current_shot_path = None
        self.img_shot.clear()
        self.shot_event_box.hide()

        app_name = app["name"]
        icon_url = app.get("icon_url") or f"{BASE_WEB_URL}/icons/{app_name}.webp"
        shot_url = app.get("shot_url")
        cached_shot = self._find_cached_file_by_prefix(SHOTS_CACHE_DIR, app_name)

        alloc_w = self.txt_desc.get_allocation().width
        shot_max_w = max(220, alloc_w - 12 if alloc_w > 40 else 340)
        shot_max_h = 180

        def worker():
            local_icon = self._download_cached_media(icon_url, ICONS_CACHE_DIR, app_name)
            icon_pb = self._load_pixbuf_scaled(local_icon, 48, 48)
            if icon_pb and self.selected_name == app_name:
                GLib.idle_add(self.img_app.set_from_pixbuf, icon_pb)

            shot_file = cached_shot
            if not shot_file:
                target_shot_url = shot_url
                if not target_shot_url:
                    try:
                        disc_icon, disc_shot = extract_media_urls_from_app_page(app_name)
                        if disc_icon and not app.get("icon_url"):
                            app["icon_url"] = disc_icon
                        if disc_shot:
                            app["shot_url"] = disc_shot
                            target_shot_url = disc_shot
                    except Exception:
                        target_shot_url = None
                if target_shot_url:
                    shot_file = self._download_cached_media(target_shot_url, SHOTS_CACHE_DIR, app_name)

            if shot_file and self.selected_name == app_name:
                shot_pb = self._load_pixbuf_scaled(shot_file, shot_max_w, shot_max_h)
                if shot_pb and self.selected_name == app_name:
                    def _show_shot():
                        if self.selected_name == app_name:
                            self._current_shot_path = shot_file
                            self.img_shot.set_from_pixbuf(shot_pb)
                            self.img_shot.show()
                            self.shot_event_box.show()
                            self.shot_event_box.queue_draw()
                    GLib.idle_add(_show_shot)

        threading.Thread(target=worker, daemon=True).start()

    def _on_pkg_selected(self, selection):
        if self._updating_list or self.busy:
            return
        model, it = selection.get_selected()
        if not it:
            return
        name = model.get_value(it, 1)
        self.selected_name = name
        app = next((a for a in self.apps if a["name"] == name), None)
        if not app:
            return

        ver_str = f"  ({app['ver']})" if app.get("ver") else ""
        self.lbl_title.set_text(f"{app['name']}{ver_str}")
        self.lbl_cat.set_text(format_category_label(app.get("cat") or "Uncategorized", self.show_category_emojis))
        self.txt_desc.get_buffer().set_text(app.get("desc") or "")
        self._update_description_media_async(app)

    def _set_terminal_open(self, open_state):
        self.btn_term.handler_block(self._term_sig)
        self.btn_term.set_active(open_state)
        self.btn_term.handler_unblock(self._term_sig)
        self.revealer.set_reveal_child(open_state)

    def _on_term_toggled(self, btn):
        self.revealer.set_reveal_child(btn.get_active())
        if btn.get_active():
            self.ent_term_input.grab_focus()

    def _log(self, msg):
        end_iter = self.term_buf.get_end_iter()
        self.term_buf.insert(end_iter, msg + "\n")
        self.txt_term.scroll_to_iter(self.term_buf.get_end_iter(), 0.0, False, 0.0, 0.0)

    def _set_busy(self, state):
        self.busy = state
        for w in (
            self.btn_refresh, self.btn_upgrade, self.btn_undo, self.btn_apply,
            self.btn_installed, self.ent_search, self.cat_list, self.tree,
            self.btn_settings, self.btn_about
        ):
            w.set_sensitive(not state)
        self._apply_busy_css()

    def _on_undo(self, _btn):
        changed = 0
        for a in self.apps:
            if a["checked"] != a["installed"]:
                a["checked"] = a["installed"]
                changed += 1
        self._refresh_list()
        if changed:
            self.lbl_status.set_text(f"Reverted {changed} pending selection(s).")
        else:
            self.lbl_status.set_text("No pending selections to revert.")

    def _query_cli_catalog(self, env):
        cli_apps = {}
        if not shutil.which(self.cli_cmd):
            GLib.idle_add(self._log, f"  [{self.cli_cmd} not found in PATH]")
            return cli_apps

        GLib.idle_add(self._log, f"$ {self.cli_cmd} -l")
        try:
            proc = subprocess.Popen(
                [self.cli_cmd, "-l"],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                env=env,
                start_new_session=True,
                bufsize=0,
            )
            last_name = None
            line_count = 0
            if proc.stdout:
                for raw_line in iter(proc.stdout.readline, b""):
                    line_count += 1
                    text_line = decode_cli_bytes(raw_line).rstrip("\r\n")
                    last_name = parse_cli_list_line(text_line, cli_apps, last_name)
                    if line_count % 250 == 0:
                        GLib.idle_add(
                            self.lbl_status.set_text,
                            f"Running {self.cli_cmd} -l... ({len(cli_apps)} apps found)"
                        )
            proc.wait(timeout=30)
            GLib.idle_add(self._log, f"  [parsed {len(cli_apps)} entries from {line_count} lines]")
        except Exception as exc:
            GLib.idle_add(self._log, f"  [{self.cli_cmd} -l error: {exc}]")
        return cli_apps

    def _on_refresh(self, _btn):
        pruned = prune_old_cache_files(CACHE_MAX_AGE_DAYS)
        self.apps_dir = detect_apps_directory(self.cli_cmd)
        source_mode = self.catalog_source
        self._set_busy(True)
        self._start_progress_pulse()
        self.lbl_status.set_text(f"Scanning installed apps and running {self.cli_cmd} -l...")
        if pruned:
            self._log(f"[cache] Pruned {pruned} file(s) older than {CACHE_MAX_AGE_DAYS} days.")

        def worker():
            installed_set = scan_installed_apps(self.apps_dir, self.cli_cmd)
            env = non_interactive_env()

            cli_apps = {}
            ordered_cats = []
            slug_to_cat = {}
            web_apps = {}

            def ui_status(msg):
                GLib.idle_add(self.lbl_status.set_text, msg)

            def ui_log(msg):
                GLib.idle_add(self._log, msg)

            if source_mode == "web_first":
                try:
                    ordered_cats, slug_to_cat, web_apps = discover_site_categories_and_apps(
                        status_cb=ui_status, log_cb=ui_log
                    )
                except Exception as exc:
                    ui_log(f"  [website catalog note: {exc}; falling back to {self.cli_cmd} -l]")
                    cli_apps = self._query_cli_catalog(env)
                if not web_apps and not cli_apps:
                    cli_apps = self._query_cli_catalog(env)
            else:
                cli_apps = self._query_cli_catalog(env)
                try:
                    ordered_cats, slug_to_cat, web_apps = discover_site_categories_and_apps(
                        status_cb=ui_status, log_cb=ui_log
                    )
                except Exception as exc:
                    ui_log(f"  [website category scan note: {exc}]")

            if source_mode == "web_first" and web_apps:
                base_map = {k: dict(v) for k, v in web_apps.items()}
                for k, v in cli_apps.items():
                    if k not in base_map:
                        base_map[k] = dict(v)
                    else:
                        if v.get("desc") and (
                            not base_map[k].get("desc")
                            or base_map[k]["desc"].startswith("AppImage listed under ")
                        ):
                            base_map[k]["desc"] = v["desc"]
                        if v.get("ver"):
                            base_map[k]["ver"] = v["ver"]
            else:
                base_map = {k: dict(v) for k, v in cli_apps.items()}
                for k, v in web_apps.items():
                    if k not in base_map:
                        base_map[k] = dict(v)
                    else:
                        mapped_cat = slug_to_cat.get(k) or v.get("cat")
                        if mapped_cat and mapped_cat != "Uncategorized":
                            base_map[k]["cat"] = mapped_cat
                        if v.get("desc") and not base_map[k].get("desc"):
                            base_map[k]["desc"] = v["desc"]

            existing_by_name = {a["name"]: a for a in self.apps}
            for name in installed_set:
                if name not in base_map and _is_valid_pkg_name(name):
                    base_map[name] = {
                        "name": name,
                        "ver": "",
                        "cat": slug_to_cat.get(name) or "Uncategorized",
                        "desc": f"Installed AppImage in {self.apps_dir}.",
                        "icon_url": f"{BASE_WEB_URL}/icons/{name}.webp",
                        "shot_url": None,
                    }

            merged = []
            for name in sorted(base_map.keys()):
                item = base_map[name]
                old = existing_by_name.get(name, {})
                is_inst = name in installed_set
                raw_cat = (
                    slug_to_cat.get(name)
                    or item.get("cat")
                    or old.get("cat")
                    or "Uncategorized"
                )
                cat_val = _normalize_category_label(raw_cat)
                cats_list = [_normalize_category_label(c) for c in (item.get("cats") or old.get("cats") or [cat_val]) if _normalize_category_label(c)]
                if cat_val and cat_val not in cats_list:
                    cats_list.insert(0, cat_val)
                if not cats_list:
                    cats_list = [cat_val]

                merged.append({
                    "name": name,
                    "ver": item.get("ver") or old.get("ver", ""),
                    "cat": cat_val,
                    "cats": cats_list,
                    "desc": item.get("desc") or old.get("desc", ""),
                    "icon_url": item.get("icon_url") or old.get("icon_url") or f"{BASE_WEB_URL}/icons/{name}.webp",
                    "shot_url": item.get("shot_url") or old.get("shot_url"),
                    "installed": is_inst,
                    "checked": is_inst,
                })

            def finish_ui():
                if ordered_cats:
                    self.site_category_order = ordered_cats
                self.apps = merged
                self._save_cache()
                self._populate_categories()
                self._refresh_list()
                self._set_busy(False)
                self._stop_progress_pulse(1.0)
                self._log(f"Catalog refresh complete ({len(self.site_category_order)} site categories).")
                self.lbl_status.set_text(
                    f"Ready. {len(self.apps)} apps ({len(installed_set)} installed)."
                )
                GLib.timeout_add(1500, lambda: self.progress.set_fraction(0.0) or False)

            GLib.idle_add(finish_ui)

        threading.Thread(target=worker, daemon=True).start()

    def _run_cli_sequence(self, commands, on_complete):
        self._set_busy(True)
        self._start_progress_pulse()

        def worker():
            total = max(1, len(commands))
            for idx, (args, status_msg, apply_state_fn) in enumerate(commands):
                cmd_str = " ".join(args)
                GLib.idle_add(self._log, f"$ {cmd_str}")
                GLib.idle_add(self.lbl_status.set_text, f"[{idx + 1}/{total}] {status_msg}")

                if not shutil.which(args[0]):
                    GLib.idle_add(self._log, f"  [{args[0]} not found in PATH]")
                    GLib.idle_add(self._stop_progress_pulse, (idx + 1) / total)
                    GLib.idle_add(self._start_progress_pulse)
                    continue

                try:
                    rc = self._run_interactive_command(args, use_bash_c=False)
                except Exception as exc:
                    GLib.idle_add(self._log, f"  [error launching {cmd_str}: {exc}]")
                    rc = 1

                if rc != 0:
                    GLib.idle_add(self._log, f"  [command exited with status {rc}]")
                if apply_state_fn and rc == 0:
                    GLib.idle_add(apply_state_fn)

                GLib.idle_add(self._stop_progress_pulse, (idx + 1) / total)
                if idx + 1 < total:
                    GLib.idle_add(self._start_progress_pulse)

            def finalize():
                self._rescan_installed_for_current_engine()
                self._save_cache()
                self._log("Done.")
                self.lbl_status.set_text("Ready.")
                self._set_busy(False)
                self._stop_progress_pulse(1.0)
                GLib.timeout_add(1500, lambda: self.progress.set_fraction(0.0) or False)
                self._refresh_list()
                if on_complete:
                    on_complete()

            GLib.idle_add(finalize)

        threading.Thread(target=worker, daemon=True).start()

    def _on_upgrade(self, _btn):
        installed = [a for a in self.apps if a["installed"]]
        if not installed:
            self.lbl_status.set_text("No installed packages to upgrade.")
            return
        steps = [
            ([self.cli_cmd, "-u"], f"Upgrading installed packages ({self.cli_cmd} -u)...", None)
        ]
        self._run_cli_sequence(steps, None)

    def _confirm_apply_changes(self, to_install, to_remove):
        dlg = Gtk.Dialog(title="Confirm Changes", transient_for=self, modal=True, flags=0)
        btn_ok = _make_action_button("OK", "✓", ["emblem-ok", "object-select", "gtk-ok"])
        btn_cancel = _make_action_button("Cancel", "❌", ["window-close", "process-stop", "gtk-cancel"])
        dlg.add_action_widget(btn_ok, Gtk.ResponseType.OK)
        dlg.add_action_widget(btn_cancel, Gtk.ResponseType.CANCEL)

        area = dlg.get_content_area()
        area.set_border_width(14)
        area.set_spacing(10)

        lbl_inst_hdr = Gtk.Label(xalign=0)
        lbl_inst_hdr.set_markup("<b>Packages to install:</b>")
        area.pack_start(lbl_inst_hdr, False, False, 0)

        inst_text = ", ".join(a["name"] for a in to_install) if to_install else "None"
        lbl_inst = Gtk.Label(label=inst_text, xalign=0, margin_start=12)
        lbl_inst.set_line_wrap(True)
        lbl_inst.set_max_width_chars(56)
        area.pack_start(lbl_inst, False, False, 0)

        lbl_rem_hdr = Gtk.Label(xalign=0)
        lbl_rem_hdr.set_markup("<b>Packages to remove:</b>")
        area.pack_start(lbl_rem_hdr, False, False, 0)

        rem_text = ", ".join(a["name"] for a in to_remove) if to_remove else "None"
        lbl_rem = Gtk.Label(label=rem_text, xalign=0, margin_start=12)
        lbl_rem.set_line_wrap(True)
        lbl_rem.set_max_width_chars(56)
        area.pack_start(lbl_rem, False, False, 0)

        dlg.show_all()
        resp = dlg.run()
        dlg.destroy()
        return resp == Gtk.ResponseType.OK

    def _on_apply(self, _btn):
        to_install = [a for a in self.apps if a["checked"] and not a["installed"]]
        to_remove = [a for a in self.apps if not a["checked"] and a["installed"]]
        if not to_install and not to_remove:
            self.lbl_status.set_text("No pending changes.")
            return

        if not self._confirm_apply_changes(to_install, to_remove):
            self.lbl_status.set_text("Apply cancelled.")
            return

        steps = []
        for app in to_install:
            def mark_installed(target=app):
                target["installed"] = True
                target["checked"] = True
            steps.append((
                [self.cli_cmd, "-i", app["name"]],
                f"Installing {app['name']}...",
                mark_installed,
            ))

        for app in to_remove:
            def mark_removed(target=app):
                target["installed"] = False
                target["checked"] = False
            steps.append((
                [self.cli_cmd, "-r", app["name"]],
                f"Removing {app['name']}...",
                mark_removed,
            ))

        self._run_cli_sequence(steps, None)


if __name__ == "__main__":
    win = AgoutiGtkWindow()
    win.show_all()
    Gtk.main()
