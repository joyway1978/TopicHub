"""Output formatters for CLI."""

import json
from typing import List, Dict, Any, Optional
from datetime import datetime

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text

from core.models import HotTopic

console = Console()


def format_table(
    topics: List[HotTopic],
    platform_name: str,
    limit: Optional[int] = None
) -> Table:
    """Format topics as a Rich table.

    Args:
        topics: List of HotTopic objects
        platform_name: Display name of the platform
        limit: Maximum number of topics to display

    Returns:
        Rich Table object
    """
    table = Table(
        title=f"{platform_name} ({len(topics)} topics)",
        show_header=True,
        header_style="bold magenta"
    )

    table.add_column("Rank", style="cyan", width=6, justify="center")
    table.add_column("Category", style="yellow", width=12)
    table.add_column("Title", style="green", min_width=30)
    table.add_column("Hot Value", style="red", width=15)

    display_topics = topics[:limit] if limit else topics

    for topic in display_topics:
        rank_str = _format_rank(topic.rank)
        category_str = topic.category or ""
        title_str = topic.title
        hot_str = topic.hot_value or ""

        table.add_row(rank_str, category_str, title_str, hot_str)

    return table


def _format_rank(rank: Optional[int]) -> str:
    """Format rank with special markers for top 3."""
    if rank is None:
        return "•"
    elif rank == 1:
        return "[bold gold1]1[/]"
    elif rank == 2:
        return "[bold grey70]2[/]"
    elif rank == 3:
        return "[bold bright_black]3[/]"
    else:
        return str(rank)


def format_json(topics: List[HotTopic]) -> str:
    """Format topics as JSON string.

    Args:
        topics: List of HotTopic objects

    Returns:
        JSON string
    """
    data = {
        "fetch_time": datetime.now().isoformat(),
        "count": len(topics),
        "topics": [t.to_dict() for t in topics]
    }
    return json.dumps(data, ensure_ascii=False, indent=2)


def format_simple_list(topics: List[HotTopic], limit: Optional[int] = None) -> str:
    """Format topics as simple text list.

    Args:
        topics: List of HotTopic objects
        limit: Maximum number of topics to display

    Returns:
        Formatted string
    """
    lines = []
    display_topics = topics[:limit] if limit else topics

    for topic in display_topics:
        rank = topic.rank
        title = topic.title
        hot = topic.hot_value or ""
        category = f"[{topic.category}] " if topic.category else ""

        if rank == 1:
            prefix = "1."
        elif rank == 2:
            prefix = "2."
        elif rank == 3:
            prefix = "3."
        elif rank is None:
            prefix = "•"
        else:
            prefix = f"{rank}."

        hot_str = f" - {hot}" if hot else ""
        lines.append(f"{prefix} {category}{title}{hot_str}")

    return "\n".join(lines)


def print_topics(
    topics: List[HotTopic],
    platform_name: str,
    limit: Optional[int] = None,
    use_rich: bool = True
):
    """Print topics to console.

    Args:
        topics: List of HotTopic objects
        platform_name: Display name of the platform
        limit: Maximum number of topics to display
        use_rich: Whether to use Rich formatting
    """
    if not topics:
        console.print(f"[yellow][{platform_name}] No topics found[/]")
        return

    if use_rich:
        table = format_table(topics, platform_name, limit)
        console.print()
        console.print(table)

        if limit and len(topics) > limit:
            console.print(f"[dim]... {len(topics) - limit} more topics ...[/]")
    else:
        print(f"\n{'=' * 60}")
        print(f"{platform_name} ({len(topics)} topics)")
        print('=' * 60)
        print(format_simple_list(topics, limit))
        if limit and len(topics) > limit:
            print(f"\n... {len(topics) - limit} more topics ...")
        print('=' * 60)


def print_platforms(platforms: Dict[str, str]):
    """Print available platforms.

    Args:
        platforms: Dict mapping platform name to display name
    """
    table = Table(title="Available Platforms")
    table.add_column("Name", style="cyan", width=20)
    table.add_column("Display Name", style="green", width=30)

    for name, display_name in sorted(platforms.items()):
        table.add_row(name, display_name)

    console.print()
    console.print(table)


def print_error(message: str):
    """Print error message."""
    console.print(f"[bold red]Error:[/] {message}")


def print_success(message: str):
    """Print success message."""
    console.print(f"[bold green]Success:[/] {message}")


def print_info(message: str):
    """Print info message."""
    console.print(f"[blue]Info:[/] {message}")
