"""Weibo hot topics spider"""

from typing import List, Dict, Any
from playwright.async_api import Page

from core.base import BaseSpider
from core.models import HotTopic


class WeiboSpider(BaseSpider):
    """微博热搜爬虫"""

    name = "weibo"
    display_name = "微博"
    requires_login = False
    default_url = "https://s.weibo.com/top/summary"

    async def extract(self, page: Page) -> List[Dict[str, Any]]:
        """从微博热搜页面提取数据"""
        # 等待热搜列表加载
        await page.wait_for_selector('#pl_top_realtimehot', timeout=20000)

        # 等待确保数据加载完成
        import asyncio
        await asyncio.sleep(1)

        # 提取数据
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

                    result.push({
                        rank: rank,
                        title: title,
                        url: url,
                        hot_value: hot_value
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
            rank_raw = item.get('rank', '')
            try:
                rank = int(rank_raw)
                # rank 为 0 表示无排名（如置顶内容）
                if rank == 0:
                    rank = None
            except (ValueError, TypeError):
                rank = None

            topic = HotTopic(
                id=f"weibo_{index}",
                platform="weibo",
                rank=rank,
                title=item.get('title', ''),
                url=item.get('url', ''),
                hot_value=item.get('hot_value', '')
            )
            topics.append(topic)

        return topics
