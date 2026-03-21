"""Xiaohongshu hot topics spider"""

from typing import List, Dict, Any
from playwright.async_api import Page

from core.base import BaseSpider
from core.models import HotTopic


class XiaohongshuSpider(BaseSpider):
    """小红书热搜爬虫"""

    name = "xiaohongshu"
    display_name = "小红书"
    requires_login = True
    login_url = "https://www.xiaohongshu.com"
    login_check_selector = "text=我, .user-icon, .avatar-img, .user-info"
    default_url = "https://www.xiaohongshu.com/explore"

    async def extract(self, page: Page) -> List[Dict[str, Any]]:
        """从小红书探索页面提取热门笔记数据"""
        print(f"[{self.display_name}] 等待内容加载...")
        # 等待内容加载
        await page.wait_for_selector('section.note-item, .feeds-page', timeout=30000)
        print(f"[{self.display_name}] 内容已加载")

        # 等待确保数据加载完成
        import asyncio
        await asyncio.sleep(2)

        print(f"[{self.display_name}] 开始执行提取脚本...")
        # 提取数据
        raw_data = await page.evaluate('''() => {
            const items = document.querySelectorAll('section.note-item, .note-item');
            const result = [];
            items.forEach((item, index) => {
                const titleEl = item.querySelector('.title, .note-title, a');
                const authorEl = item.querySelector('.author, .user-name');
                const likeEl = item.querySelector('.like-count, .count');
                const linkEl = item.querySelector('a');

                if (titleEl) {
                    const title = titleEl.textContent.trim();
                    const author = authorEl ? authorEl.textContent.trim() : '';
                    const likes = likeEl ? likeEl.textContent.trim() : '';
                    const url = linkEl ? linkEl.href : '';

                    result.push({
                        id: `note_${index}`,
                        title: title,
                        author: author,
                        likes: likes,
                        url: url,
                        rank: index + 1
                    });
                }
            });
            return result;
        }''')

        print(f"[{self.display_name}] 提取脚本完成，获取 {len(raw_data)} 条数据")
        return raw_data

    def parse(self, raw_items: List[Dict[str, Any]]) -> List[HotTopic]:
        """解析为 HotTopic 列表"""
        topics = []
        for item in raw_items:
            topic = HotTopic(
                id=f"xiaohongshu_{item.get('id', '')}",
                platform="xiaohongshu",
                rank=item.get('rank'),
                title=item.get('title', ''),
                url=item.get('url', ''),
                hot_value=item.get('likes', ''),
                extra={
                    "author": item.get('author', ''),
                    "original_id": item.get('id', '')
                }
            )
            topics.append(topic)

        return topics
