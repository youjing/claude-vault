from utils.path_helper import get_backup_items, BackupItem

def test_get_backup_items_returns_list():
    items = get_backup_items()
    assert isinstance(items, list)
    assert all(isinstance(i, BackupItem) for i in items)

def test_backup_item_has_required_fields():
    items = get_backup_items()
    for item in items:
        assert hasattr(item, 'name')
        assert hasattr(item, 'source_path')
        assert hasattr(item, 'archive_path')
