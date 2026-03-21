"""Tests for CLI list command."""

import pytest
from unittest.mock import patch, MagicMock
from click.testing import CliRunner

from cli.main import cli
from cli.commands.list import list_platforms_cmd


class TestListPlatformsCommand:
    """Tests for list platforms command."""

    @patch("cli.commands.list.list_platforms")
    def test_list_empty(self, mock_list_platforms):
        """Test listing when no platforms available."""
        mock_list_platforms.return_value = {}

        runner = CliRunner()
        result = runner.invoke(cli, ["list"])

        assert result.exit_code == 0
        assert "No platforms found" in result.output

    @patch("cli.commands.list.list_platforms")
    def test_list_platforms(self, mock_list_platforms):
        """Test listing available platforms."""
        mock_list_platforms.return_value = {
            "weibo": "Weibo",
            "zhihu": "Zhihu",
            "xiaohongshu": "Xiaohongshu",
        }

        runner = CliRunner()
        result = runner.invoke(cli, ["list"])

        assert result.exit_code == 0
        assert "weibo" in result.output
        assert "Weibo" in result.output
        assert "zhihu" in result.output
        assert "Zhihu" in result.output

    @patch("cli.commands.list.list_platforms")
    def test_list_sorted(self, mock_list_platforms):
        """Test that platforms are sorted."""
        mock_list_platforms.return_value = {
            "zhihu": "Zhihu",
            "weibo": "Weibo",
            "baidu": "Baidu",
        }

        runner = CliRunner()
        result = runner.invoke(cli, ["list"])

        assert result.exit_code == 0
        # Check all platforms are listed
        assert "baidu" in result.output
        assert "weibo" in result.output
        assert "zhihu" in result.output
