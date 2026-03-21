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
from cli.main import cli

if __name__ == "__main__":
    # Pass through to the new CLI
    cli()
