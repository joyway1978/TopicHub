"""Tests for CLI formatters module."""

import pytest
import json
from datetime import datetime
from unittest.mock import MagicMock, patch

from core.models import HotTopic
from cli.formatters import (
    format_table,
    format_json,
    format_simple_list,
    print_topics,
    print_platforms,
    _format_rank,
    print_error,
    print_success,
    print_info,
)


class TestFormatRank:
    """Tests for _format_rank function."""

    def test_rank_none(self):
        """Test formatting None rank."""
        assert _format_rank(None) == "•"

    def test_rank_first(self):
        """Test formatting rank 1."""
        result = _format_rank(1)
        assert "1" in result
        assert "bold" in result

    def test_rank_second(self):
        """Test formatting rank 2."""
        result = _format_rank(2)
        assert "2" in result

    def test_rank_third(self):
        """Test formatting rank 3."""
        result = _format_rank(3)
        assert "3" in result

    def test_rank_other(self):
        """Test formatting other ranks."""
        assert _format_rank(10) == "10"
        assert _format_rank(100) == "100"


class TestFormatTable:
    """Tests for format_table function."""

    def test_empty_topics(self):
        """Test formatting empty topic list."""
        from rich.table import Table
        result = format_table([], "Test Platform")
        assert isinstance(result, Table)

    def test_with_topics(self):
        """Test formatting with topics."""
        from rich.table import Table
        topics = [
            HotTopic(
                id="1",
                platform="weibo",
                rank=1,
                title="Test Topic 1",
                hot_value="100万",
                category="Hot"
            ),
            HotTopic(
                id="2",
                platform="weibo",
                rank=2,
                title="Test Topic 2",
                hot_value="50万",
                category="New"
            ),
        ]
        result = format_table(topics, "Weibo", limit=1)
        assert isinstance(result, Table)

    def test_with_limit(self):
        """Test formatting with limit."""
        from rich.table import Table
        topics = [
            HotTopic(id=str(i), platform="weibo", rank=i, title=f"Topic {i}")
            for i in range(1, 11)
        ]
        result = format_table(topics, "Weibo", limit=5)
        assert isinstance(result, Table)


class TestFormatJson:
    """Tests for format_json function."""

    def test_empty_list(self):
        """Test formatting empty list."""
        result = format_json([])
        data = json.loads(result)
        assert data["count"] == 0
        assert data["topics"] == []
        assert "fetch_time" in data

    def test_with_topics(self):
        """Test formatting with topics."""
        topics = [
            HotTopic(
                id="1",
                platform="weibo",
                rank=1,
                title="Test Topic",
                hot_value="100万",
                url="http://test.com",
                category="Hot"
            ),
        ]
        result = format_json(topics)
        data = json.loads(result)
        assert data["count"] == 1
        assert len(data["topics"]) == 1
        assert data["topics"][0]["title"] == "Test Topic"


class TestFormatSimpleList:
    """Tests for format_simple_list function."""

    def test_empty_list(self):
        """Test formatting empty list."""
        result = format_simple_list([])
        assert result == ""

    def test_with_topics(self):
        """Test formatting with topics."""
        topics = [
            HotTopic(id="1", platform="weibo", rank=1, title="Topic 1", hot_value="100万"),
            HotTopic(id="2", platform="weibo", rank=2, title="Topic 2", category="New"),
        ]
        result = format_simple_list(topics)
        lines = result.split("\n")
        assert len(lines) == 2
        assert "Topic 1" in lines[0]
        assert "100万" in lines[0]
        assert "[New]" in lines[1]

    def test_with_limit(self):
        """Test formatting with limit."""
        topics = [
            HotTopic(id=str(i), platform="weibo", rank=i, title=f"Topic {i}")
            for i in range(1, 11)
        ]
        result = format_simple_list(topics, limit=5)
        lines = result.split("\n")
        assert len(lines) == 5


class TestPrintTopics:
    """Tests for print_topics function."""

    @patch("cli.formatters.console")
    def test_empty_topics(self, mock_console):
        """Test printing empty topic list."""
        print_topics([], "Test Platform")
        mock_console.print.assert_called()

    @patch("cli.formatters.console")
    def test_with_topics_rich(self, mock_console):
        """Test printing with Rich formatting."""
        topics = [
            HotTopic(id="1", platform="weibo", rank=1, title="Test Topic"),
        ]
        print_topics(topics, "Weibo", use_rich=True)
        assert mock_console.print.called

    def test_with_topics_simple(self, capsys):
        """Test printing without Rich formatting."""
        topics = [
            HotTopic(id="1", platform="weibo", rank=1, title="Test Topic"),
        ]
        print_topics(topics, "Weibo", use_rich=False)
        captured = capsys.readouterr()
        assert "Weibo" in captured.out
        assert "Test Topic" in captured.out


class TestPrintPlatforms:
    """Tests for print_platforms function."""

    @patch("cli.formatters.console")
    def test_empty_platforms(self, mock_console):
        """Test printing empty platforms dict."""
        print_platforms({})
        mock_console.print.assert_called()

    @patch("cli.formatters.console")
    def test_with_platforms(self, mock_console):
        """Test printing with platforms."""
        platforms = {
            "weibo": "Weibo",
            "zhihu": "Zhihu",
            "xiaohongshu": "Xiaohongshu",
        }
        print_platforms(platforms)
        mock_console.print.assert_called()


class TestPrintMessages:
    """Tests for print error/success/info functions."""

    @patch("cli.formatters.console")
    def test_print_error(self, mock_console):
        """Test print_error function."""
        print_error("Test error")
        mock_console.print.assert_called_once()
        args = mock_console.print.call_args[0][0]
        assert "Error" in args
        assert "Test error" in args

    @patch("cli.formatters.console")
    def test_print_success(self, mock_console):
        """Test print_success function."""
        print_success("Test success")
        mock_console.print.assert_called_once()
        args = mock_console.print.call_args[0][0]
        assert "Success" in args
        assert "Test success" in args

    @patch("cli.formatters.console")
    def test_print_info(self, mock_console):
        """Test print_info function."""
        print_info("Test info")
        mock_console.print.assert_called_once()
        args = mock_console.print.call_args[0][0]
        assert "Info" in args
        assert "Test info" in args
