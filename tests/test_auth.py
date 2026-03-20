"""Tests for AuthManager"""

import pytest
import json
import tempfile
from pathlib import Path
from core.auth import AuthManager


class TestAuthManager:
    """AuthManager tests"""

    def test_init_creates_cookie_dir(self, tmp_path):
        """初始化创建cookie目录"""
        cookie_dir = tmp_path / "test_cookies"
        auth = AuthManager("test_platform", str(cookie_dir))
        assert cookie_dir.exists()
        assert auth.cookie_file == cookie_dir / "test_platform.json"

    def test_has_cookies_false_when_no_file(self, tmp_path):
        """没有cookie文件时返回False"""
        cookie_dir = tmp_path / "test_cookies"
        auth = AuthManager("test_platform", str(cookie_dir))
        assert auth.has_cookies is False

    def test_has_cookies_true_when_file_exists(self, tmp_path):
        """cookie文件存在时返回True"""
        cookie_dir = tmp_path / "test_cookies"
        auth = AuthManager("test_platform", str(cookie_dir))
        # 创建空cookie文件
        auth.cookie_file.write_text("[]")
        assert auth.has_cookies is True

    def test_clear_cookies(self, tmp_path):
        """清除cookie文件"""
        cookie_dir = tmp_path / "test_cookies"
        auth = AuthManager("test_platform", str(cookie_dir))
        auth.cookie_file.write_text("[]")
        assert auth.has_cookies is True

        import asyncio
        asyncio.run(auth.clear_cookies())
        assert auth.has_cookies is False
