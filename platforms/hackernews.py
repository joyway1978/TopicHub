"""Hacker News spider"""

from typing import List, Dict, Any
from playwright.async_api import Page
import asyncio

from core.base import BaseSpider
from core.models import HotTopic


class HackerNewsSpider(BaseSpider):
    """Hacker News 热门文章爬虫

    抓取 Hacker News 首页热门文章
    """

    name = "hackernews"
    display_name = "Hacker News"
    requires_login = False
    default_url = "https://news.ycombinator.com"

    async def extract(self, page: Page) -> List[Dict[str, Any]]:
        """从 Hacker News 首页提取数据"""
        # 等待文章列表加载
        await page.wait_for_selector('.athing', timeout=30000)

        # 等待确保数据加载完成
        await asyncio.sleep(1)

        # 提取数据
        raw_data = await page.evaluate('''() => {
            const rows = document.querySelectorAll('.athing');
            const result = [];

            rows.forEach((row) => {
                // 排名
                const rankEl = row.querySelector('.rank');
                const rank = rankEl ? rankEl.textContent.trim().replace('.', '') : '';

                // 标题和链接
                const titleEl = row.querySelector('.titleline > a');
                const title = titleEl ? titleEl.textContent.trim() : '';
                let url = titleEl ? titleEl.getAttribute('href') : '';

                // 如果是相对链接，补全域名
                if (url && url.startsWith('item?id=')) {
                    url = 'https://news.ycombinator.com/' + url;
                }

                // 获取下一行的信息（分数、评论等）
                const subtextRow = row.nextElementSibling;
                let score = '';
                let comments = '';
                let author = '';

                if (subtextRow && subtextRow.classList.contains('subtext')) {
                    const scoreEl = subtextRow.querySelector('.score');
                    score = scoreEl ? scoreEl.textContent.trim() : '';

                    const authorEl = subtextRow.querySelector('.hnuser');
                    author = authorEl ? authorEl.textContent.trim() : '';

                    const links = subtextRow.querySelectorAll('a');
                    links.forEach(link => {
                        const text = link.textContent.trim();
                        if (text.includes('comment') || text === 'discuss') {
                            comments = text;
                        }
                    });
                }

                if (title) {
                    result.push({
                        id: row.id,
                        rank: rank,
                        title: title,
                        url: url,
                        score: score,
                        author: author,
                        comments: comments
                    });
                }
            });

            return result;
        }''')

        return raw_data

    def parse(self, raw_items: List[Dict[str, Any]]) -> List[HotTopic]:
        """解析为 HotTopic 列表"""
        topics = []
        for index, item in enumerate(raw_items):
            rank_raw = item.get('rank', index + 1)
            try:
                rank = int(rank_raw)
            except (ValueError, TypeError):
                rank = index + 1

            hot_parts = []
            if item.get('score'):
                hot_parts.append(item['score'])
            if item.get('comments'):
                hot_parts.append(item['comments'])
            if item.get('author'):
                hot_parts.append(f"by {item['author']}")

            topic = HotTopic(
                id=f"hackernews_{item.get('id', f'{index}')}",
                platform="hackernews",
                rank=rank,
                title=item.get('title', ''),
                url=item.get('url', ''),
                hot_value=' | '.join(hot_parts),
                extra={
                    "author": item.get('author', ''),
                    "comments": item.get('comments', ''),
                    "score": item.get('score', ''),
                    "original_id": item.get('id', '')
                }
            )
            topics.append(topic)

        return topics
