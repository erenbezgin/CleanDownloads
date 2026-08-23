"""
File organizer module for CleanMyDownloads.

Moves files into category-based subdirectories (Documents, Images,
Archives, etc.) according to their extension. Supports dry-run mode
so the user can preview all planned moves before executing them.
"""

from __future__ import annotations

import sys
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
from rich.table import Table
from rich.text import Text

from .utils import (
    CATEGORY_ICONS,
    collect_files,
    get_category,
    human_readable_size,
    safe_move,
    validate_directory,
)

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except (AttributeError, OSError):
    pass

console = Console()


# ── Public API ────────────────────────────────────────────────────────────────

def organize(
    folder_path: Path,
    dry_run: bool = False,
    recursive: bool = False,
) -> dict[str, list[Path]]:
    """Organize files in *folder_path* into category sub-folders.

    Parameters
    ----------
    folder_path:
        The directory to organize.
    dry_run:
        If ``True``, prints what *would* happen without touching the filesystem.
    recursive:
        If ``True``, includes files in sub-directories as well.

    Returns
    -------
    dict mapping category name → list of moved (or would-be-moved) file paths.
    """
    folder = validate_directory(folder_path)
    files = collect_files(folder, recursive=recursive)

    if not files:
        console.print(
            Panel(
                "[yellow]No files found in the target directory.[/yellow]",
                title="[!] Nothing to organize",
                border_style="yellow",
            )
        )
        return {}

    # ── Classify ──────────────────────────────────────────────────────────
    plan: dict[str, list[Path]] = {}
    for f in files:
        cat = get_category(f)
        plan.setdefault(cat, []).append(f)

    # ── Preview table ─────────────────────────────────────────────────────
    _print_plan_table(plan, dry_run=dry_run)

    if dry_run:
        console.print(
            "\n[bold cyan]>> Dry-run mode:[/bold cyan] "
            "no files were moved. Run without [bold]--dry-run[/bold] to apply.\n"
        )
        return plan

    # ── Execute moves ─────────────────────────────────────────────────────
    moved: dict[str, list[Path]] = {}
    total = sum(len(v) for v in plan.values())

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(bar_width=30),
        MofNCompleteColumn(),
        TimeElapsedColumn(),
        console=console,
    ) as progress:
        task = progress.add_task("[green]Organizing files…", total=total)

        for category, file_list in plan.items():
            dest_dir = folder / category
            for f in file_list:
                dest = safe_move(f, dest_dir)
                moved.setdefault(category, []).append(dest)
                progress.advance(task)

    _print_summary(moved)
    return moved


# ── Internal helpers ──────────────────────────────────────────────────────────

def _print_plan_table(plan: dict[str, list[Path]], *, dry_run: bool) -> None:
    mode = "[bold yellow]DRY-RUN PREVIEW[/bold yellow]" if dry_run else "[bold green]ORGANIZATION PLAN[/bold green]"
    table = Table(
        title=f"\n{mode}",
        show_header=True,
        header_style="bold magenta",
        border_style="bright_blue",
        show_lines=True,
        padding=(0, 1),
    )
    table.add_column("Category", style="bold", min_width=14)
    table.add_column("Files", justify="right", style="cyan")
    table.add_column("Total Size", justify="right", style="green")
    table.add_column("Sample Files", style="dim", max_width=50)

    total_files = 0
    total_bytes = 0

    for category in sorted(plan.keys()):
        file_list = plan[category]
        icon = CATEGORY_ICONS.get(category, "📁")
        count = len(file_list)
        size = sum(f.stat().st_size for f in file_list if f.exists())
        total_files += count
        total_bytes += size

        samples = ", ".join(f.name for f in file_list[:3])
        if count > 3:
            samples += f", … (+{count - 3})"

        table.add_row(
            f"{icon}  {category}",
            str(count),
            human_readable_size(size),
            samples,
        )

    table.add_section()
    table.add_row(
        "[bold]TOTAL[/bold]",
        f"[bold]{total_files}[/bold]",
        f"[bold]{human_readable_size(total_bytes)}[/bold]",
        "",
    )

    console.print(table)


def _print_summary(moved: dict[str, list[Path]]) -> None:
    total = sum(len(v) for v in moved.values())
    categories = len(moved)
    console.print(
        Panel(
            f"[bold green]>> Organized {total} file(s) "
            f"into {categories} categor{'y' if categories == 1 else 'ies'}.[/bold green]",
            title="Organization Complete",
            border_style="green",
        )
    )
