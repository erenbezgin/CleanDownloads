"""
CLI entry-point for CleanMyDownloads.

Exposes four commands via Typer:
  • scan     — Analyse a directory and display statistics.
  • organize — Sort files into category sub-folders.
  • dedup    — Find & clean duplicate files.
  • all      — Run organize + dedup in one go.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from . import __app_name__, __version__
from .deduplicator import clean_duplicates, find_duplicates
from .organizer import organize
from .utils import (
    CATEGORY_ICONS,
    collect_files,
    get_category,
    human_readable_size,
    total_size,
    validate_directory,
)

# ── App setup ─────────────────────────────────────────────────────────────────

app = typer.Typer(
    name="clean-my-downloads",
    help=(
        "[bold]CleanMyDownloads[/bold] - Organize cluttered folders "
        "and eliminate duplicate files with SHA-256 hash analysis."
    ),
    add_completion=False,
    rich_markup_mode="rich",
    no_args_is_help=True,
)
# Reconfigure stdout to handle Unicode on Windows legacy terminals
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except (AttributeError, OSError):
    pass

console = Console()


# ── Version callback ──────────────────────────────────────────────────────────

def _version_callback(value: bool) -> None:
    if value:
        console.print(
            Panel(
                f"[bold cyan]{__app_name__}[/bold cyan] v{__version__}",
                border_style="cyan",
            )
        )
        raise typer.Exit()


# ── Shared options ────────────────────────────────────────────────────────────

PathArg = typer.Argument(
    default=".",
    help="Target directory to process. Defaults to the current directory.",
    show_default="current directory",
)


# ── Commands ──────────────────────────────────────────────────────────────────

@app.callback()
def main(
    version: Optional[bool] = typer.Option(
        None,
        "--version",
        "-v",
        help="Show version and exit.",
        callback=_version_callback,
        is_eager=True,
    ),
) -> None:
    """CleanMyDownloads — your friendly neighbourhood file organizer."""


@app.command()
def scan(
    path: str = PathArg,
    recursive: bool = typer.Option(
        False, "--recursive", "-r",
        help="Scan subdirectories recursively.",
    ),
) -> None:
    """Scan a directory and display a detailed report.

    Shows total files, category breakdown, duplicate analysis, and
    disk usage in beautiful Rich tables.
    """
    folder = validate_directory(Path(path))
    files = collect_files(folder, recursive=recursive)

    if not files:
        console.print(
            Panel("[yellow]Directory is empty.[/yellow]", title="[!] Warning", border_style="yellow")
        )
        raise typer.Exit()

    # ── Category breakdown ────────────────────────────────────────────────
    categories: dict[str, list[Path]] = {}
    for f in files:
        cat = get_category(f)
        categories.setdefault(cat, []).append(f)

    cat_table = Table(
        title="\n[bold bright_blue]Category Breakdown[/bold bright_blue]",
        show_header=True,
        header_style="bold magenta",
        border_style="bright_blue",
        show_lines=True,
        padding=(0, 1),
    )
    cat_table.add_column("Category", style="bold", min_width=14)
    cat_table.add_column("Files", justify="right", style="cyan")
    cat_table.add_column("Size", justify="right", style="green")
    cat_table.add_column("Percentage", justify="right", style="yellow")

    grand_total_size = total_size(files)

    for cat_name in sorted(categories.keys()):
        cat_files = categories[cat_name]
        icon = CATEGORY_ICONS.get(cat_name, "[OTH]")
        cat_size = total_size(cat_files)
        pct = (cat_size / grand_total_size * 100) if grand_total_size > 0 else 0
        bar_len = int(pct / 5)
        bar = "#" * bar_len + "." * (20 - bar_len)
        cat_table.add_row(
            f"{icon}  {cat_name}",
            str(len(cat_files)),
            human_readable_size(cat_size),
            f"{bar} {pct:.1f}%",
        )

    cat_table.add_section()
    cat_table.add_row(
        "[bold]TOTAL[/bold]",
        f"[bold]{len(files)}[/bold]",
        f"[bold]{human_readable_size(grand_total_size)}[/bold]",
        "",
    )

    console.print(cat_table)

    # ── Duplicate analysis ────────────────────────────────────────────────
    console.print("\n[dim]Scanning for duplicates...[/dim]\n")
    duplicates = find_duplicates(folder, recursive=recursive)

    if duplicates:
        dup_copies = sum(len(v) - 1 for v in duplicates.values())
        dup_waste = sum(
            sum(f.stat().st_size for f in paths[1:])
            for paths in duplicates.values()
        )
        dup_msg = (
            f"[red bold]{dup_copies}[/red bold] duplicate file(s) found "
            f"across [cyan]{len(duplicates)}[/cyan] group(s).\n"
            f"Wasted space: [green]{human_readable_size(dup_waste)}[/green]\n\n"
            f"[dim]Run [bold]clean-my-downloads dedup {path}[/bold] to clean up.[/dim]"
        )
    else:
        dup_msg = "[bold green]No duplicates detected -- folder is clean![/bold green]"

    console.print(
        Panel(dup_msg, title="Duplicate Analysis", border_style="bright_blue")
    )

    # ── Overall summary ──────────────────────────────────────────────────
    console.print(
        Panel(
            f"[bold]Directory:[/bold] {folder}\n"
            f"[bold]Total files:[/bold] {len(files)}\n"
            f"[bold]Total size:[/bold] {human_readable_size(grand_total_size)}\n"
            f"[bold]Categories:[/bold] {len(categories)}",
            title="Summary",
            border_style="green",
        )
    )


@app.command()
def organize_cmd(
    path: str = PathArg,
    dry_run: bool = typer.Option(
        False, "--dry-run", "-d",
        help="Preview changes without moving any files.",
    ),
    recursive: bool = typer.Option(
        False, "--recursive", "-r",
        help="Include files in subdirectories.",
    ),
) -> None:
    """Organize files into category-based sub-folders.

    Files are sorted by extension into folders like Documents, Images,
    Archives, Media, Code, and Installers.
    """
    console.print(
        Panel(
            f"[bold]Organizing:[/bold] {Path(path).resolve()}\n"
            f"[bold]Mode:[/bold] {'[yellow]Dry-run (preview only)[/yellow]' if dry_run else '[green]Live[/green]'}",
            title="CleanMyDownloads -- Organize",
            border_style="bright_blue",
        )
    )
    organize(Path(path), dry_run=dry_run, recursive=recursive)


# Register the organize command with a cleaner name
organize_cmd.__name__ = "organize"
app.registered_commands[-1].name = "organize"


@app.command()
def dedup(
    path: str = PathArg,
    dry_run: bool = typer.Option(
        False, "--dry-run", "-d",
        help="Preview duplicates without removing anything.",
    ),
    delete: bool = typer.Option(
        False, "--delete",
        help="Permanently delete duplicates instead of moving to backup.",
    ),
    yes: bool = typer.Option(
        False, "--yes", "-y",
        help="Skip interactive confirmation.",
    ),
    recursive: bool = typer.Option(
        True, "--recursive/--no-recursive", "-r/-R",
        help="Scan subdirectories recursively.",
    ),
) -> None:
    """Find and clean duplicate files using SHA-256 hashing.

    By default, duplicates are moved to a ``_duplicates_backup/`` folder.
    Use ``--delete`` to permanently remove them instead.
    """
    console.print(
        Panel(
            f"[bold]Scanning:[/bold] {Path(path).resolve()}\n"
            f"[bold]Mode:[/bold] {'[yellow]Dry-run[/yellow]' if dry_run else '[green]Live[/green]'}\n"
            f"[bold]Action:[/bold] {'[red]Permanent delete[/red]' if delete else '[cyan]Move to backup[/cyan]'}",
            title="CleanMyDownloads -- Dedup",
            border_style="bright_blue",
        )
    )
    clean_duplicates(
        Path(path),
        dry_run=dry_run,
        delete=delete,
        interactive=not yes,
        recursive=recursive,
    )


@app.command(name="all")
def run_all(
    path: str = PathArg,
    dry_run: bool = typer.Option(
        False, "--dry-run", "-d",
        help="Preview all changes without touching files.",
    ),
    delete: bool = typer.Option(
        False, "--delete",
        help="Permanently delete duplicates instead of backup.",
    ),
    yes: bool = typer.Option(
        False, "--yes", "-y",
        help="Skip interactive confirmation for dedup.",
    ),
) -> None:
    """Organize files AND clean duplicates in one go.

    Equivalent to running ``organize`` followed by ``dedup``.
    """
    console.print(
        Panel(
            f"[bold cyan]Running full pipeline on:[/bold cyan] {Path(path).resolve()}\n"
            f"[bold]Mode:[/bold] {'[yellow]Dry-run[/yellow]' if dry_run else '[green]Live[/green]'}",
            title="CleanMyDownloads -- Full Pipeline",
            border_style="bright_blue",
        )
    )

    console.rule("[bold blue]Step 1 — Organize[/bold blue]")
    organize(Path(path), dry_run=dry_run)

    console.rule("[bold blue]Step 2 — Deduplicate[/bold blue]")
    clean_duplicates(
        Path(path),
        dry_run=dry_run,
        delete=delete,
        interactive=not yes,
        recursive=True,
    )

    console.print(
        Panel(
            "[bold green]>> Full pipeline complete![/bold green]",
            title="All Done",
            border_style="green",
        )
    )
