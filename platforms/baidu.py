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
                // 排名 - 在第一个 a 标签（img-wrapper_29V76 类）中
                const rankEl = item.querySelector('.img-wrapper_29V76, .index_1Ew5p');
                let rank = index + 1;
                if (rankEl) {
                    const rankText = rankEl.textContent.trim();
                    const rankNum = parseInt(rankText);
                    if (!isNaN(rankNum)) {
                        rank = rankNum;
                    }
                }

                // 标题和链接 - 使用 title_dIF3B 类选择器
                const titleEl = item.querySelector('.title_dIF3B, .title-wrap a');
                const title = titleEl ? titleEl.textContent.trim() : '';
                const url = titleEl ? titleEl.href : '';

                // 热搜指数 - 使用包含 hot-index 的属性选择器（类名是动态生成的）
                const hotEl = item.querySelector('[class*="hot-index"], .heat-score');
                let hot_value = '';
                if (hotEl) {
                    hot_value = hotEl.textContent.trim();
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
