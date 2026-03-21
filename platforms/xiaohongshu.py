"""Xiaohongshu hot topics spider"""

from typing import List, Dict, Any
from playwright.async_api import Page

from core.base import BaseSpider
from core.models import HotTopic


class XiaohongshuSpider(BaseSpider):
    """小红书热搜爬虫"""

    name = "xiaohongshu"
    display_name = "小红书"
    requires_login = False  # 小红书探索页面不需要登录
    default_url = "https://www.xiaohongshu.com/explore"

    async def extract(self, page: Page) -> List[Dict[str, Any]]:
        """从小红书探索页面提取热门笔记数据"""
        import asyncio

        # 等待内容加载
        await page.wait_for_selector('section.note-item, .feeds-page', timeout=30000)

        # 尝试关闭登录弹窗
        try:
            # 等待弹窗出现
            await asyncio.sleep(2)

            # 小红书登录弹窗通常点击遮罩层或按 ESC 关闭
            # 先尝试点击页面其他区域（非弹窗区域）
            try:
                # 点击页面左上角（通常是logo区域，不会触发登录）
                await page.mouse.click(50, 50)
                await asyncio.sleep(0.5)
            except:
                pass

            # 尝试按 ESC 键关闭
            try:
                await page.keyboard.press('Escape')
                await asyncio.sleep(0.5)
            except:
                pass

            # 尝试点击遮罩层关闭
            mask_selectors = ['.mask', '[class*="mask"]', '.modal-mask']
            for sel in mask_selectors:
                try:
                    mask = await page.query_selector(sel)
                    if mask:
                        is_visible = await mask.is_visible()
                        if is_visible:
                            await mask.click()
                            await asyncio.sleep(0.5)
                            break
                except:
                    pass

        except Exception as e:
            print(f"[{self.display_name}] 关闭弹窗时出错: {e}")

        # 等待确保数据加载完成
        await asyncio.sleep(2)

        # 提取数据
        raw_data = await page.evaluate('''() => {
            const items = document.querySelectorAll('section.note-item, .note-item');
            const result = [];
            items.forEach((item, index) => {
                // 优先使用 .title，然后是第一个有文本的 a 标签
                let titleEl = item.querySelector('.title, .note-title');
                if (!titleEl || !titleEl.textContent.trim()) {
                    // 如果 .title 为空，尝试找有文本的 a 标签
                    const links = item.querySelectorAll('a');
                    for (const link of links) {
                        const text = link.textContent.trim();
                        if (text && text.length > 0) {
                            titleEl = link;
                            break;
                        }
                    }
                }

                const authorEl = item.querySelector('.author, .user-name, .author-wrapper a');
                const likeEl = item.querySelector('.like-count, .count, .likes');
                const linkEl = item.querySelector('a[href*="/explore/"]');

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
