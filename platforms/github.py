"""GitHub trending spider"""

from typing import List, Dict, Any
from playwright.async_api import Page
import asyncio

from core.base import BaseSpider
from core.models import HotTopic


class GitHubSpider(BaseSpider):
    """GitHub Trending 爬虫

    抓取 GitHub 上每日热门仓库
    """

    name = "github"
    display_name = "GitHub Trending"
    requires_login = False
    default_url = "https://github.com/trending"

    async def extract(self, page: Page) -> List[Dict[str, Any]]:
        """从 GitHub Trending 页面提取数据"""
        # 等待仓库列表加载
        await page.wait_for_selector('article.Box-row', timeout=30000)

        # 等待确保数据加载完成
        await asyncio.sleep(2)

        # 提取数据
        raw_data = await page.evaluate('''() => {
            const items = document.querySelectorAll('article.Box-row');
            const result = [];

            items.forEach((item, index) => {
                // 仓库名称和链接
                const linkEl = item.querySelector('h2 a');
                const full_name = linkEl ? linkEl.textContent.trim().replace(/\\s+/g, '') : '';
                const url = linkEl ? 'https://github.com' + linkEl.getAttribute('href') : '';

                // 描述
                const descEl = item.querySelector('p[class*="color-fg-muted"]');
                const description = descEl ? descEl.textContent.trim() : '';

                // 编程语言
                const langEl = item.querySelector('[itemprop="programmingLanguage"]');
                const language = langEl ? langEl.textContent.trim() : '';

                // Stars 数量
                const starsEl = item.querySelector('a[href*="/stargazers"]');
                const stars = starsEl ? starsEl.textContent.trim() : '';

                // 今日新增 stars
                const todayStarsEl = item.querySelector('span.d-inline-block.float-sm-right');
                let today_stars = '';
                if (todayStarsEl) {
                    today_stars = todayStarsEl.textContent.trim();
                }

                // Forks
                const forksEl = item.querySelector('a[href*="/forks"]');
                const forks = forksEl ? forksEl.textContent.trim() : '';

                if (full_name) {
                    result.push({
                        id: full_name.replace('/', '_'),
                        full_name: full_name,
                        url: url,
                        description: description,
                        language: language,
                        stars: stars,
                        today_stars: today_stars,
                        forks: forks,
                        rank: index + 1
                    });
                }
            });

            return result;
        }''')

        return raw_data

    def parse(self, raw_items: List[Dict[str, Any]]) -> List[HotTopic]:
        """解析为 HotTopic 列表"""
        topics = []
        for item in raw_items:
            hot_parts = []
            if item.get('language'):
                hot_parts.append(f"语言: {item['language']}")
            if item.get('stars'):
                hot_parts.append(f"★ {item['stars']}")
            if item.get('today_stars'):
                hot_parts.append(f"今日 +{item['today_stars']}")

            topic = HotTopic(
                id=f"github_{item.get('id', '')}",
                platform="github",
                rank=item.get('rank'),
                title=item.get('full_name', ''),
                url=item.get('url', ''),
                hot_value=' | '.join(hot_parts),
                extra={
                    "description": item.get('description', ''),
                    "language": item.get('language', ''),
                    "stars": item.get('stars', ''),
                    "today_stars": item.get('today_stars', ''),
                    "forks": item.get('forks', ''),
                    "original_id": item.get('id', '')
                }
            )
            topics.append(topic)

        return topics
