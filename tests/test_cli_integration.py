"""Integration tests for topic_hub CLI"""

import pytest
import subprocess
import sys
from pathlib import Path


class TestCLI:
    """CLI integration tests"""

    def test_help(self):
        """测试帮助信息"""
        result = subprocess.run(
            [sys.executable, 'topic_hub.py', '--help'],
            capture_output=True,
            text=True
        )
        assert result.returncode == 0
        assert '多平台热搜聚合器' in result.stdout

    def test_list_platforms(self):
        """测试列出平台"""
        result = subprocess.run(
            [sys.executable, 'topic_hub.py', '--list'],
            capture_output=True,
            text=True
        )
        assert result.returncode == 0
        assert 'weibo' in result.stdout
        assert 'xiaohongshu' in result.stdout

    def test_no_platforms(self):
        """测试无平台参数时的错误"""
        result = subprocess.run(
            [sys.executable, 'topic_hub.py'],
            capture_output=True,
            text=True
        )
        assert result.returncode == 1
        output = result.stderr + result.stdout
        assert '请指定至少一个平台' in output or 'error' in output.lower()

    def test_unknown_platform(self):
        """测试未知平台"""
        result = subprocess.run(
            [sys.executable, 'topic_hub.py', 'unknown_platform'],
            capture_output=True,
            text=True
        )
        assert result.returncode == 1
        output = result.stderr + result.stdout
        assert '未知平台' in output or 'Unknown platform' in output or 'error' in output.lower()
