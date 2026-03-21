"""Integration tests for topic_hub CLI"""

import pytest
import subprocess
import sys
from pathlib import Path


class TestCLI:
    """CLI integration tests for new Click-based CLI"""

    def test_help(self):
        """Test help information"""
        result = subprocess.run(
            [sys.executable, 'topic_hub.py', '--help'],
            capture_output=True,
            text=True
        )
        assert result.returncode == 0
        assert 'Topic Hub' in result.stdout

    def test_list_platforms(self):
        """Test listing platforms"""
        result = subprocess.run(
            [sys.executable, 'topic_hub.py', 'list'],
            capture_output=True,
            text=True
        )
        assert result.returncode == 0
        assert 'weibo' in result.stdout.lower() or '微博' in result.stdout
        assert 'xiaohongshu' in result.stdout.lower() or '小红书' in result.stdout

    def test_fetch_no_platforms(self):
        """Test fetch without platforms shows error"""
        result = subprocess.run(
            [sys.executable, 'topic_hub.py', 'fetch'],
            capture_output=True,
            text=True
        )
        # Click shows usage error when required argument is missing
        assert result.returncode != 0
        output = result.stderr + result.stdout
        assert 'Missing argument' in output or 'Usage:' in output

    def test_fetch_unknown_platform(self):
        """Test fetch with unknown platform"""
        result = subprocess.run(
            [sys.executable, 'topic_hub.py', 'fetch', 'unknown_platform'],
            capture_output=True,
            text=True
        )
        assert result.returncode == 1
        output = result.stderr + result.stdout
        assert 'Unknown platform' in output or 'unknown' in output.lower()

    def test_version(self):
        """Test version flag"""
        result = subprocess.run(
            [sys.executable, 'topic_hub.py', '--version'],
            capture_output=True,
            text=True
        )
        assert result.returncode == 0
        assert 'topic-hub' in result.stdout.lower() or '0.2.0' in result.stdout

    def test_config_help(self):
        """Test config command help"""
        result = subprocess.run(
            [sys.executable, 'topic_hub.py', 'config', '--help'],
            capture_output=True,
            text=True
        )
        assert result.returncode == 0
        assert 'Configuration' in result.stdout or 'config' in result.stdout.lower()

    def test_fetch_help(self):
        """Test fetch command help"""
        result = subprocess.run(
            [sys.executable, 'topic_hub.py', 'fetch', '--help'],
            capture_output=True,
            text=True
        )
        assert result.returncode == 0
        assert 'Fetch hot topics' in result.stdout or 'PLATFORMS' in result.stdout
