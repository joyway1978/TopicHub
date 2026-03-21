"""Config management command."""

import click
from pathlib import Path
from rich.console import Console

console = Console()

DEFAULT_CONFIG_DIR = Path.home() / ".config" / "topic-hub"
DEFAULT_CONFIG_FILE = DEFAULT_CONFIG_DIR / "config.yaml"


@click.group()
def config():
    """Configuration management."""
    pass


@config.command()
@click.option(
    "--global",
    "is_global",
    is_flag=True,
    help="Use global config directory (~/.config/topic-hub/)"
)
def init(is_global: bool):
    """Initialize configuration file."""
    if is_global:
        config_dir = DEFAULT_CONFIG_DIR
        config_file = DEFAULT_CONFIG_FILE
    else:
        config_dir = Path.cwd()
        config_file = config_dir / "topic-hub.yaml"

    config_dir.mkdir(parents=True, exist_ok=True)

    if config_file.exists():
        console.print(f"[yellow]Config file already exists: {config_file}[/]")
        return

    default_config = """# Topic Hub Configuration
# Global configuration file for topic-hub CLI

# Database settings
database:
  url: sqlite:///data/topics.db  # SQLAlchemy database URL

# Default fetch settings
defaults:
  limit: 50
  output_format: table  # table, json, csv

# Platform specific settings
platforms:
  weibo:
    enabled: true
    timeout: 60
  xiaohongshu:
    enabled: true
    timeout: 120
  zhihu:
    enabled: true
    timeout: 60

# Logging settings
logging:
  level: INFO
  file: data/topic-hub.log
"""

    config_file.write_text(default_config, encoding="utf-8")
    console.print(f"[green]Created config file: {config_file}[/]")


@config.command()
def show():
    """Show current configuration."""
    # Check local config first
    local_config = Path.cwd() / "topic-hub.yaml"
    global_config = DEFAULT_CONFIG_FILE

    if local_config.exists():
        config_file = local_config
        config_type = "local"
    elif global_config.exists():
        config_file = global_config
        config_type = "global"
    else:
        console.print("[yellow]No configuration file found.[/]")
        console.print("Run 'topic-hub config init' to create one.")
        return

    console.print(f"[bold]Configuration ({config_type}):[/] {config_file}")
    console.print()
    console.print(config_file.read_text(encoding="utf-8"))


@config.command()
@click.argument("key")
def get(key: str):
    """Get a configuration value."""
    # TODO: Implement config value retrieval
    console.print(f"[yellow]Not implemented yet. Key: {key}[/]")


@config.command()
@click.argument("key")
@click.argument("value")
def set(key: str, value: str):
    """Set a configuration value."""
    # TODO: Implement config value setting
    console.print(f"[yellow]Not implemented yet. Key: {key}, Value: {value}[/]")
