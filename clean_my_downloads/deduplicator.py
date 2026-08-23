"""
Duplicate file finder & cleaner for CleanMyDownloads.

Uses SHA-256 hashing to identify byte-identical files, groups them,
and offers interactive or automatic cleanup with backup support.
"""

from __future__ import annotations

import shutil
import sys
from collections import defaultdict
from pathlib import Path
from typing import Optional

from rich.console import Console
from rich.panel import Panel
from rich.progress import (
    BarColumn,
    MofNCompleteColumn,
    Progress,
    SpinnerColumn,
    TextColumn,
    TimeElapsedColumn,
)
from rich.prompt import Confirm
from rich.table import Table

from .utils import (
    collect_files,
    human_readable_size,
    sha256_hash,
    validate_directory,
)

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except (AttributeError, OSError):
    pass

console = Console()


# ── Public API ────────────────────────────────────────────────────────────────

def find_duplicates(
    folder_path: Path,
    recursive: bool = True,
) -> dict[str, list[Path]]:
    """Scan *folder_path* and return groups of duplicate files.

    Parameters
    ----------
    folder_path:
        The directory to scan.
    recursive:
        If ``True`` (default), descend into subdirectories.

    Returns
    -------
    dict mapping SHA-256 hex-digest → list of file paths that share
    that hash (only entries with 2+ files are included).
    """
    folder = validate_directory(folder_path)
    files = collect_files(folder, recursive=recursive)

    # Skip zero-byte files
    files = [f for f in files if f.stat().st_size > 0]

    if not files:
        console.print(
            Panel(
                "[yellow]No files to scan.[/yellow]",
                title="[!] Empty directory",
                border_style="yellow",
            )
        )
        return {}

    # ── Phase 1: group by file size (fast pre-filter) ─────────────────────
    size_groups: dict[int, list[Path]] = defaultdict(list)
    for f in files:
        size_groups[f.stat().st_size].append(f)

    # Only hash files that share a size with at least one other file
    candidates = [f for group in size_groups.values() if len(group) > 1 for f in group]

    if not candidates:
        return {}

    # ── Phase 2: SHA-256 hash ─────────────────────────────────────────────
    hash_groups: dict[str, list[Path]] = defaultdict(list)

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(bar_width=30),
        MofNCompleteColumn(),
        TimeElapsedColumn(),
        console=console,
    ) as progress:
        task = progress.add_task(
            "[cyan]Hashing files…",
            total=len(candidates),
        )
        for f in candidates:
            try:
                digest = sha256_hash(f)
                hash_groups[digest].append(f)
            except (OSError, PermissionError) as exc:
                console.print(f"[dim red]⚠ Skipped {f.name}: {exc}[/dim red]")
            progress.advance(task)

    # Keep only actual duplicates (2+ files per hash)
    duplicates = {h: paths for h, paths in hash_groups.items() if len(paths) > 1}
    return duplicates


