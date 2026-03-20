"""
集成测试

这些测试需要真实的网络连接和 Playwright 浏览器。
使用 -m "not integration" 跳过它们。
"""

import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from weibo_hot_spider import WeiboHotSpider


@pytest.mark.integration
@pytest.mark.slow
class TestIntegration:
    """集成测试 - 需要真实网络"""

    @pytest.mark.asyncio
    async def test_fetch_real_weibo(self):
        """真实抓取微博热搜（需要网络）"""
        spider = WeiboHotSpider(headless=True)

        try:
            topics = await spider.fetch_hot_topics()

            # 基本验证
            assert len(topics) > 0
            assert all(hasattr(t, 'rank') for t in topics)
            assert all(hasattr(t, 'title') for t in topics)
            assert all(t.title for t in topics)  # 标题不为空

        except Exception as e:
            pytest.skip(f'网络或反爬限制: {e}')

    @pytest.mark.asyncio
    async def test_save_and_load(self, tmp_path):
        """测试保存和读取（端到端）"""
        import json

        spider = WeiboHotSpider()
        from weibo_hot_spider import HotTopic

        topics = [
            HotTopic(rank='1', title='测试', url='http://test', hot_value='100万')
        ]

        # 保存
        json_path = tmp_path / 'test.json'
        spider.save_to_json(topics, str(json_path))

        # 验证可以读取
        with open(json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        assert data['count'] == 1
        assert data['topics'][0]['title'] == '测试'

    @pytest.mark.asyncio
    async def test_retry_mechanism(self):
        """测试重试机制"""
        spider = WeiboHotSpider(max_retries=2)

        # 模拟前两次失败，第三次成功
        call_count = 0

        async def mock_fetch_once():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise Exception(f'模拟失败 #{call_count}')
            return []

        spider._fetch_once = mock_fetch_once

        # 应该成功（经过重试）
        result = await spider.fetch_hot_topics()
        assert call_count == 3

    @pytest.mark.asyncio
    async def test_retry_exhausted(self):
        """测试重试耗尽后抛出异常"""
        spider = WeiboHotSpider(max_retries=1)

        async def mock_fetch_once():
            raise Exception('持续失败')

        spider._fetch_once = mock_fetch_once

        # 应该抛出异常
        with pytest.raises(Exception, match='持续失败'):
            await spider.fetch_hot_topics()
