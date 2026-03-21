"""Config management command."""

import click
from pathlib import Path
from typing import Any, Dict
import yaml
from rich.console import Console

console = Console()

DEFAULT_CONFIG_DIR = Path.home() / ".config" / "topic-hub"
DEFAULT_CONFIG_FILE = DEFAULT_CONFIG_DIR / "config.yaml"


def get_config_file() -> Path:
    """Get the active config file path.

    Checks local config first, then global config.

    Returns:
        Path to config file, or None if no config exists.
    """
    local_config = Path.cwd() / "topic-hub.yaml"
    if local_config.exists():
        return local_config
    if DEFAULT_CONFIG_FILE.exists():
        return DEFAULT_CONFIG_FILE
    return None


def load_config() -> Dict[str, Any]:
    """Load configuration from file.

    Returns:
        Configuration dictionary, or empty dict if no config exists.
    """
    config_file = get_config_file()
    if not config_file:
        return {}

    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f) or {}
    except Exception as e:
        console.print(f"[red]Error loading config: {e}[/]")
        return {}


def save_config(config_data: Dict[str, Any]) -> bool:
    """Save configuration to file.

    Args:
        config_data: Configuration dictionary to save.

    Returns:
        True if saved successfully, False otherwise.
    """
    config_file = get_config_file()
    if not config_file:
        console.print("[yellow]No configuration file found.[/]")
        console.print("Run 'topic-hub config init' to create one.")
        return False

    try:
        with open(config_file, 'w', encoding='utf-8') as f:
            yaml.dump(config_data, f, default_flow_style=False, allow_unicode=True, sort_keys=False)
        return True
    except Exception as e:
        console.print(f"[red]Error saving config: {e}[/]")
        return False


def get_nested_value(config_data: Dict[str, Any], key: str) -> Any:
    """Get a nested value from config using dot notation.

    Args:
        config_data: Configuration dictionary.
        key: Key in dot notation (e.g., 'database.url').

    Returns:
        The value if found, None otherwise.
    """
    keys = key.split('.')
    value = config_data
    for k in keys:
        if isinstance(value, dict) and k in value:
            value = value[k]
        else:
            return None
    return value


def set_nested_value(config_data: Dict[str, Any], key: str, value: Any) -> None:
    """Set a nested value in config using dot notation.

    Args:
        config_data: Configuration dictionary.
        key: Key in dot notation (e.g., 'database.url').
        value: Value to set.
    """
    keys = key.split('.')
    current = config_data
    for k in keys[:-1]:
        if k not in current:
            current[k] = {}
        current = current[k]
    current[keys[-1]] = value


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
    """Get a configuration value.

    Supports dot notation for nested keys (e.g., 'database.url').

    Example:
        topic-hub config get database.url
        topic-hub config get defaults.limit
    """
    config_data = load_config()
    if not config_data:
        return

    value = get_nested_value(config_data, key)

    if value is not None:
        if isinstance(value, (dict, list)):
            # Pretty print complex values
            import yaml
            formatted = yaml.dump(value, default_flow_style=False, allow_unicode=True)
            console.print(f"[bold]{key}[/] =")
            console.print(formatted.rstrip())
        else:
            console.print(f"[bold]{key}[/] = {value}")
    else:
        console.print(f"[yellow]Key '{key}' not found[/]")


@config.command()
@click.argument("key")
@click.argument("value")
def set(key: str, value: str):
    """Set a configuration value.

    Supports dot notation for nested keys (e.g., 'database.url').
    Automatically converts numeric and boolean values.

    Example:
        topic-hub config set database.url sqlite:///data/topics.db
        topic-hub config set defaults.limit 100
        topic-hub config set defaults.output_format json
    """
    config_data = load_config()
    if not config_data:
        console.print("[yellow]No configuration file found.[/]")
        console.print("Run 'topic-hub config init' to create one.")
        return

    # Try to convert value to appropriate type
    converted_value = value
    if value.lower() in ('true', 'yes', 'on'):
        converted_value = True
    elif value.lower() in ('false', 'no', 'off'):
        converted_value = False
    elif value.isdigit():
        converted_value = int(value)
    elif value.replace('.', '', 1).isdigit() and value.count('.') == 1:
        converted_value = float(value)

    set_nested_value(config_data, key, converted_value)

    if save_config(config_data):
        console.print(f"[green]Set {key} = {converted_value}[/]")