def clean_duplicates(
    folder_path: Path,
    dry_run: bool = False,
    delete: bool = False,
    interactive: bool = True,
    recursive: bool = True,
) -> dict[str, dict]:
    """Find and remove duplicate files.

    Parameters
    ----------
    folder_path:
        The directory to deduplicate.
    dry_run:
        Preview what would happen without making changes.
    delete:
        If ``True``, permanently delete duplicate copies.
        If ``False``, move them into a ``_duplicates_backup/`` folder.
    interactive:
        Ask for user confirmation before removing each group.
    recursive:
        Descend into subdirectories.

    Returns
    -------
    Summary dict with ``"removed"``, ``"saved_bytes"``, ``"groups"`` keys.
    """
    duplicates = find_duplicates(folder_path, recursive=recursive)

    if not duplicates:
        console.print(
            Panel(
            "[bold green]>> No duplicate files found -- your folder is clean![/bold green]",
            title="All Clear",
            border_style="green",
            )
        )
        return {"removed": 0, "saved_bytes": 0, "groups": 0}

    _print_duplicate_table(duplicates)

    total_groups = len(duplicates)
    total_copies = sum(len(v) - 1 for v in duplicates.values())
    total_waste = sum(
        sum(f.stat().st_size for f in paths[1:])
        for paths in duplicates.values()
    )

    console.print(
        Panel(
            f"[bold]Found [red]{total_copies}[/red] duplicate file(s) "
            f"across [cyan]{total_groups}[/cyan] group(s)\n"
            f"Potential space savings: [green]{human_readable_size(total_waste)}[/green][/bold]",
            title="Duplicate Analysis",
            border_style="bright_blue",
        )
    )

    if dry_run:
        console.print(
            "\n[bold cyan]>> Dry-run mode:[/bold cyan] "
            "no files were removed. Run without [bold]--dry-run[/bold] to apply.\n"
        )
        return {"removed": 0, "saved_bytes": total_waste, "groups": total_groups}

    # ── Confirmation ──────────────────────────────────────────────────────
    if interactive:
        proceed = Confirm.ask(
            "\n[bold yellow]Do you want to proceed with cleanup?[/bold yellow]",
            default=False,
        )
        if not proceed:
            console.print("[dim]Aborted by user.[/dim]")
            return {"removed": 0, "saved_bytes": 0, "groups": 0}

    # ── Cleanup ───────────────────────────────────────────────────────────
    folder = validate_directory(folder_path)
    backup_dir = folder / "_duplicates_backup"
    removed = 0
    saved = 0

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(bar_width=30),
        MofNCompleteColumn(),
        TimeElapsedColumn(),
        console=console,
    ) as progress:
        task = progress.add_task("[red]Cleaning duplicates…", total=total_copies)

        for _hash, paths in duplicates.items():
            # Keep the first file (oldest by modification time), remove the rest
            keeper = min(paths, key=lambda p: p.stat().st_mtime)
            copies = [p for p in paths if p != keeper]

            for copy in copies:
                size = copy.stat().st_size
                if delete:
                    copy.unlink()
                else:
                    backup_dir.mkdir(parents=True, exist_ok=True)
                    dest = backup_dir / copy.name
                    counter = 1
                    while dest.exists():
                        dest = backup_dir / f"{copy.stem}_{counter}{copy.suffix}"
                        counter += 1
                    shutil.move(str(copy), str(dest))

                removed += 1
                saved += size
                progress.advance(task)

    action = "deleted" if delete else "moved to backup"
    console.print(
        Panel(
            f"[bold green]>> Removed {removed} duplicate(s) ({action}).\n"
            f"Saved: [cyan]{human_readable_size(saved)}[/cyan][/bold green]",
            title="Cleanup Complete",
            border_style="green",
        )
    )

    if not delete:
        console.print(
            f"[dim]Backup location: {backup_dir}[/dim]\n"
            f"[dim]You can safely delete the backup folder when ready.[/dim]\n"
        )

    return {"removed": removed, "saved_bytes": saved, "groups": total_groups}


# ── Internal helpers ──────────────────────────────────────────────────────────

def _print_duplicate_table(duplicates: dict[str, list[Path]]) -> None:
    table = Table(
        title="\n[bold red]Duplicate Files Found[/bold red]",
        show_header=True,
        header_style="bold magenta",
        border_style="red",
        show_lines=True,
        padding=(0, 1),
    )
    table.add_column("#", style="dim", justify="right", width=4)
    table.add_column("Hash (SHA-256)", style="cyan", max_width=16)
    table.add_column("Copies", justify="right", style="red bold")
    table.add_column("Each Size", justify="right", style="green")
    table.add_column("Files", style="white", max_width=60)

    for idx, (digest, paths) in enumerate(duplicates.items(), 1):
        size = paths[0].stat().st_size if paths else 0
        file_names = "\n".join(
            f"{'>> ' if i == 0 else 'xx '}{p.name}"
            for i, p in enumerate(sorted(paths, key=lambda x: x.stat().st_mtime))
        )
        table.add_row(
            str(idx),
            digest[:12] + "...",
            str(len(paths)),
            human_readable_size(size),
            file_names,
        )

    console.print(table)
