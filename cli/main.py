#!/usr/bin/env python3
"""Topic Hub CLI main entry point."""

import click
from rich.console import Console

from cli.commands import fetch
from cli.commands import list as list_cmd
from cli.commands import config

console = Console()

VERSION = "0.2.0"


@click.group()
@click.version_option(version=VERSION, prog_name="topic-hub")
@click.pass_context
def cli(ctx):
    """Topic Hub - Scrape hot topics from social media platforms.

    Examples:
        topic-hub list                           # List available platforms
        topic-hub fetch weibo                    # Fetch Weibo hot topics
        topic-hub fetch weibo xiaohongshu        # Fetch multiple platforms
        topic-hub fetch weibo -n 10              # Limit to 10 topics
        topic-hub fetch weibo -o topics.json     # Save to JSON file
        topic-hub fetch weibo --db               # Save to database
        topic-hub config init                    # Initialize config file
    """
    # Ensure context object exists
    ctx.ensure_object(dict)


cli.add_command(fetch.fetch)
cli.add_command(list_cmd.list_platforms_cmd)
cli.add_command(config.config)


if __name__ == "__main__":
    cli()
