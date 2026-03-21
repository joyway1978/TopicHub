"""Baidu hot topics spider"""

from typing import List, Dict, Any
from playwright.async_api import Page

from core.base import BaseSpider
from core.models import HotTopic


class BaiduSpider(BaseSpider):
    """百度热搜爬虫"""

    name = "baidu"
    display_name = "百度热搜"
    requires_login = False
    default_url = "https://top.baidu.com/board?tab=realtime"

    async def extract(self, page: Page) -> List[Dict[str, Any]]:
        """从百度热搜页面提取数据"""
        # 等待热搜列表加载
        await page.wait_for_selector('.category-wrap_iQLoo', timeout=20000)

        # 等待确保数据加载完成
        import asyncio
        await asyncio.sleep(2)

        # 提取数据
        raw_data = await page.evaluate('''() => {
            const items = document.querySelectorAll('.category-wrap_iQLoo');
            const result = [];

            items.forEach((item, index) => {
                // 排名
                const rankEl = item.querySelector('.index_1Ew5p');
                let rank = index + 1;
                if (rankEl) {
                    const rankText = rankEl.textContent.trim();
                    const rankNum = parseInt(rankText);
                    if (!isNaN(rankNum)) {
                        rank = rankNum;
                    }
                }

                // 标题和链接
                const titleEl = item.querySelector('a');
                const title = titleEl ? titleEl.textContent.trim() : '';
                const url = titleEl ? titleEl.href : '';

                // 热搜指数
                const hotEl = item.querySelector('.hot-index_1Bl1Y, .heat-score');
                let hot_value = '';
                if (hotEl) {
                    hot_value = hotEl.textContent.trim();
                } else {
                    // 尝试从文本中提取数字作为热度
                    const textContent = item.textContent;
                    const match = textContent.match(/(\\d+)/);
                    if (match) {
                        hot_value = match[1];
                    }
                }

                if (title) {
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
            rank_raw = item.get('rank', index + 1)
            try:
                rank = int(rank_raw)
            except (ValueError, TypeError):
                rank = index + 1

            topic = HotTopic(
                id=f"baidu_{index}",
                platform="baidu",
                rank=rank,
                title=item.get('title', ''),
                url=item.get('url', ''),
                hot_value=item.get('hot_value', '')
            )
            topics.append(topic)

        return topics
