#!/usr/bin/env python3
"""Live-Terminal-Dashboard für CPU-, RAM- und Prozessmetriken."""

from __future__ import annotations

import argparse
import time
from typing import Any

import psutil
from rich import box
from rich.console import Console, Group
from rich.live import Live
from rich.panel import Panel
from rich.progress_bar import ProgressBar
from rich.table import Table
from rich.text import Text


REFRESH_INTERVAL_DEFAULT = 1.0


def get_color(percent: float) -> str:
    """Gibt eine Farbe basierend auf der Auslastung zurück."""
    if percent < 60:
        return "green"
    if percent < 85:
        return "yellow"
    return "red"


def format_bytes(num_bytes: int) -> str:
    """Formatiert Bytes als menschenlesbare Größe."""
    gib = num_bytes / (1024 ** 3)
    if gib >= 1:
        return f"{gib:.1f} GB"
    mib = num_bytes / (1024 ** 2)
    return f"{mib:.0f} MB"


def collect_cpu_percent() -> float:
    """Liest die aktuelle CPU-Auslastung in Prozent."""
    return psutil.cpu_percent(interval=None)


def collect_memory() -> dict[str, Any]:
    """Liest RAM-Auslastung und absolute Werte."""
    vm = psutil.virtual_memory()
    return {
        "percent": float(vm.percent),
        "used": int(vm.used),
        "total": int(vm.total),
    }


def collect_top_processes(limit: int = 5) -> list[dict[str, Any]]:
    """Sammelt die Top-Prozesse nach RAM-Verbrauch."""
    processes: list[dict[str, Any]] = []
    attrs = ["pid", "name", "username", "memory_percent", "memory_info"]

    for proc in psutil.process_iter(attrs=attrs):
        try:
            info = proc.info
            mem_info = info.get("memory_info")
            rss = int(mem_info.rss) if mem_info else 0
            mem_percent = info.get("memory_percent")
            processes.append(
                {
                    "pid": info.get("pid", 0),
                    "name": info.get("name") or "?",
                    "username": info.get("username") or "-",
                    "memory_percent": float(mem_percent) if mem_percent is not None else 0.0,
                    "rss": rss,
                }
            )
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue
        except OSError:
            # Manche Prozesse verschwinden oder sind nicht lesbar.
            continue

    processes.sort(key=lambda p: (p["rss"], p["memory_percent"]), reverse=True)
    return processes[:limit]


def render_usage_row(label: str, percent: float, detail: str = "") -> Table:
    """Rendert eine Zeile mit Label, Balken und Prozentwert."""
    color = get_color(percent)
    row = Table.grid(expand=True)
    row.add_column(width=6)
    row.add_column(ratio=1)
    row.add_column(width=22, justify="right")

    bar = ProgressBar(
        total=100,
        completed=max(0.0, min(100.0, percent)),
        width=None,
        complete_style=color,
        finished_style=color,
        pulse=False,
    )
    value_text = Text(f"{percent:5.1f}%", style=color)
    if detail:
        value_text.append(f"  ({detail})", style="dim")

    row.add_row(Text(label, style="bold"), bar, value_text)
    return row


def render_system_panel(cpu_percent: float, memory: dict[str, Any]) -> Panel:
    """Erstellt das Panel für CPU- und RAM-Auslastung."""
    mem_detail = f"{format_bytes(memory['used'])} / {format_bytes(memory['total'])}"
    content = Group(
        render_usage_row("CPU", cpu_percent),
        Text(""),
        render_usage_row("RAM", memory["percent"], mem_detail),
    )
    return Panel(
        content,
        title="[bold cyan]Systemauslastung[/bold cyan]",
        border_style="cyan",
        padding=(1, 1),
    )


def render_process_table(processes: list[dict[str, Any]]) -> Panel:
    """Erstellt die Tabelle der Top-Prozesse nach RAM."""
    table = Table(
        box=box.SIMPLE_HEAVY,
        expand=True,
        show_edge=False,
        header_style="bold magenta",
    )
    table.add_column("PID", justify="right", style="cyan", no_wrap=True)
    table.add_column("Name", style="white", overflow="ellipsis")
    table.add_column("User", style="dim", overflow="ellipsis")
    table.add_column("RAM %", justify="right", no_wrap=True)
    table.add_column("RAM (MB)", justify="right", no_wrap=True)

    if not processes:
        table.add_row("-", "Keine Prozessdaten verfügbar", "-", "-", "-")
    else:
        for proc in processes:
            mem_percent = proc["memory_percent"]
            color = get_color(mem_percent)
            rss_mb = proc["rss"] / (1024 ** 2)
            table.add_row(
                str(proc["pid"]),
                str(proc["name"]),
                str(proc["username"]),
                f"[{color}]{mem_percent:5.1f}%[/{color}]",
                f"{rss_mb:8.1f}",
            )

    return Panel(
        table,
        title="[bold magenta]Top 5 Prozesse (RAM)[/bold magenta]",
        border_style="magenta",
        padding=(0, 1),
    )


def build_dashboard(cpu_percent: float, memory: dict[str, Any], processes: list[dict[str, Any]]) -> Group:
    """Baut das komplette Dashboard-Layout."""
    footer = Text(
        "Aktualisierung live | Beenden: Strg+C",
        style="dim",
    )
    return Group(
        render_system_panel(cpu_percent, memory),
        render_process_table(processes),
        footer,
    )


def parse_args() -> argparse.Namespace:
    """Parst Kommandozeilenargumente."""
    parser = argparse.ArgumentParser(
        description="Live-Terminal-Dashboard für CPU-, RAM- und Top-Prozesse."
    )
    parser.add_argument(
        "--interval",
        type=float,
        default=REFRESH_INTERVAL_DEFAULT,
        help="Aktualisierungsintervall in Sekunden (Standard: 1.0).",
    )
    return parser.parse_args()


def main() -> int:
    """Startet das Live-Dashboard."""
    args = parse_args()
    interval = max(0.2, float(args.interval))

    console = Console()
    # Erste Messung primen, da cpu_percent(interval=None) beim ersten Aufruf sonst oft 0.0 liefert.
    psutil.cpu_percent(interval=None)
    time.sleep(0.1)

    try:
        with Live(console=console, screen=True, refresh_per_second=max(1, int(1 / interval)) if interval <= 1 else 1) as live:
            while True:
                cpu_percent = collect_cpu_percent()
                memory = collect_memory()
                processes = collect_top_processes(limit=5)
                live.update(build_dashboard(cpu_percent, memory, processes))
                time.sleep(interval)
    except KeyboardInterrupt:
        console.print("\n[green]Monitor sauber beendet.[/green]")
        return 0
    except Exception as exc:  # pragma: no cover - defensiver Fallback für Laufzeitfehler
        console.print(f"[red]Fehler beim Ausführen des Monitors:[/red] {exc}")
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
