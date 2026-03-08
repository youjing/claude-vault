import tempfile
import json
from pathlib import Path
import pytest

from core.restore import (
    parse_backup_metadata,
    get_restore_items,
    restore_item,
    RestoreItem
)


def test_parse_metadata():
    """Test parsing backup metadata.json"""
    with tempfile.TemporaryDirectory() as tmpdir:
        # Create test metadata
        meta_path = Path(tmpdir) / "metadata.json"
        meta_path.write_text('{"version": "1.0", "items": {"settings": true}}')

        metadata = parse_backup_metadata(Path(tmpdir))

        assert metadata["version"] == "1.0"
        assert metadata["items"]["settings"] == True


def test_parse_metadata_missing_file():
    """Test parsing metadata when file is missing"""
    with tempfile.TemporaryDirectory() as tmpdir:
        with pytest.raises(ValueError, match="Invalid backup: metadata.json not found"):
            parse_backup_metadata(Path(tmpdir))


def test_get_restore_items_with_current_settings():
    """Test getting restore items when current settings exist"""
    with tempfile.TemporaryDirectory() as tmpdir:
        archive_dir = Path(tmpdir) / "archive"
        archive_dir.mkdir()

        # Create backup settings
        backup_settings_dir = archive_dir / "settings"
        backup_settings_dir.mkdir()
        backup_settings = backup_settings_dir / "settings.json"
        backup_settings.write_text('{"model": "claude-3-5-sonnet-20241022"}')

        # Create current settings
        claude_dir = Path(tmpdir) / "claude"
        claude_dir.mkdir()
        current_settings = claude_dir / "settings.json"
        current_settings.write_text('{"model": "claude-opus-4-5-20251101"}')

        items = get_restore_items(archive_dir, claude_dir)

        # Should return both settings and plugins items
        assert len(items) == 2

        # Find settings item
        settings_item = next(i for i in items if i.name == "settings")
        assert settings_item.description == "基础配置文件"
        assert settings_item.has_current == True
        assert "claude-opus-4-5-20251101" in settings_item.current_value
        assert "claude-3-5-sonnet-20241022" in settings_item.backup_value

        # Check plugins item exists
        plugins_item = next(i for i in items if i.name == "plugins")
        assert plugins_item.description == "插件系统"


def test_get_restore_items_no_current_settings():
    """Test getting restore items when current settings don't exist"""
    with tempfile.TemporaryDirectory() as tmpdir:
        archive_dir = Path(tmpdir) / "archive"
        archive_dir.mkdir()

        # Create backup settings
        backup_settings_dir = archive_dir / "settings"
        backup_settings_dir.mkdir()
        backup_settings = backup_settings_dir / "settings.json"
        backup_settings.write_text('{"model": "claude-3-5-sonnet-20241022"}')

        # Create empty claude dir
        claude_dir = Path(tmpdir) / "claude"
        claude_dir.mkdir()

        items = get_restore_items(archive_dir, claude_dir)

        # Should return both settings and plugins items
        assert len(items) == 2

        # Find settings item
        settings_item = next(i for i in items if i.name == "settings")
        assert settings_item.has_current == False
        assert settings_item.current_value == "model=unknown"


def test_restore_item_settings():
    """Test restoring settings item"""
    with tempfile.TemporaryDirectory() as tmpdir:
        archive_dir = Path(tmpdir) / "archive"
        archive_dir.mkdir()

        # Create backup settings
        backup_settings_dir = archive_dir / "settings"
        backup_settings_dir.mkdir()
        backup_settings = backup_settings_dir / "settings.json"
        backup_settings.write_text('{"model": "claude-3-5-sonnet-20241022"}')

        # Create claude dir
        claude_dir = Path(tmpdir) / "claude"
        claude_dir.mkdir()

        item = RestoreItem(
            name="settings",
            description="基础配置文件",
            has_current=False,
            current_value="model=unknown",
            backup_value="model=claude-3-5-sonnet-20241022"
        )

        result = restore_item(item, archive_dir, claude_dir)

        assert result == True

        restored_settings = claude_dir / "settings.json"
        assert restored_settings.exists()

        with open(restored_settings) as f:
            content = json.load(f)
            assert content["model"] == "claude-3-5-sonnet-20241022"


def test_restore_item_unknown():
    """Test restoring an unknown item"""
    with tempfile.TemporaryDirectory() as tmpdir:
        archive_dir = Path(tmpdir) / "archive"
        archive_dir.mkdir()
        claude_dir = Path(tmpdir) / "claude"
        claude_dir.mkdir()

        item = RestoreItem(
            name="unknown",
            description="Unknown item",
            has_current=False,
            current_value="",
            backup_value=""
        )

        result = restore_item(item, archive_dir, claude_dir)

        assert result == False


def test_restore_item_plugins():
    """Test restoring plugins item"""
    with tempfile.TemporaryDirectory() as tmpdir:
        archive_dir = Path(tmpdir) / "archive"
        archive_dir.mkdir()

        # Create backup plugins
        backup_plugins_dir = archive_dir / "plugins"
        backup_plugins_dir.mkdir()
        test_plugin = backup_plugins_dir / "test-plugin"
        test_plugin.mkdir()
        (test_plugin / "config.json").write_text('{"name": "test"}')

        # Create claude dir
        claude_dir = Path(tmpdir) / "claude"
        claude_dir.mkdir()

        item = RestoreItem(
            name="plugins",
            description="插件系统",
            has_current=False,
            current_value="0 plugins",
            backup_value="1 plugins"
        )

        result = restore_item(item, archive_dir, claude_dir)

        assert result == True

        restored_plugins = claude_dir / "plugins"
        assert restored_plugins.exists()
        assert (restored_plugins / "test-plugin" / "config.json").exists()
