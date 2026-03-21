"""Bilibili hot topics spider"""

from typing import List, Dict, Any
from playwright.async_api import Page
import asyncio

from core.base import BaseSpider
from core.models import HotTopic


class BilibiliSpider(BaseSpider):
    """B站热门视频爬虫"""

    name = "bilibili"
    display_name = "B站热门"
    requires_login = False
    default_url = "https://www.bilibili.com/v/popular/all"

    async def extract(self, page: Page) -> List[Dict[str, Any]]:
        """从B站热门页面提取数据"""
        # 等待视频列表加载
        await page.wait_for_selector('.card-list .video-card, .popular-list .video-card', timeout=30000)

        # 等待初始内容加载
        await asyncio.sleep(3)

        # 滚动页面触发懒加载（B站使用懒加载）
        for i in range(3):
            await page.evaluate('window.scrollBy(0, 800)')
            await asyncio.sleep(2)

        # 提取数据
        raw_data = await page.evaluate('''() => {
            const items = document.querySelectorAll('.video-card');
            const result = [];

            items.forEach((item, index) => {
                // 标题 - 使用 .video-name 类
                const titleEl = item.querySelector('.video-name');
                const title = titleEl ? titleEl.textContent.trim() : '';

                // 链接 - 视频链接
                const linkEl = item.querySelector('a[href*="/video/"]');
                let url = '';
                if (linkEl) {
                    url = linkEl.href;
                    // 如果是相对链接，补全域名
                    if (url.startsWith('//')) {
                        url = 'https:' + url;
                    }
                }

                // 播放量
                const playEl = item.querySelector('.play-text');
                let play_count = '';
                if (playEl) {
                    play_count = playEl.textContent.trim();
                }

                // UP主
                const upEl = item.querySelector('.up-name');
                const up_name = upEl ? upEl.textContent.trim() : '';

                // 弹幕数
                const danmakuEl = item.querySelector('.dm-text');
                const danmaku_count = danmakuEl ? danmakuEl.textContent.trim() : '';

                if (title) {
                    result.push({
                        id: `video_${index}`,
                        title: title,
                        url: url,
                        play_count: play_count,
                        up_name: up_name,
                        danmaku_count: danmaku_count,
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
            if item.get('play_count'):
                hot_parts.append(f"播放: {item['play_count']}")
            if item.get('up_name'):
                hot_parts.append(f"UP: {item['up_name']}")
            if item.get('danmaku_count'):
                hot_parts.append(f"弹幕: {item['danmaku_count']}")

            topic = HotTopic(
                id=f"bilibili_{item.get('id', '')}",
                platform="bilibili",
                rank=item.get('rank'),
                title=item.get('title', ''),
                url=item.get('url', ''),
                hot_value=' | '.join(hot_parts),
                extra={
                    "play_count": item.get('play_count', ''),
                    "up_name": item.get('up_name', ''),
                    "danmaku_count": item.get('danmaku_count', ''),
                    "original_id": item.get('id', '')
                }
            )
            topics.append(topic)

        return topics
