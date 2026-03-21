"""Zhihu hot topics spider"""

from typing import List, Dict, Any
from playwright.async_api import Page
import asyncio

from core.base import BaseSpider
from core.models import HotTopic


class ZhihuSpider(BaseSpider):
    """知乎热榜爬虫

    知乎热榜需要登录才能查看完整内容
    """

    name = "zhihu"
    display_name = "知乎"
    requires_login = True
    login_url = "https://www.zhihu.com/signin"
    login_check_selector = ".Topstory-content, .HotList, [data-za-detail-view-path]"
    default_url = "https://www.zhihu.com/hot"

    async def extract(self, page: Page) -> List[Dict[str, Any]]:
        """从知乎热榜页面提取热门话题数据"""
        # 等待内容加载
        await page.wait_for_selector('.HotItem, .HotList-item, [data-za-detail-view-path]', timeout=30000)

        # 等待确保数据加载完成
        await asyncio.sleep(2)

        # 提取数据
        raw_data = await page.evaluate('''() => {
            // 知乎热榜可能有不同的结构，尝试多种选择器
            const items = document.querySelectorAll('.HotItem, .HotList-item, [data-za-detail-view-path]');
            const result = [];

            items.forEach((item, index) => {
                // 尝试多种标题选择器
                let titleEl = item.querySelector('.HotItem-title, .ContentItem-title, h2, h3, .title a, a');

                // 热度/分数
                let hotEl = item.querySelector('.HotItem-metrics, .ContentItem-metrics, .metrics, [class*="metrics"]');

                // 链接
                let linkEl = item.querySelector('a[href*="/question/"], a[href*="/p/"]');

                if (titleEl) {
                    const title = titleEl.textContent.trim();
                    const hot = hotEl ? hotEl.textContent.trim() : '';
                    const url = linkEl ? linkEl.href : '';

                    if (title && title.length > 0) {
                        result.push({
                            id: `zhihu_${index}`,
                            title: title,
                            hot_value: hot,
                            url: url,
                            rank: index + 1
                        });
                    }
                }
            });

            return result;
        }''')

        return raw_data

    def parse(self, raw_items: List[Dict[str, Any]]) -> List[HotTopic]:
        """解析为 HotTopic 列表"""
        topics = []
        for item in raw_items:
            topic = HotTopic(
                id=f"zhihu_{item.get('id', '')}",
                platform="zhihu",
                rank=item.get('rank'),
                title=item.get('title', ''),
                url=item.get('url', ''),
                hot_value=item.get('hot_value', ''),
                extra={
                    "original_id": item.get('id', '')
                }
            )
            topics.append(topic)

        return topics
