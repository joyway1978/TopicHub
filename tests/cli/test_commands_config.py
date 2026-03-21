"""Tests for CLI config command."""

import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock
from click.testing import CliRunner

from cli.main import cli


class TestConfigInitCommand:
    """Tests for config init command."""

    def test_init_local_config(self, tmp_path):
        """Test initializing local config file."""
        with patch("pathlib.Path.cwd") as mock_cwd:
            mock_cwd.return_value = tmp_path

            runner = CliRunner()
            result = runner.invoke(cli, ["config", "init"])

            assert result.exit_code == 0
            assert "Created config file" in result.output

            config_file = tmp_path / "topic-hub.yaml"
            assert config_file.exists()
            content = config_file.read_text()
            assert "Topic Hub Configuration" in content
            assert "database:" in content

    def test_init_global_config(self, tmp_path):
        """Test initializing global config file."""
        with patch("cli.commands.config.DEFAULT_CONFIG_DIR", tmp_path / ".config" / "topic-hub"):
            with patch("cli.commands.config.DEFAULT_CONFIG_FILE", tmp_path / ".config" / "topic-hub" / "config.yaml"):
                runner = CliRunner()
                result = runner.invoke(cli, ["config", "init", "--global"])

                assert result.exit_code == 0
                assert "Created config file" in result.output

                config_file = tmp_path / ".config" / "topic-hub" / "config.yaml"
                assert config_file.exists()

    def test_init_existing_config(self, tmp_path):
        """Test initializing when config already exists."""
        config_file = tmp_path / "topic-hub.yaml"
        config_file.write_text("existing config")

        with patch("pathlib.Path.cwd") as mock_cwd:
            mock_cwd.return_value = tmp_path

            runner = CliRunner()
            result = runner.invoke(cli, ["config", "init"])

            assert result.exit_code == 0
            assert "already exists" in result.output


class TestConfigShowCommand:
    """Tests for config show command."""

    def test_show_local_config(self, tmp_path):
        """Test showing local config file."""
        config_file = tmp_path / "topic-hub.yaml"
        config_file.write_text("test: config")

        with patch("pathlib.Path.cwd") as mock_cwd:
            mock_cwd.return_value = tmp_path

            runner = CliRunner()
            result = runner.invoke(cli, ["config", "show"])

            assert result.exit_code == 0
            assert "test: config" in result.output
            assert "local" in result.output

    def test_show_global_config(self, tmp_path):
        """Test showing global config file."""
        config_dir = tmp_path / ".config" / "topic-hub"
        config_dir.mkdir(parents=True)
        config_file = config_dir / "config.yaml"
        config_file.write_text("global: config")

        with patch("cli.commands.config.DEFAULT_CONFIG_FILE", config_file):
            runner = CliRunner()
            result = runner.invoke(cli, ["config", "show"])

            assert result.exit_code == 0
            assert "global: config" in result.output

    def test_show_no_config(self, tmp_path):
        """Test showing when no config exists."""
        with patch("pathlib.Path.cwd") as mock_cwd:
            mock_cwd.return_value = tmp_path

            with patch("cli.commands.config.DEFAULT_CONFIG_FILE", tmp_path / "nonexistent.yaml"):
                runner = CliRunner()
                result = runner.invoke(cli, ["config", "show"])

                assert result.exit_code == 0
                assert "No configuration file found" in result.output


class TestConfigGetCommand:
    """Tests for config get command."""

    def test_get_not_implemented(self):
        """Test that get command shows not implemented message."""
        runner = CliRunner()
        result = runner.invoke(cli, ["config", "get", "some.key"])

        assert result.exit_code == 0
        assert "Not implemented yet" in result.output


class TestConfigSetCommand:
    """Tests for config set command."""

    def test_set_not_implemented(self):
        """Test that set command shows not implemented message."""
        runner = CliRunner()
        result = runner.invoke(cli, ["config", "set", "some.key", "value"])

        assert result.exit_code == 0
        assert "Not implemented yet" in result.output
