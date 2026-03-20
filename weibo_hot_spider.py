#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
微博热搜话题抓取工具
使用 Playwright 自动化浏览器抓取微博实时热搜榜单
"""

import asyncio
import json
import csv
import argparse
import sys
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
from typing import List, Optional
from playwright.async_api import async_playwright, Page


# 错误消息常量
ERROR_MESSAGES = {
    'playwright_not_installed': """
错误：未安装 Playwright 依赖！

请按以下步骤安装：

1. 安装 Playwright Python 包：
   pip install playwright

2. 安装浏览器（只需安装 Chromium）：
   python3 -m playwright install chromium

安装完成后重新运行此脚本。
""",
    'fetch_failed': '\n抓取失败: {error}',
    'no_topics': '未能获取到任何热搜话题，请稍后重试',
    'solutions': '''\n可能的解决方案：
1. 检查网络连接是否正常
2. 检查是否可以访问 https://s.weibo.com/top/summary
3. 稍后重试（可能被反爬机制限制）'''
}


@dataclass
class HotTopic:
    """热搜话题数据模型"""
    rank: str
    title: str
    url: str
    hot_value: str

    @classmethod
    def from_dict(cls, data: dict) -> 'HotTopic':
        """从字典创建实例"""
        return cls(
            rank=data.get('rank', '-'),
            title=data.get('title', ''),
            url=data.get('url', ''),
            hot_value=data.get('hot_value', '')
        )


class PlaywrightContext:
    """Playwright 浏览器上下文管理器"""

    def __init__(self, headless: bool = True, timeout: int = 60000):
        self.headless = headless
        self.timeout = timeout
        self.user_agent = (
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) '
            'AppleWebKit/537.36 (KHTML, like Gecko) '
            'Chrome/120.0.0.0 Safari/537.36'
        )
        self._playwright = None
        self._browser = None
        self._context = None

    async def __aenter__(self):
        self._playwright = await async_playwright().start()
        self._browser = await self._playwright.chromium.launch(headless=self.headless)
        self._context = await self._browser.new_context(
            viewport={'width': 1920, 'height': 1080},
            user_agent=self.user_agent
        )
        return self._context

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self._browser:
            await self._browser.close()
        if self._playwright:
            await self._playwright.stop()


class WeiboHotSpider:
    """微博热搜抓取器"""

    def __init__(self, headless: bool = True, timeout: int = 60000, max_retries: int = 1):
        self.headless = headless
        self.timeout = timeout
        self.max_retries = max_retries

    async def fetch_hot_topics(self) -> List[HotTopic]:
        """
        抓取微博热搜话题

        Returns:
            List[HotTopic]: 热搜话题列表
        """
        last_error = None

        for attempt in range(self.max_retries + 1):
            try:
                return await self._fetch_once()
            except Exception as e:
                last_error = e
                if attempt < self.max_retries:
                    print(f'第 {attempt + 1} 次尝试失败，1秒后重试...', file=sys.stderr)
                    await asyncio.sleep(1)
                else:
                    break

        raise last_error

    async def _fetch_once(self) -> List[HotTopic]:
        """单次抓取实现"""
        async with PlaywrightContext(self.headless, self.timeout) as context:
            page = await context.new_page()

            print('正在访问微博热搜页面...', file=sys.stderr)
            # 使用 domcontentloaded 更快完成导航，然后手动等待元素
            await page.goto(
                'https://s.weibo.com/top/summary',
                timeout=self.timeout,
                wait_until='domcontentloaded'
            )

            # 等待热搜列表加载
            await page.wait_for_selector(
                '#pl_top_realtimehot',
                timeout=20000
            )

            # 额外等待确保数据加载完成
            await asyncio.sleep(1)

            # 提取热搜数据
            topics = await self._extract_topics(page)

            return topics

    async def _extract_topics(self, page: Page) -> List[HotTopic]:
        """从页面提取话题数据"""
        raw_data = await page.evaluate('''() => {
            const rows = document.querySelectorAll('#pl_top_realtimehot tbody tr');
            const result = [];
            rows.forEach(row => {
                const rankEl = row.querySelector('.ranktop, td:first-child');
                const titleEl = row.querySelector('td a');
                const hotEl = row.querySelector('td span');

                if (titleEl) {
                    const rank = rankEl ? rankEl.textContent.trim() : '-';
                    const title = titleEl.textContent.trim();
                    const url = titleEl.href;
                    const hot_value = hotEl ? hotEl.textContent.trim() : '';

                    // 只添加有效数据
                    if (title && title !== 'search_btn') {
                        result.push({
                            rank: rank,
                            title: title,
                            url: url,
                            hot_value: hot_value
                        });
                    }
                }
            });
            return result;
        }''')

        return [HotTopic.from_dict(item) for item in raw_data]

    def save_to_json(self, topics: List[HotTopic], filepath: str) -> None:
        """保存数据为JSON格式"""
        data = {
            'fetch_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'source': 'https://s.weibo.com/top/summary',
            'count': len(topics),
            'topics': [asdict(t) for t in topics]
        }
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            print(f'数据已保存至: {filepath}', file=sys.stderr)
        except (IOError, OSError) as e:
            print(f'保存文件失败: {e}', file=sys.stderr)
            raise

    def save_to_csv(self, topics: List[HotTopic], filepath: str) -> None:
        """保存数据为CSV格式"""
        if not topics:
            print('没有数据可保存', file=sys.stderr)
            return

        try:
            with open(filepath, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.DictWriter(f, fieldnames=['rank', 'title', 'hot_value', 'url'])
                writer.writeheader()
                writer.writerows([asdict(t) for t in topics])
            print(f'数据已保存至: {filepath}', file=sys.stderr)
        except (IOError, OSError) as e:
            print(f'保存文件失败: {e}', file=sys.stderr)
            raise

    def print_topics(self, topics: List[HotTopic], limit: Optional[int] = None) -> None:
        """在控制台打印热搜话题"""
        if not topics:
            print('未获取到任何热搜话题', file=sys.stderr)
            return

        print('\n' + '=' * 60)
        print(f'🔥 微博实时热搜榜 ({datetime.now().strftime("%Y-%m-%d %H:%M:%S")})')
        print('=' * 60)

        display_topics = topics[:limit] if limit else topics

        for topic in display_topics:
            rank = topic.rank
            title = topic.title
            hot = topic.hot_value

            # 根据排名添加特殊标记
            if rank == '1':
                prefix = '🥇'
            elif rank == '2':
                prefix = '🥈'
            elif rank == '3':
                prefix = '🥉'
            elif rank == '-' or not rank:
                prefix = '•'
            else:
                prefix = f'{rank}.'

            hot_str = f' - {hot}' if hot else ''
            print(f'{prefix} {title}{hot_str}')

        if limit and len(topics) > limit:
            print(f'\n... 还有 {len(topics) - limit} 条话题 ...')

        print('=' * 60)
        print(f'共获取 {len(topics)} 条热搜话题')


def check_playwright_installed() -> bool:
    """检查是否安装了 Playwright"""
    try:
        import playwright
        return True
    except ImportError:
        return False


def install_instructions():
    """打印安装指导"""
    print(ERROR_MESSAGES['playwright_not_installed'], file=sys.stderr)


async def main():
    parser = argparse.ArgumentParser(
        description='微博热搜话题抓取工具',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
示例:
  python weibo_hot_spider.py                    # 直接显示热搜
  python weibo_hot_spider.py -n 10              # 只显示前10条
  python weibo_hot_spider.py -o hot.json        # 保存为JSON
  python weibo_hot_spider.py -o hot.csv         # 保存为CSV
  python weibo_hot_spider.py --visible          # 显示浏览器窗口（调试用）
        '''
    )

    parser.add_argument(
        '-n', '--number',
        type=int,
        default=None,
        help='显示前N条热搜（默认显示全部）'
    )
    parser.add_argument(
        '-o', '--output',
        type=str,
        default=None,
        help='输出文件路径（支持 .json 或 .csv 格式）'
    )
    parser.add_argument(
        '--visible',
        action='store_true',
        help='显示浏览器窗口（默认无头模式）'
    )

    args = parser.parse_args()

    # 检查依赖
    if not check_playwright_installed():
        install_instructions()
        sys.exit(1)

    # 创建抓取器
    spider = WeiboHotSpider(headless=not args.visible)

    try:
        # 抓取数据
        topics = await spider.fetch_hot_topics()

        if not topics:
            print(ERROR_MESSAGES['no_topics'], file=sys.stderr)
            sys.exit(1)

        # 打印到控制台
        spider.print_topics(topics, limit=args.number)

        # 保存到文件
        if args.output:
            output_path = Path(args.output)
            suffix = output_path.suffix.lower()

            if suffix == '.json':
                spider.save_to_json(topics, str(output_path))
            elif suffix == '.csv':
                spider.save_to_csv(topics, str(output_path))
            else:
                # 默认保存为JSON
                spider.save_to_json(topics, str(output_path.with_suffix('.json')))

    except Exception as e:
        print(ERROR_MESSAGES['fetch_failed'].format(error=e), file=sys.stderr)
        print(ERROR_MESSAGES['solutions'], file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    asyncio.run(main())
