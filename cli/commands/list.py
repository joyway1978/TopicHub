"""List platforms command."""

import click
from rich.console import Console

from platforms.discovery import list_platforms
from cli.formatters import print_platforms

console = Console()


@click.command(name="list")
def list_platforms_cmd():
    """List all available platforms."""
    platforms = list_platforms()

    if not platforms:
        console.print("[yellow]No platforms found.[/]")
        return

    print_platforms(platforms)
