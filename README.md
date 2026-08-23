<p align="center">
  <h1 align="center">🧹 CleanMyDownloads</h1>
  <p align="center">
    <strong>A modern CLI tool to organize cluttered folders and eliminate duplicate files.</strong>
  </p>
  <p align="center">
    <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/python-3.10%2B-blue?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.10+"></a>
    <a href="https://opensource.org/licenses/MIT"><img src="https://img.shields.io/badge/license-MIT-green?style=for-the-badge" alt="MIT License"></a>
    <a href="https://pypi.org/project/rich/"><img src="https://img.shields.io/badge/TUI-Rich-purple?style=for-the-badge&logo=rich" alt="Rich"></a>
    <a href="https://typer.tiangolo.com/"><img src="https://img.shields.io/badge/CLI-Typer-orange?style=for-the-badge" alt="Typer"></a>
    <img src="https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey?style=for-the-badge" alt="Platform">
  </p>
</p>

---

## ✨ Features

| Feature | Description |
|---|---|
| 📂 **Smart Organizer** | Sorts files into category folders (Documents, Images, Archives, Media, Code, Installers) by extension |
| 🔍 **Duplicate Finder** | SHA-256 hash analysis with size-based pre-filtering for fast, accurate detection |
| 🛡️ **Safe by Default** | `--dry-run` mode to preview all changes before they happen |
| 📦 **Backup Support** | Duplicates are moved to `_duplicates_backup/` instead of permanent deletion |
| 🎨 **Beautiful Output** | Rich tables, progress bars, panels, and colored terminal output |
| ⚡ **One Command** | Run `all` to organize + deduplicate in a single pass |

---

## 🚀 Installation

```bash
# Clone the repository
git clone https://github.com/erenbezgin/CleanMyDownloads.git
cd CleanMyDownloads

# Install in development mode
pip install -e .
```

After installation, two commands are available globally:

```bash
clean-my-downloads --help
cleandl --help              # shorthand alias
```

---

## 📖 Usage

### 📊 Scan — Analyze a Directory

```bash
clean-my-downloads scan ~/Downloads
```

```
┏━━━━━━━━━━━━━━━━┳━━━━━━━┳━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ Category       ┃ Files ┃ Size      ┃ Percentage                  ┃
┡━━━━━━━━━━━━━━━━╇━━━━━━━╇━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┩
│ 📄  Documents  │    12 │ 45.3 MB   │ ████████░░░░░░░░░░░░ 40.2%  │
│ 🖼️  Images     │     8 │ 23.1 MB   │ ████░░░░░░░░░░░░░░░░ 20.5%  │
│ 📦  Archives   │     5 │ 34.7 MB   │ ██████░░░░░░░░░░░░░░ 30.8%  │
│ 🎬  Media      │     3 │  9.6 MB   │ █░░░░░░░░░░░░░░░░░░░  8.5%  │
├────────────────┼───────┼───────────┼─────────────────────────────┤
│ TOTAL          │    28 │ 112.7 MB  │                             │
└────────────────┴───────┴───────────┴─────────────────────────────┘

╭──────────── 🔍 Duplicate Analysis ─────────────╮
│ 3 duplicate file(s) found across 2 group(s).   │
│ Wasted space: 12.4 MB                          │
│ Run clean-my-downloads dedup ~/Downloads        │
╰─────────────────────────────────────────────────╯
```

### 📂 Organize — Sort Files by Category

```bash
# Preview first (safe!)
clean-my-downloads organize ~/Downloads --dry-run

# Execute
clean-my-downloads organize ~/Downloads
```

### 🔍 Dedup — Find & Remove Duplicates

```bash
# Preview duplicates
clean-my-downloads dedup ~/Downloads --dry-run

# Move duplicates to backup folder
clean-my-downloads dedup ~/Downloads

# Permanently delete duplicates (skip confirmation)
clean-my-downloads dedup ~/Downloads --delete --yes
```

### 🚀 All — Full Pipeline

```bash
# Preview everything
clean-my-downloads all ~/Downloads --dry-run

# Organize + deduplicate
clean-my-downloads all ~/Downloads --yes
```

---

## 🗂️ Category Mapping

| Category | Extensions |
|---|---|
| 📄 Documents | `.pdf` `.docx` `.doc` `.txt` `.xlsx` `.xls` `.pptx` `.ppt` `.csv` `.epub` `.odt` `.rtf` |
| 🖼️ Images | `.png` `.jpg` `.jpeg` `.gif` `.svg` `.webp` `.ico` `.bmp` `.tiff` |
| 📦 Archives | `.zip` `.tar` `.gz` `.rar` `.7z` `.bz2` `.xz` |
| 💿 Installers | `.exe` `.msi` `.dmg` `.pkg` `.deb` `.rpm` `.appimage` |
| 🎬 Media | `.mp4` `.mkv` `.mp3` `.wav` `.mov` `.avi` `.flac` `.aac` `.ogg` `.webm` |
| 💻 Code | `.py` `.java` `.cpp` `.c` `.js` `.ts` `.html` `.css` `.json` `.sql` `.rb` `.go` `.rs` `.sh` `.bat` `.ps1` `.xml` `.yaml` `.yml` `.toml` `.md` `.ini` |
| 📁 Other | Everything else |

---

## 🏗️ Project Structure

```
CleanMyDownloads/
├── clean_my_downloads/
│   ├── __init__.py        # Package metadata & version
│   ├── __main__.py        # python -m support
│   ├── cli.py             # Typer CLI commands
│   ├── organizer.py       # File organization logic
│   ├── deduplicator.py    # Duplicate detection & cleanup
│   └── utils.py           # Shared utilities (hashing, formatting)
├── setup.py               # Package installation config
├── requirements.txt       # Dependencies
├── .gitignore             # Git ignore rules
├── LICENSE                # MIT License
└── README.md              # This file
```

---

## 🔒 Safety Features

- **Dry-run by default awareness**: Every destructive command supports `--dry-run` so you can preview changes before committing.
- **No overwrites**: When organizing, if a file with the same name exists at the destination, a timestamp suffix is appended.
- **Backup, not delete**: By default, `dedup` moves duplicates to `_duplicates_backup/` — no data is lost.
- **Interactive confirmation**: Cleanup requires explicit user confirmation unless `--yes` is passed.
- **Zero-byte skip**: Empty files are excluded from duplicate analysis.
- **Permission-safe**: Files that can't be read are skipped with a warning instead of crashing.

---

## 🛠️ Development

```bash
# Clone & install in editable mode
git clone https://github.com/erenbezgin/CleanMyDownloads.git
cd CleanMyDownloads
pip install -e .

# Run directly
clean-my-downloads scan .
python -m clean_my_downloads scan .
```

---

## 📝 License

This project is licensed under the [MIT License](LICENSE).

---

<p align="center">
  Made with ❤️ by <a href="https://github.com/erenbezgin">Eren Bezgin</a>
</p>
