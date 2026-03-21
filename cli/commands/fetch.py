"""Fetch command for scraping topics from platforms."""

import asyncio
import sys
from pathlib import Path
from typing import List, Optional, Dict, Any

import click
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session

# Add project root to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from platforms.discovery import discover_spiders, get_spider_class, list_platforms
from core.models import HotTopic, Platform as PlatformModel, Topic, Base
from cli.formatters import print_topics, print_error, print_success, format_json

console = Console()

DEFAULT_DB_URL = "sqlite:///data/topics.db"


def get_db_session(db_url: str = DEFAULT_DB_URL) -> Session:
    """Create a database session.

    Args:
        db_url: SQLAlchemy database URL

    Returns:
        SQLAlchemy Session object
    """
    engine = create_engine(db_url, echo=False)
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)
    return SessionLocal()


def ensure_platform_in_db(session: Session, platform_name: str, spider_class) -> PlatformModel:
    """Ensure platform exists in database.

    Args:
        session: Database session
        platform_name: Platform identifier
        spider_class: Spider class for the platform

    Returns:
        Platform database model instance
    """
    platform = session.query(PlatformModel).filter_by(name=platform_name).first()

    if not platform:
        platform = PlatformModel(
            name=platform_name,
            display_name=spider_class.display_name or platform_name,
            description=getattr(spider_class, 'description', None),
            is_active=True,
            requires_auth=getattr(spider_class, 'requires_login', False),
            spider_class=spider_class.__name__,
            spider_config={
                'default_url': getattr(spider_class, 'default_url', None),
                'login_url': getattr(spider_class, 'login_url', None),
            }
        )
        session.add(platform)
        session.commit()

    return platform


def save_topics_to_db(
    session: Session,
    platform: PlatformModel,
    topics: List[HotTopic]
) -> int:
    """Save topics to database using SQLAlchemy.

    Args:
        session: Database session
        platform: Platform database model
        topics: List of HotTopic objects

    Returns:
        Number of topics saved
    """
    from datetime import datetime

    count = 0
    for hot_topic in topics:
        # Check if topic already exists
        existing = session.query(Topic).filter_by(
            platform_id=platform.id,
            external_id=hot_topic.id
        ).first()

        if not existing:
            topic = Topic(
                platform_id=platform.id,
                external_id=hot_topic.id,
                title=hot_topic.title,
                rank=hot_topic.rank or 0,
                hot_value=hot_topic.hot_value,
                url=hot_topic.url,
                category=hot_topic.category,
                extra_data=hot_topic.extra,
                fetch_time=datetime.now().replace(microsecond=0)
            )
            session.add(topic)
            count += 1

    session.commit()
    return count


async def fetch_single_platform(
    platform_name: str,
    headless: bool = True,
    force_relogin: bool = False
) -> tuple:
    """Fetch topics from a single platform.

    Args:
        platform_name: Platform identifier
        headless: Whether to run browser in headless mode
        force_relogin: Whether to force re-login

    Returns:
        Tuple of (platform_name, topics_list, error_message)
    """
    try:
        spider_class = get_spider_class(platform_name)

        # Check if login is required
        requires_login = getattr(spider_class, 'requires_login', False)

        # Check if we need visible browser for login
        needs_visible_browser = False
        if requires_login and not force_relogin:
            from core.auth import AuthManager
            auth = AuthManager(platform_name)
            if not auth.has_cookies:
                needs_visible_browser = True

        # Switch to visible mode if login needed
        if needs_visible_browser and headless:
            console.print(
                f"[yellow][{spider_class.display_name}] First use requires login, "
                f"switching to browser mode...[/]"
            )
            headless = False

        spider = spider_class(headless=headless)

        # Force re-login if requested
        if force_relogin and spider.requires_login and spider.auth:
            await spider.auth.clear_cookies()
            if headless:
                console.print(
                    f"[yellow][{spider.display_name}] Re-login requires browser window...[/]"
                )
                headless = False
                spider = spider_class(headless=headless)

        try:
            topics = await spider.fetch()
            return (platform_name, topics, None)
        except Exception as e:
            error_msg = str(e)
            # Auto-switch to visible mode on login errors
            if ("需要登录" in error_msg or "登录状态已过期" in error_msg) and headless:
                console.print(
                    f"[yellow][{spider_class.display_name}] Invalid credentials, "
                    f"switching to browser mode...[/]"
                )
                spider = spider_class(headless=False)
                topics = await spider.fetch()
                return (platform_name, topics, None)
            raise

    except Exception as e:
        return (platform_name, [], str(e))


async def fetch_multiple_platforms(
    platform_names: List[str],
    headless: bool = True,
    force_relogin: bool = False
) -> Dict[str, Dict[str, Any]]:
    """Fetch topics from multiple platforms concurrently.

    Args:
        platform_names: List of platform identifiers
        headless: Whether to run browser in headless mode
        force_relogin: Whether to force re-login

    Returns:
        Dict mapping platform name to result dict with topics and error
    """
    tasks = [
        fetch_single_platform(name, headless, force_relogin)
        for name in platform_names
    ]

    results = await asyncio.gather(*tasks, return_exceptions=True)

    output = {}
    for result in results:
        if isinstance(result, Exception):
            continue
        platform_name, topics, error = result
        output[platform_name] = {
            'topics': topics,
            'error': error,
            'count': len(topics)
        }

    return output


