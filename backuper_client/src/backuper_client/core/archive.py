from datetime import datetime
from pathlib import Path
import zipfile
from fnmatch import fnmatchcase


from backuper_client.core.config import UPLOAD_BACKUPS
from backuper_client.core.logger import logger
from backuper_client.core.schemas import BackupIgnore







class CreateArchive:
    def __init__(self, work_dir: Path, backup_ignore: BackupIgnore) -> None:
        self.work_dir = work_dir
        self.backup_ignore: BackupIgnore = backup_ignore

        self.FORBIDDEN_CHARS = ['\\', '/', ':', '*', '?', '"', '<', '>', '|']

    def should_include(self, file_path: Path):
        ignore_folders = [f.rstrip('/') for f in self.backup_ignore.ignore_folders]
        ignore_files = self.backup_ignore.ignore_files
        ignore_masks = self.backup_ignore.ignore_masks
        
        if any(folder in file_path.parts for folder in ignore_folders):
            return False
    
        if file_path.name in ignore_files:
            return False

        if any(fnmatchcase(file_path.name, mask) for mask in ignore_masks):
            return False 
        
        return True

    def transliterate(self, text):
        """Транслитерация русских букв в английские"""
        trans_dict = {
            'а': 'a', 'б': 'b', 'в': 'v', 'г': 'g', 'д': 'd', 'е': 'e', 'ё': 'yo',
            'ж': 'zh', 'з': 'z', 'и': 'i', 'й': 'y', 'к': 'k', 'л': 'l', 'м': 'm',
            'н': 'n', 'о': 'o', 'п': 'p', 'р': 'r', 'с': 's', 'т': 't', 'у': 'u',
            'ф': 'f', 'х': 'h', 'ц': 'ts', 'ч': 'ch', 'ш': 'sh', 'щ': 'sch',
            'ъ': '', 'ы': 'y', 'ь': '', 'э': 'e', 'ю': 'yu', 'я': 'ya',
            
            'А': 'A', 'Б': 'B', 'В': 'V', 'Г': 'G', 'Д': 'D', 'Е': 'E', 'Ё': 'Yo',
            'Ж': 'Zh', 'З': 'Z', 'И': 'I', 'Й': 'Y', 'К': 'K', 'Л': 'L', 'М': 'M',
            'Н': 'N', 'О': 'O', 'П': 'P', 'Р': 'R', 'С': 'S', 'Т': 'T', 'У': 'U',
            'Ф': 'F', 'Х': 'H', 'Ц': 'Ts', 'Ч': 'Ch', 'Ш': 'Sh', 'Щ': 'Sch',
            'Ъ': '', 'Ы': 'Y', 'Ь': '', 'Э': 'E', 'Ю': 'Yu', 'Я': 'Ya'
        }
        
        result = ''
        for char in text:
            result += trans_dict.get(char, char)  # type: ignore

        return result
    
    def _create_archive_name(self) -> str:
        current_date = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
        folder_name = self.transliterate(self.work_dir.name)
        archive_name = f'{folder_name}_{current_date}.zip'
        return archive_name
    

    def _has_forbidden_char(self, name: str) -> bool:        
        return any(ch in name for ch in self.FORBIDDEN_CHARS)
    
    def _normilize_filename(self, filename: str) -> str:
        filename = filename.strip()
        if self._has_forbidden_char(filename):
            for ch in self.FORBIDDEN_CHARS:
                filename = filename.replace(ch, '_')

        if not filename.lower().endswith('.zip'):
            filename += '.zip'
            
        return filename




    def create_monolite_archive(self, archive_name: str | None = None):
        """Создаёт ZIP-архив папки"""
        try:
            if archive_name:
                archive_name = self._normilize_filename(archive_name)
            else:
                archive_name = self._create_archive_name()

            current_date = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
            backup_path = UPLOAD_BACKUPS / f'backup_{current_date}'
            archive_path = backup_path / archive_name
            backup_path.mkdir(exist_ok=True)

            print(f"\n📦 Архивирование папки: {self.work_dir}")
            
            added_files = 0
            with zipfile.ZipFile(archive_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                for file_path in self.work_dir.rglob('*'):
                    if file_path.is_file():
                        if self.should_include(file_path):
                            arc_name = file_path.relative_to(self.work_dir)
                            zipf.write(file_path, arc_name)
                            added_files += 1
            
            print(f"✅ Архив создан: {archive_path.name}")
            print(f"📁 Добавлено файлов: {added_files}")
            print(f"💾 Размер архива: {archive_path.stat().st_size / (1024 * 1024):.2f} МБ")

            return [archive_path]
        except Exception as e:
            print(f'❌ Ошибка создания архива: {e}')
            logger.error(f'❌ Ошибка создания архива: {e}')
            return []



    def get_files_to_backup(self, base_dir: Path) -> list:
        try:
            files = [p for p in base_dir.rglob('*') if p.is_file() and self.should_include(p)]
            files.sort(key=lambda p: p.stat().st_size, reverse=True)
            print(f"📋 Найдено файлов: {len(files)}")
            return files
        except Exception as e:
            print(f'Ошибка при создании списка файлов: {e}')
            logger.error(f'Ошибка при создании списка файлов: {e}')
            return []

    def group_files(self, files: list, max_size: int=40) -> list:
        try:
            groups = []
            current_group = []
            current_size = 0
            for file_path in files:
                fsize = file_path.stat().st_size
                if fsize + current_size > max_size:
                    if current_group:
                        groups.append(current_group)
                    current_group = [file_path]
                    current_size = fsize
                else:
                    current_group.append(file_path)
                    current_size += fsize
            if current_group:
                groups.append(current_group)
            print(f"📦 Групп создано: {len(groups)}")
            return groups
        except Exception as e:
            print(f'Ошибка при создании групп файлов: {e}')
            logger.error(f'Ошибка при создании групп файлов: {e}')
            return []

    def create_archives(self, max_size: int) -> list[Path]:
        try:
            files = self.get_files_to_backup(self.work_dir)
            if not files:
                return []
            groups = self.group_files(files, max_size)
            archives = []
            current_date = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
            folder_name = self.transliterate(self.work_dir.name)
            MB = 1024 * 1024
            for i, group in enumerate(groups):
                name = f'PART_{i+1:02d}_{folder_name}_{current_date}.zip'
                backup_path = UPLOAD_BACKUPS / f'backup_{current_date}'
                path = backup_path / name
                backup_path.mkdir(exist_ok=True)

                with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as zf:
                    for f in group:
                        zf.write(f, f.relative_to(self.work_dir))
                size_mb = path.stat().st_size / MB
                print(f"✅ {name}: {size_mb:.2f} МБ, {len(group)} файлов")
                archives.append(path)
            return archives
        except Exception as e:
            print(f'Ошибка при создании архива: {e}')
            logger.error(f'Ошибка при создании архива: {e}')
        return []
