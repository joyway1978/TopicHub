#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Topic Hub - 多平台热搜聚合器

Usage:
    python topic_hub.py weibo                    # 抓取微博
    python topic_hub.py xiaohongshu              # 抓取小红书
    python topic_hub.py weibo xiaohongshu        # 抓取多个平台
    python topic_hub.py weibo -n 10              # 限制数量
    python topic_hub.py weibo -o topics.json     # 保存为JSON
    python topic_hub.py weibo --db               # 保存到数据库
    python topic_hub.py --config config.yaml     # 使用配置文件
"""

import argparse
import asyncio
import sys
import json
from pathlib import Path
from typing import List, Optional

from platforms.discovery import discover_spiders, get_spider_class, list_platforms
from core.storage import StorageManager
from core.models import HotTopic


def create_parser() -> argparse.ArgumentParser:
    """创建命令行参数解析器"""
    parser = argparse.ArgumentParser(
        description='Topic Hub - 多平台热搜聚合器',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
示例:
  python topic_hub.py weibo                    # 抓取微博热搜
  python topic_hub.py xiaohongshu              # 抓取小红书热搜（需登录）
  python topic_hub.py weibo xiaohongshu        # 同时抓取多个平台
  python topic_hub.py weibo -n 10              # 只显示前10条
  python topic_hub.py weibo -o hot.json        # 保存为JSON
  python topic_hub.py weibo -o hot.csv         # 保存为CSV
  python topic_hub.py weibo --db               # 保存到SQLite数据库
  python topic_hub.py --list                   # 列出所有可用平台
        '''
    )

    # 位置参数：平台列表
    parser.add_argument(
        'platforms',
        nargs='*',
        help='要抓取的平台（如 weibo xiaohongshu）'
    )

    # 可选参数
    parser.add_argument(
        '-n', '--number',
        type=int,
        default=None,
        help='限制显示数量'
    )

    parser.add_argument(
        '-o', '--output',
        type=str,
        default=None,
        help='输出文件路径（支持 .json 或 .csv）'
    )

    parser.add_argument(
        '--db',
        action='store_true',
        help='保存到SQLite数据库'
    )

    parser.add_argument(
        '--list',
        action='store_true',
        help='列出所有可用平台'
    )

    parser.add_argument(
        '--config',
        type=str,
        default=None,
        help='配置文件路径（YAML格式）'
    )

    parser.add_argument(
        '--visible',
        action='store_true',
        help='显示浏览器窗口（调试用）'
    )

    parser.add_argument(
        '--relogin',
        action='store_true',
        help='强制重新登录（用于需要登录的平台）'
    )

    return parser


def print_topics(topics: List[HotTopic], platform_name: str, limit: Optional[int] = None):
    """格式化打印话题列表"""
    if not topics:
        print(f'[{platform_name}] 未获取到任何话题')
        return

    print('\n' + '=' * 60)
    print(f'🔥 {platform_name} ({len(topics)} 条话题)')
    print('=' * 60)

    display_topics = topics[:limit] if limit else topics

    for topic in display_topics:
        rank = topic.rank
        title = topic.title
        hot = topic.hot_value or ''
        category = f"[{topic.category}] " if topic.category else ''

        # 根据排名添加特殊标记
        if rank == 1:
            prefix = '🥇'
        elif rank == 2:
            prefix = '🥈'
        elif rank == 3:
            prefix = '🥉'
        elif rank is None or rank == '-':
            prefix = '•'
        else:
            prefix = f'{rank}.'

        hot_str = f' - {hot}' if hot else ''
        print(f'{prefix} {category}{title}{hot_str}')

    if limit and len(topics) > limit:
        print(f'\n... 还有 {len(topics) - limit} 条话题 ...')

    print('=' * 60)


async def fetch_single_platform(platform_name: str, headless: bool = True, force_relogin: bool = False) -> tuple:
    """抓取单个平台

    Returns:
        (platform_name, topics_list, error_message)
    """
    try:
        spider_class = get_spider_class(platform_name)

        # 检查是否需要登录
        requires_login = getattr(spider_class, 'requires_login', False)

        # 如果需要登录，检查是否有有效cookie
        needs_visible_browser = False
        if requires_login and not force_relogin:
            # 临时检查cookie是否存在
            from core.auth import AuthManager
            auth = AuthManager(platform_name)
            if not auth.has_cookies:
                needs_visible_browser = True

        # 如果需要登录但没有cookie，强制使用非headless模式
        if needs_visible_browser and headless:
            print(f"[{spider_class.display_name}] 首次使用需要登录，自动切换到浏览器模式...")
            headless = False

        spider = spider_class(headless=headless)

        # 强制重新登录
        if force_relogin and spider.requires_login and spider.auth:
            await spider.auth.clear_cookies()
            # 强制非headless模式以便登录
            if headless:
                print(f"[{spider.display_name}] 重新登录需要浏览器窗口...")
                headless = False
                spider = spider_class(headless=headless)

        try:
            topics = await spider.fetch()
            return (platform_name, topics, None)
        except Exception as e:
            error_msg = str(e)
            # 检查是否是登录相关的错误
            if ("需要登录" in error_msg or "登录状态已过期" in error_msg) and headless:
                # 自动切换到浏览器模式重试
                print(f"[{spider_class.display_name}] 登录凭证无效，自动切换到浏览器模式...")
                spider = spider_class(headless=False)
                topics = await spider.fetch()
                return (platform_name, topics, None)
            raise

    except Exception as e:
        return (platform_name, [], str(e))


async def fetch_multiple_platforms(platform_names: List[str], headless: bool = True, force_relogin: bool = False) -> dict:
    """并发抓取多个平台"""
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


def save_results(results: dict, args, storage: StorageManager):
    """保存结果到文件或数据库"""
    all_topics = []
    for platform_data in results.values():
        all_topics.extend(platform_data['topics'])

    # 保存到文件
    if args.output:
        output_path = Path(args.output)
        suffix = output_path.suffix.lower()

        if suffix == '.json':
            storage.save_to_json(all_topics, str(output_path))
            print(f'\n数据已保存至: {output_path}')
        elif suffix == '.csv':
            storage.save_to_csv(all_topics, str(output_path))
            print(f'\n数据已保存至: {output_path}')
        else:
            # 默认JSON
            storage.save_to_json(all_topics, str(output_path.with_suffix('.json')))
            print(f'\n数据已保存至: {output_path}.json')

    # 保存到数据库
    if args.db:
        storage.save_to_db(all_topics)
        print(f'\n数据已保存到数据库 ({len(all_topics)} 条)')


async def main():
    """主入口"""
    parser = create_parser()
    args = parser.parse_args()

    # 列出平台
    if args.list:
        platforms = list_platforms()
        print('可用平台:')
        for name, display_name in platforms.items():
            print(f'  {name:15} - {display_name}')
        return

    # 检查平台参数
    if not args.platforms:
        parser.print_help()
        print('\n错误: 请指定至少一个平台，或使用 --list 查看可用平台')
        sys.exit(1)

    # 验证平台名称
    available_platforms = discover_spiders().keys()
    for platform in args.platforms:
        if platform not in available_platforms:
            print(f'错误: 未知平台 "{platform}"')
            print(f'可用平台: {", ".join(available_platforms)}')
            sys.exit(1)

    # 初始化存储
    storage = StorageManager()

    # 抓取数据
    print(f'开始抓取: {", ".join(args.platforms)}')
    headless = not args.visible

    results = await fetch_multiple_platforms(args.platforms, headless=headless, force_relogin=args.relogin)

    # 显示结果
    for platform_name, data in results.items():
        if data['error']:
            print(f'\n[{platform_name}] 抓取失败: {data["error"]}')
        else:
            print_topics(
                data['topics'],
                get_spider_class(platform_name).display_name,
                args.number
            )

    # 保存结果
    save_results(results, args, storage)

    # 退出码
    has_error = any(d['error'] for d in results.values())
    if has_error:
        sys.exit(1)


if __name__ == '__main__':
    asyncio.run(main())