@click.command()
@click.argument('platforms', nargs=-1, required=True)
@click.option(
    '-n', '--number',
    type=int,
    default=None,
    help='Limit number of topics to display'
)
@click.option(
    '-o', '--output',
    type=str,
    default=None,
    help='Output file path (supports .json or .csv)'
)
@click.option(
    '--db/--no-db',
    default=False,
    help='Save to database using SQLAlchemy'
)
@click.option(
    '--db-url',
    type=str,
    default=DEFAULT_DB_URL,
    help='Database URL (SQLAlchemy format)'
)
@click.option(
    '--visible',
    is_flag=True,
    help='Show browser window (for debugging)'
)
@click.option(
    '--relogin',
    is_flag=True,
    help='Force re-login for platforms requiring authentication'
)
@click.option(
    '--format',
    'output_format',
    type=click.Choice(['table', 'json', 'simple']),
    default='table',
    help='Output format'
)
def fetch(
    platforms: tuple,
    number: Optional[int],
    output: Optional[str],
    db: bool,
    db_url: str,
    visible: bool,
    relogin: bool,
    output_format: str
):
    """Fetch hot topics from specified platforms.

    Examples:
        topic-hub fetch weibo                    # Fetch Weibo topics
        topic-hub fetch weibo xiaohongshu        # Fetch multiple platforms
        topic-hub fetch weibo -n 10              # Limit to 10 topics
        topic-hub fetch weibo -o topics.json     # Save to JSON file
        topic-hub fetch weibo --db               # Save to database
        topic-hub fetch xiaohongshu --visible    # Show browser for login
    """
    platform_list = list(platforms)

    # Validate platform names
    available_platforms = discover_spiders().keys()
    for platform in platform_list:
        if platform not in available_platforms:
            print_error(f'Unknown platform "{platform}"')
            console.print(f"Available: {', '.join(sorted(available_platforms))}")
            sys.exit(1)

    # Fetch data
    console.print(f"[blue]Fetching from: {', '.join(platform_list)}[/]")
    headless = not visible

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
        transient=True
    ) as progress:
        task = progress.add_task("Fetching topics...", total=None)
        results = asyncio.run(
            fetch_multiple_platforms(platform_list, headless=headless, force_relogin=relogin)
        )
        progress.remove_task(task)

    # Display results
    all_topics = []
    has_error = False

    for platform_name, data in results.items():
        if data['error']:
            print_error(f"[{platform_name}] Fetch failed: {data['error']}")
            has_error = True
        else:
            topics = data['topics']
            all_topics.extend(topics)

            spider_class = get_spider_class(platform_name)

            if output_format == 'table':
                print_topics(topics, spider_class.display_name, number)
            elif output_format == 'simple':
                from cli.formatters import format_simple_list
                console.print(f"\n{spider_class.display_name}:")
                console.print(format_simple_list(topics, number))
            # json format is handled by output file option

    # Save to file if specified
    if output:
        output_path = Path(output)
        suffix = output_path.suffix.lower()

        if suffix == '.json':
            output_path.write_text(format_json(all_topics), encoding='utf-8')
            print_success(f"Data saved to: {output_path}")
        elif suffix == '.csv':
            # CSV output
            import csv
            with open(output_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(['rank', 'title', 'hot_value', 'url', 'platform', 'category'])
                for topic in all_topics:
                    writer.writerow([
                        topic.rank,
                        topic.title,
                        topic.hot_value or '',
                        topic.url or '',
                        topic.platform,
                        topic.category or ''
                    ])
            print_success(f"Data saved to: {output_path}")
        else:
            # Default to JSON
            json_path = output_path.with_suffix('.json')
            json_path.write_text(format_json(all_topics), encoding='utf-8')
            print_success(f"Data saved to: {json_path}")

    # Save to database if requested
    if db:
        try:
            session = get_db_session(db_url)

            for platform_name, data in results.items():
                if data['error']:
                    continue

                spider_class = get_spider_class(platform_name)
                platform = ensure_platform_in_db(session, platform_name, spider_class)

                # Update platform fetch status
                from datetime import datetime
                platform.last_fetch_at = datetime.now().replace(microsecond=0)
                platform.last_fetch_status = 'success' if not data['error'] else 'error'

                topics = data['topics']
                saved_count = save_topics_to_db(session, platform, topics)

                console.print(
                    f"[green]Saved {saved_count} new topics from "
                    f"{spider_class.display_name} to database[/]"
                )

            session.close()
            print_success(f"Total {len(all_topics)} topics processed")

        except Exception as e:
            print_error(f"Database error: {e}")
            has_error = True

    # Exit with error code if any fetch failed
    if has_error:
        sys.exit(1)
