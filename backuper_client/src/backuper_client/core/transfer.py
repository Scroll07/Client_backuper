from pathlib import Path
from uuid import UUID
from typing import TYPE_CHECKING
import requests

from backuper_client.core.schemas import BackupStatus, UploadFileResult, SessionDTO
from backuper_client.core.logger import logger
from backuper_client.core.config import DOWNLOAD_BACKUPS

if TYPE_CHECKING:
    from backuper_client.core.api import BackupApiClient


def send_to_telegram(archives: list[Path], telegram_id: int, bot_token: str):
    success_count = 0
    filenames = []
    for path in archives:
        filename = path.name
        try:
            with open(path, 'rb') as f:
                tg_url = f'https://api.telegram.org/bot{bot_token}/sendDocument'
                response = requests.post(
                    tg_url,
                    data={'chat_id': telegram_id, 'caption': f'📦 Бэкап: {filename}'},
                    files={'document': f}, timeout=300
                )
                result = response.json()
            if result.get('ok'):
                print(f"✅ {filename} доставлен в TG!")
                success_count += 1
                filenames.append(filename)
            else:
                print(f"❌ TG для {filename}: {result}")
        except Exception as e:
            print(f"❌ Отправка {filename}: {e}")

    if success_count == 0:
        print("❌ Ни один файл не отправлен!")
        return





class S3Download:
    """
    Класс для работы со скачиванием из S3
    """
    def __init__(self, urls: dict[str, str], server_client: "BackupApiClient", session: SessionDTO):
        self.server_client = server_client
        self.urls = urls
        self.session_id = session.id
        self.save_dir = DOWNLOAD_BACKUPS / session.session_name
        self.save_dir.mkdir(exist_ok=True)


    def download_from_urls(self):
        logger.info(f'-------------------НАЧАЛО СКАЧИВАНИЯ {self.session_id}----------------------')
        for filename, url in self.urls.items():
            try:
                self._download_one(filename, url)
            except Exception as e:
                print(f'❌ Ошибка при скачивании {filename}: {e}')
                logger.error(f'❌ Ошибка при скачивании {filename}: {e}')

        logger.info(f'-------------------КОНЕЦ СКАЧИВАНИЯ {self.session_id}----------------------')

    def _download_one(self, filename: str, url: str):
        chunk_size = 1024 * 8
        file_path = self.save_dir / filename
        tmp_file_path = file_path.with_suffix(file_path.suffix + '.part')

        resume_from = tmp_file_path.stat().st_size if tmp_file_path.exists() else 0

        mode = 'wb'
        headers = {}

        if resume_from > 0:
            mode = 'ab'
            headers["Range"] = f'bytes={resume_from}-'

        response = self.server_client.session.get(url, headers=headers, stream=True, timeout=(3, 60))

        with open(tmp_file_path, mode) as f:
            for chunk in response.iter_content(chunk_size=chunk_size):
                if not chunk:
                    continue
                f.write(chunk)

        tmp_file_path.replace(file_path)
        print(f"✅ Файл {filename} скачан в {file_path}")
        logger.info(f"Файл {filename} скачан в {file_path}")










class S3Upload:
    """
    Класс для работы с загрузкой в S3
    """
    def __init__(self, selected_files: list[Path], session_name: str, server_client: "BackupApiClient"):
        self.selected_files = selected_files
        self.server_client = server_client
        self.session_name: str = session_name
        
        self.session_id: str | None = None
        self.urls: dict[str, str] = {}
        self.results: list[UploadFileResult] = []

    def initialize(self):
        init_response = self.server_client.upload_init(self.selected_files, self.session_name)
        if not init_response:
            print("Нет ответа от сервера.")
            return False
        
        if "session_id" not in init_response or "urls" not in init_response:
             print("Некорректный ответ сервера: нет session_id или urls")
             return False
        
        self.session_id = init_response["session_id"]
        self.urls = init_response["urls"]
        return True

    def upload_files(self):
        logger.info(f'-------------------НАЧАЛО СЕССИИ {self.session_id}----------------------')
        files_map = {p.name: p for p in self.selected_files}
        for filename, url in self.urls.items():
            try:
                file_path = files_map[filename]
                if not file_path:
                    print(f"Не найден путь к файлу {file_path}")
                    logger.error(f"Не найден путь к файлу {file_path}")
                    continue

                with open(file_path, 'rb') as f:
                    request = requests.put(url, data=f, timeout=60)
                
                if request.status_code == 200:
                    print(f'✅ Файл {filename} загружен')
                    self.results.append(UploadFileResult(filename=filename, status=BackupStatus.COMPLETED))
                    logger.info(f'Файл {filename} загружен')

                else:
                    print(f"❌ Файл {filename} не загружен: {request.status_code}")
                    self.results.append(UploadFileResult(filename=filename, status=BackupStatus.FAILED, error_msg=f's3_code: {request.status_code}'))
                    logger.error(f"❌ Файл {filename} не загружен: {request.status_code}")

            except Exception as e:
                msg = f"Исключение: {e}"
                print(f"❌ Ошибка при загрузке {filename}: {e}")
                self.results.append(UploadFileResult(filename=filename, status=BackupStatus.FAILED, error_msg=msg))
                logger.error(f"❌ Ошибка {filename}: {msg}")


    def finalize(self):
        finish_response = self.server_client.upload_finish(self.results, self.session_id)
        logger.info(f"Ответ сервера: {finish_response}")
        return finish_response

    def run_full_backup(self):
        if not self.initialize():
            print('Ошибка при инициализации.')
            return
        print("--- Start Upload S3 ---")
        self.upload_files()        
        print("--- Start Finish Report ---")
        finish_response = self.finalize()
        print(f"Ответ сервера: {finish_response}")
            



