"""
命令行参数测试
"""

import pytest
import sys
from pathlib import Path
from unittest.mock import AsyncMock, patch, MagicMock

sys.path.insert(0, str(Path(__file__).parent.parent))

from weibo_hot_spider import check_playwright_installed, install_instructions, main


class TestCheckPlaywright:
    """Playwright 安装检查测试"""

    def test_check_installed(self):
        """测试已安装的情况"""
        # playwright 应该已安装（因为测试依赖它）
        assert check_playwright_installed() is True

    @patch('builtins.__import__')
    def test_check_not_installed(self, mock_import):
        """测试未安装的情况"""
        mock_import.side_effect = ImportError("No module named 'playwright'")
        assert check_playwright_installed() is False


class TestMainFunction:
    """主函数测试"""

    @pytest.mark.asyncio
    @patch('weibo_hot_spider.check_playwright_installed')
    async def test_main_playwright_not_installed(self, mock_check, capsys):
        """测试 Playwright 未安装时的退出"""
        mock_check.return_value = False

        with pytest.raises(SystemExit) as exc_info:
            # 模拟命令行参数
            with patch.object(sys, 'argv', ['weibo_hot_spider.py']):
                await main()

        assert exc_info.value.code == 1
        captured = capsys.readouterr()
        assert '未安装 Playwright' in captured.err

    @pytest.mark.asyncio
    @patch('weibo_hot_spider.check_playwright_installed')
    @patch('weibo_hot_spider.WeiboHotSpider')
    async def test_main_success(self, mock_spider_class, mock_check):
        """测试主函数成功执行"""
        mock_check.return_value = True

        # 模拟抓取结果
        mock_spider = MagicMock()
        mock_spider.fetch_hot_topics = AsyncMock(return_value=[
            MagicMock(rank='1', title='话题', url='http://test', hot_value='100万')
        ])
        mock_spider_class.return_value = mock_spider

        with patch.object(sys, 'argv', ['weibo_hot_spider.py']):
            await main()

        mock_spider.fetch_hot_topics.assert_called_once()
        mock_spider.print_topics.assert_called_once()
