from pathlib import Path

# from src.core.archive import CreateArchive
# from src.core.schemas import BackupIgnore


import sys

print(sys.path)









def test_transliterate():
    ignore = BackupIgnore(ignore_files=[], ignore_folders=[], ignore_masks=[])
    archive_tool = CreateArchive(work_dir=Path("any"), backup_ignore=ignore)

    assert archive_tool.transliterate("ёж") == "yozh"
    assert archive_tool.transliterate("Вова") == "Vova"






