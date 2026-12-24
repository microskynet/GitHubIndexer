# GitHubIndexer

> **中文文档：[中文](readme_cn.md)** ｜ English

[![Build & Release](https://github.com/microskynet/GitHubIndexer/actions/workflows/release.yml/badge.svg)](https://github.com/microskynet/GitHubIndexer/actions/workflows/release.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Platforms](https://img.shields.io/badge/platforms-Windows%20%7C%20macOS%20%7C%20Linux-blue)](README.md)

A cross-platform desktop application for organizing the GitHub repositories you follow in a spreadsheet-like view: group them, fetch live metadata, and keep your own notes.

![GitHubIndexer screenshot](docs/screenshot.png)

## Features

| Column | Description |
| --- | --- |
| Owner/Repo | Clickable link that opens `https://github.com/<owner>/<repo>` in your default browser |
| Stars | Fetched live from the GitHub API, sortable numerically |
| Current Version | Latest Release tag; falls back to the latest Tag, or `—` if neither exists |
| Updated | Last push time (`pushed_at`), displayed in local time as `YYYY-MM-DD` |
| Note | Prefilled from the GitHub repository description on first add, then fully editable (recommended ~100 characters, limit 200); double-click a cell to edit inline, or right-click for a larger editor |

- **Groups**: A collapsible sidebar (toolbar `◧ Groups` or `Ctrl+B`; click the narrow strip on the left edge to reopen). Sidebar visibility and the active group are restored on restart. Add / rename / delete groups freely, move items via the table context menu, and deleting a group safely moves its items to *Ungrouped*.
- **Search**: The top search box filters repository name, version, and note within the current group in real time.
- **Add / Remove**: **+ Add Repo** reads the clipboard when opened and recognizes `owner/repo`, `github.com/owner/repo`, or a full GitHub repository URL inside arbitrary text. The new item joins the active group and is refreshed immediately. If it already exists, you are asked whether to update it (using the group chosen in the dialog, re-fetching metadata while preserving your note). Select a row and press `Delete` to remove the index entry — the GitHub repository itself is never touched.
- **Refresh**: `F5` refreshes the selection, `Ctrl+F5` refreshes all items, and the row context menu refreshes a single item. Requests run sequentially in a background thread with ETag conditional requests; when the API quota runs low, refresh skips gracefully with a notice.
- **Language**: Switch between Chinese (中文) and English at any time via the toolbar `🌐 中 / EN` button or **More → Language / 语言**. The first launch follows your system language, and your choice is remembered across restarts. All menus, dialogs, tooltips, status messages, error messages, and CSV headers follow the selected language.
- **Theme & Data**: Switch between dark and light themes from the toolbar; the **More** menu offers CSV export, opening/changing the data directory, fetch logs, and automatic refresh of stale data on startup.
- **Reliability**: Single-instance enforcement (launching a second copy activates the existing window instead of racing on the same data file); automatic backup and per-entry recovery of corrupted JSON, including BOM-prefixed files; retry on transient file locks from cloud sync or antivirus; queued refresh requests and background updates that never interrupt note editing; closes cleanly even when the network hangs.

## Downloads

Pre-built binaries are published on the [Releases](https://github.com/microskynet/GitHubIndexer/releases) page for three platforms, built automatically by GitHub Actions whenever a `v*` tag is pushed:

| Platform | Asset | How to run |
| --- | --- | --- |
| Windows (x86_64) | `GitHubIndexer-windows.exe` (also `.tar.gz`, includes `icon.ico`) | Double-click the `.exe`. Windowed build with an embedded icon and no console window; you can place it on the desktop or in the Start Menu. Windows SmartScreen may warn about an unsigned executable. |
| macOS (x86_64) | `GitHubIndexer-macos` (also `.tar.gz`, includes `icon.icns`) | Run `chmod +x GitHubIndexer-macos` and launch it. Built on `macos-15-intel` (Intel) with a macOS-standard `.icns` icon; on Apple Silicon it runs via Rosetta 2. If Gatekeeper blocks the unsigned app, run `xattr -d com.apple.quarantine GitHubIndexer-macos`. |
| Linux (x86_64) | `GitHubIndexer-linux` (also `.tar.gz`, includes `icon.png`) | Run `chmod +x GitHubIndexer-linux` inside a desktop session (X11/Wayland); use the bundled 512×512 `icon.png` for a `.desktop` launcher or AppImage. If Qt runtime libraries are missing, install your distribution's Qt6/XCB packages. |

## Building from Source

Requirements: Python 3.13 and a graphical desktop environment.

```bash
pip install PyQt6 pyinstaller
python main.py          # run directly from source
```

Package as a single-file, windowed executable with PyInstaller:

**Windows** (double-click `build.bat`, or run in Command Prompt / PowerShell):

```bat
pyinstaller --noconfirm --onefile --windowed --icon icon.ico --name GitHubIndexer main.py
```

**macOS** (uses the macOS-standard `icon.icns`):

```bash
pyinstaller --noconfirm --onefile --windowed --icon icon.icns --name GitHubIndexer main.py
```

**Linux** (ELF binaries do not embed icons; `icon.png` is provided for desktop launchers):

```bash
pyinstaller --noconfirm --onefile --windowed --name GitHubIndexer main.py
```

All three icon formats (`icon.ico`, `icon.icns`, `icon.png`) can be regenerated from the same drawing with `python make_icon.py`.

The CI workflow [`.github/workflows/release.yml`](.github/workflows/release.yml) runs these builds on `windows-latest`, `macos-15-intel`, and `ubuntu-latest`, then attaches all platform binaries and `.tar.gz` archives to the GitHub Release for the tag. It can also be triggered manually via **Run workflow**.

## Data Storage

Your index is stored in a local `data.json` file and written atomically. If the file becomes corrupted, it is backed up as `data.json.bak` and valid entries are recovered. The default location depends on your operating system:

| Platform | Default data directory |
| --- | --- |
| Windows | `%OneDrive%\Documents\GitHubIndexer` (or `Documents\GitHubIndexer` / `GitHubIndexer` in your user folder when OneDrive is unavailable) |
| macOS | `~/Library/Application Support/GitHubIndexer` |
| Linux / other | `$XDG_DATA_HOME/GitHubIndexer` (default `~/.local/share/GitHubIndexer`) |

On first run, existing data from older Windows locations (`%APPDATA%\GitHubIndexer\data.json` or the OneDrive Documents folder) is copied over automatically while keeping the old file as a backup. Use **More → Open Data Directory…** to open the folder or **Change Directory** to relocate your data (the choice is remembered in the platform config directory: `%APPDATA%\GitHubIndexer\location.json`, `~/Library/Application Support/GitHubIndexer/location.json`, or `$XDG_CONFIG_HOME/GitHubIndexer/location.json`). You can also set the `GITHUB_INDEXER_DATA` environment variable to specify a directory.

CSV exports escape text beginning with `= + - @` to prevent spreadsheet formula injection.

## GitHub API Rate Limits

The app uses the unauthenticated GitHub REST API (60 requests per hour) — no token required — and shows the remaining quota in the status bar. Unchanged repositories need only one conditional request, and version lookups are cached for 7 days while a repository has not changed, so routine refreshes use very little quota. If you need a higher limit, create a read-only token in GitHub settings and add it to the request headers in `github_api.py`.

## Project Structure

- `main.py` — application entry point and single-instance handling
- `ui.py` — main window, group tree, editable table, dialogs, and styling
- `github_api.py` — GitHub API client and background fetch worker
- `storage.py` — JSON persistence, cross-platform data paths, and group/item management
- `i18n.py` — Chinese/English string catalog and runtime language switching
- `make_icon.py` / `icon.ico`, `icon.icns`, `icon.png` — icon generator and platform icons (Windows / macOS / Linux)
- `docs/screenshot.png` — application screenshot
- `build.bat` — Windows PyInstaller packaging script
- `GitHubIndexer.spec` — PyInstaller spec file
- `.github/workflows/release.yml` — cross-platform build & release workflow

## License

Released under the [MIT License](LICENSE) — free to use, modify, and distribute.

---

**[中文文档](readme_cn.md)** | English
