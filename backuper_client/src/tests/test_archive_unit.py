from pathlib import Path

from src.core.archive import CreateArchive
from src.core.schemas import BackupIgnore





def make_arch(work_dir: Path, *, folders=[], files=[], masks=[]):
    ignore = BackupIgnore(ignore_files=list(files), ignore_folders=list(folders), ignore_masks=list(masks))
    return CreateArchive(work_dir=work_dir, backup_ignore=ignore)



def test_transliterate():
    archive_tool = make_arch(work_dir=Path("any"))

    assert archive_tool.transliterate("ёж") == "yozh"
    assert archive_tool.transliterate("Вова") == "Vova"


def test_should_include_folders():
    archive_tool = make_arch(work_dir=Path("any"), folders=("__pycache__",))
    assert archive_tool.should_include(Path("Dir/__pycache__/names")) is False



def test_should_include_files():
    archive_tool = make_arch(work_dir=Path("any"), files=("log.txt", "file.log"))
    assert archive_tool.should_include(Path("logs/log.txt")) is False
    assert archive_tool.should_include(Path("my_project/file.log")) is False
    assert archive_tool.should_include(Path("files/logs/log")) is True

def test_should_include_masks():
    archive_tool = make_arch(work_dir=Path("any"), masks=("*.log", "??-??.txt"))
    assert archive_tool.should_include(Path("logs/today.log")) is False
    assert archive_tool.should_include(Path("files/16-52.txt")) is False
    assert archive_tool.should_include(Path("logs/log.txt")) is True





