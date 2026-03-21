#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Topic Hub CLI - Backward compatible entry point.

This module provides backward compatibility with the old CLI interface.
All functionality has been moved to the cli/ module.

Usage:
    python topic_hub.py weibo                    # Fetch Weibo topics
    python topic_hub.py xiaohongshu              # Fetch Xiaohongshu topics
    python topic_hub.py weibo xiaohongshu        # Fetch multiple platforms
    python topic_hub.py weibo -n 10              # Limit to 10 topics
    python topic_hub.py weibo -o topics.json     # Save to JSON file
    python topic_hub.py weibo --db               # Save to database
    python topic_hub.py --list                   # List available platforms

For new code, use the cli module directly:
    from cli.main import cli
    cli()
"""

import sys
from pathlib import Path

# Add project root to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from cli.main import cli
from platforms.discovery import discover_spiders


def get_platform_names() -> set:
    """Get all available platform names from discovery module."""
    try:
        spiders = discover_spiders()
        return set(spiders.keys())
    except Exception:
        return set()


def is_old_style_cli() -> bool:
    """Check if the CLI is being invoked with old-style arguments.

    Old style: python topic_hub.py weibo -n 10
    New style: python topic_hub.py fetch weibo -n 10
    """
    if len(sys.argv) < 2:
        return False

    first_arg = sys.argv[1]

    # Skip if it's already a subcommand
    known_commands = {"fetch", "list", "config", "--help", "-h", "--version", "-v"}
    if first_arg in known_commands:
        return False

    # Check if first arg is a platform name
    platform_names = get_platform_names()
    if first_arg in platform_names:
        return True

    # Handle --list as backward compatibility
    if first_arg == "--list":
        sys.argv[1] = "list"
        return False

    return False


def main():
    """Main entry point with backward compatibility handling."""
    if is_old_style_cli():
        # Insert 'fetch' command for backward compatibility
        sys.argv.insert(1, "fetch")

    cli()


if __name__ == "__main__":
    main()
