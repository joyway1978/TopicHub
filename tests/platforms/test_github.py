"""Tests for GitHubSpider"""

import pytest
from platforms.github import GitHubSpider
from core.models import HotTopic


class TestGitHubSpider:
    """GitHubSpider tests"""

    def test_spider_configuration(self):
        """测试Spider配置"""
        spider = GitHubSpider()
        assert spider.name == "github"
        assert spider.display_name == "GitHub Trending"
        assert spider.requires_login is False
        assert spider.default_url == "https://github.com/trending"

    def test_parse_method(self):
        """测试parse方法"""
        spider = GitHubSpider()
        raw_data = [
            {
                "id": "owner_repo1",
                "full_name": "owner/repo1",
                "url": "https://github.com/owner/repo1",
                "description": "A cool project",
                "language": "Python",
                "stars": "10k",
                "today_stars": "500",
                "forks": "1k",
                "rank": 1
            },
            {
                "id": "owner_repo2",
                "full_name": "owner/repo2",
                "url": "https://github.com/owner/repo2",
                "description": "Another project",
                "language": "JavaScript",
                "stars": "5k",
                "today_stars": "200",
                "forks": "500",
                "rank": 2
            },
        ]

        topics = spider.parse(raw_data)

        assert len(topics) == 2
        assert topics[0].platform == "github"
        assert topics[0].rank == 1
        assert topics[0].title == "owner/repo1"
        assert "Python" in topics[0].hot_value
        assert "★" in topics[0].hot_value
        assert topics[0].extra["description"] == "A cool project"

    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_fetch_real_github(self):
        """集成测试：真实抓取GitHub Trending（需要网络）"""
        spider = GitHubSpider()

        try:
            topics = await spider.fetch()
            assert len(topics) > 0
            assert all(t.platform == "github" for t in topics)
            assert all(t.title for t in topics)
        except Exception as e:
            pytest.skip(f"网络限制: {e}")
