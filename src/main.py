from __future__ import annotations
from pathlib import Path
from datetime import datetime
import zipfile
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import shutil
import sys
import logging
from pydantic import BaseModel, Field, ConfigDict
import getpass
import time
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from enum import Enum
from uuid import UUID
import time
from rich.console import Console
from rich.panel import Panel
import getpass


# ====================================
# ОПРЕДЕЛЕНИЕ BASE_DIR
# ====================================
if getattr(sys, 'frozen', False):
    BASE_DIR = Path(sys.executable).resolve().parent
else:
    BASE_DIR = Path(__file__).resolve().parent

UPLOAD_BACKUPS = BASE_DIR / 'Upload_backups'
DOWNLOAD_BACKUPS = BASE_DIR / 'Download_backups'
UPLOAD_BACKUPS.mkdir(exist_ok=True)
DOWNLOAD_BACKUPS.mkdir(exist_ok=True)
LOGFILE = 'logfile.txt'

# BASE_URL = 'http://hybridbackuper.ru.xsph.ru/site.wsgi'
BASE_URL = 'http://localhost:8000'
REPORT_URL = f'{BASE_URL}/upload'
GET_LOG_URL = f'{BASE_URL}/sendlogs'
CHECK_READY_URL = f'{BASE_URL}/check-ready' 
UPLOAD_INIT_URL = f'{BASE_URL}/backuper/upload/init'
UPLAOD_FINISH_URL = f'{BASE_URL}/backuper/upload/finish'
GET_SESSIONS_URL = f'{BASE_URL}/backups/sessions' 
LOGIN_URL = f'{BASE_URL}/auth/login'

# API_KEY = 'n5LWAZgk2tWV2xsT4D0-7Oz7z3X8eSLRgeNIjVwsGVw'
API_KEY='123'
BOT_TOKEN = '6907400459:AAGbyh3-IKkCQ0tstA3kN1ii2Q5-G_uT1Uc'
MY_ID = 1337097423

logging.basicConfig(
    filename=LOGFILE,
    level=logging.INFO,
    format='[%(asctime)s] [%(levelname)s] %(message)s',
    encoding='utf-8'
)

# ====================================
# EXCEPTIONS
# ====================================

class ContinueMainLoop(Exception):
    pass



# ====================================
# EXCEPTIONS
# ====================================

# ====================================
# SCHEMAS
# ====================================
class UploadFiles(BaseModel):
    filename: str = Field(min_length=1)
    size: int = Field(ge=0)

class UploadInitData(BaseModel):
    session_name: str = Field(min_length=1)
    files: list[UploadFiles] 

class UserLogin(BaseModel):
    username: str
    password: str


class BackupStatus(str, Enum):
    PENDING = "pending"     # Запись создана, загрузка еще не началась
    UPLOADING = "uploading" # В процессе передачи
    COMPLETED = "completed" # Успешно 
    FAILED = "failed"       # Ошибка
    DELETED = "deleted"     # Удален пользователем
    EXPIRED = "expired"     # Срок хранения истек

class UploadFileResult(BaseModel):
    filename: str
    status: BackupStatus
    error_msg: str | None = None

class UploadFinishRequest(BaseModel):
    session_id: UUID | None
    files: list[UploadFileResult]

class BackupFileDTO(BaseModel):
    id: int
    filename: str
    size: int
    storage_path: str
    status: BackupStatus
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class SessionDTO(BaseModel):
    id: UUID
    session_name: str
    backups: list[BackupFileDTO]

    model_config = ConfigDict(from_attributes=True)

class SessionsData(BaseModel):
    sessions: list[SessionDTO]

    model_config = ConfigDict(from_attributes=True)

# ====================================
# SCHEMAS
# ====================================

console = Console()

# ====================================
# ФУНКЦИИ
# ====================================

class CreateArchive:
    def __init__(self) -> None:
        pass

    def should_include(self, file_path):
        ignore_folders = ['backups', '__pycache__', 'build', 'dist', '.git', 'Upload_backups', 'Download_backups']
        ignore_files = ['backuper.py', 'config.py', 'backuper.exe', 'backuper.spec']

        if any(folder in file_path.parts for folder in ignore_folders):
            return False

        if file_path.suffix in ignore_files or file_path.name in ignore_files:
            return False

        if file_path.name.startswith('.'):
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

    def create_monolite_archive(self):
        """Создаёт ZIP-архив папки"""
        try:
            current_date = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
            folder_name = self.transliterate(BASE_DIR.name)
            archive_name = f'{folder_name}_{current_date}.zip'
            backup_path = UPLOAD_BACKUPS / f'backup_{current_date}'
            archive_path = backup_path / archive_name
            backup_path.mkdir(exist_ok=True)

            print(f"\n📦 Архивирование папки: {BASE_DIR}")
            
            added_files = 0
            with zipfile.ZipFile(archive_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                for file_path in BASE_DIR.rglob('*'):
                    if file_path.is_file():
                        if self.should_include(file_path):
                            arc_name = file_path.relative_to(BASE_DIR)
                            zipf.write(file_path, arc_name)
                            added_files += 1
            
            print(f"✅ Архив создан: {archive_path.name}")
            print(f"📁 Добавлено файлов: {added_files}")
            print(f"💾 Размер архива: {archive_path.stat().st_size / (1024 * 1024):.2f} МБ")

            return [archive_path]
        except Exception as e:
            print(f'❌ Ошибка создания архива: {e}')
            logging.error(f'❌ Ошибка создания архива: {e}')



    def get_files_to_backup(self, base_dir: Path) -> list:
        try:
            files = [p for p in base_dir.rglob('*') if p.is_file() and self.should_include(p)]
            files.sort(key=lambda p: p.stat().st_size, reverse=True)
            print(f"📋 Найдено файлов: {len(files)}")
            return files
        except Exception as e:
            print(f'Ошибка при создании списка файлов: {e}')
            logging.error(f'Ошибка при создании списка файлов: {e}')
            return []

    def group_files(self, files: list, max_size: int=40) -> list:
        try:
            max_size =  max_size * 1024 * 1024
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
            logging.error(f'Ошибка при создании групп файлов: {e}')
            return []

    def create_archives(self) -> list[Path]:
        try:
            files = self.get_files_to_backup(BASE_DIR)
            if not files:
                return []
            groups = self.group_files(files)
            archives = []
            current_date = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
            folder_name = self.transliterate(BASE_DIR.name)
            MB = 1024 * 1024
            for i, group in enumerate(groups):
                name = f'PART_{i+1:02d}_{folder_name}_{current_date}.zip'
                backup_path = UPLOAD_BACKUPS / f'backup_{current_date}'
                path = backup_path / name
                backup_path.mkdir(exist_ok=True)

                with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as zf:
                    for f in group:
                        zf.write(f, f.relative_to(BASE_DIR))
                size_mb = path.stat().st_size / MB
                print(f"✅ {name}: {size_mb:.2f} МБ, {len(group)} файлов")
                archives.append(path)
            return archives
        except Exception as e:
            print(f'Ошибка при создании архива: {e}')
            logging.error(f'Ошибка при создании архива: {e}')
        return []





def remove_backups():
    remove_input = input("\nУдалить папку 'backups' и архивы? (y/n): ").strip().lower()
    if remove_input == 'y':
        try:
            if UPLOAD_BACKUPS.exists():
                shutil.rmtree(UPLOAD_BACKUPS)
                print('✅ Папка backups удалена.')
            print('✅ Очистка завершена.')
            UPLOAD_BACKUPS.mkdir(exist_ok=True)
        except Exception as e:
            print(f'❌ Ошибка очистки: {e}')


def send_to_telegram(archives: list[Path]):
    success_count = 0
    filenames = []
    for path in archives:
        filename = path.name
        try:
            with open(path, 'rb') as f:
                tg_url = f'https://api.telegram.org/bot{BOT_TOKEN}/sendDocument'
                response = requests.post(
                    tg_url,
                    data={'chat_id': MY_ID, 'caption': f'📦 Бэкап: {filename}'},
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


class BackupApiClient:
    def __init__(self):
        self.api_key = API_KEY
        self.session = self.create_http()

        self.access_token: str | None = None
        self.uploader: S3Upload | None = None
        self.downloader: S3Download | None = None

    def create_http(self):
        session = requests.Session()

        retry = Retry(
            total=3,
            backoff_factor=1,
            status_forcelist=[502, 503, 504],
            allowed_methods=["GET", "POST"],
        )

        adapter = HTTPAdapter(max_retries=retry)

        session.mount("http://", adapter)
        session.mount("https://", adapter)

        return session

    def create_upload_session(self, selected_files: list[Path]):
        self.uploader = S3Upload(selected_files, self)
        return self.uploader
    
    def create_download_session(self, urls: dict[str, str], session_id: UUID):
        self.downloader = S3Download(urls, session_id, self)
        return self.downloader
    
    


    def _headers(self) -> dict[str, str]:
        headers = {"X-API-Key": API_KEY,}
        if self.access_token:
            headers["Authorization"] = f'Bearer {self.access_token}'
        return headers
        
    def login_request(self, userdata: UserLogin) -> dict:
        headers = self._headers()
        json = {
            "username": userdata.username,
            "password": userdata.password,
        }
        request = self.session.post(
            LOGIN_URL,
            headers=headers,
            json=json,
            timeout=(2, 5)
        )
        
        data = request.json()
        if request.status_code == 200 and "access_token" in data:
            self.access_token = data["access_token"]
        
        response = {
            "status_code": request.status_code,
            "response": data
        }
        return response
    

    def get_upload_data(self, selected_files: list[Path]) -> UploadInitData:
        session_name = input_session_name()
        files_list = []
        for file in selected_files:
            if file.exists():
                file_data = {"filename": file.name, "size": file.stat().st_size}
                files_list.append(file_data)
        return UploadInitData(session_name=session_name, files=files_list)

    def upload_init(self, selected_files: list[Path]):
        '''
        Возвращает {"ok": True, "session_id": str ,"urls": upload_urls: dict[filename: url]}
        '''

        upload_data = self.get_upload_data(selected_files)
        headers = self._headers()
        json_data = upload_data.model_dump()

        try:
            response = self.session.post(
                UPLOAD_INIT_URL,
                headers=headers,
                json=json_data,
                timeout=(2, 5)
            )
            if response.status_code == 422:
                print(f"🔥 ОШИБКА ВАЛИДАЦИИ: {response.json()}")
            response.raise_for_status()
            return response.json()
            
        except requests.exceptions.RequestException as e:
            logging.error(f"Ошибка init запроса: {e}")
            return None


    
    def upload_finish(self, results: list[UploadFileResult], session_id):
        payload = UploadFinishRequest(session_id=session_id, files=results)
        json_payload = payload.model_dump(mode='json')
        headers = self._headers()
        try:
            response = self.session.post(UPLAOD_FINISH_URL, headers=headers, json=json_payload, timeout=60)
            return response.json()
        except Exception as e:
            print(f'Ошикба при отправке отчета: {e}')
            logging.error(f'Ошикба при отправке отчета: {e}')


    def get_sessions(self):
        try:
            response = self.session.get(
                url=GET_SESSIONS_URL,
                headers=self._headers(),
                params={"limit": 20, "offset": 0},
                timeout=(2, 5)
            )
            response.raise_for_status()

            data = response.json()
            sessions_data = SessionsData.model_validate(data)
            return sessions_data.sessions
        
        except requests.HTTPError as e:
            print(f"HTTP ошибка при загрузке сессий: {response.status_code} - {e}")
            logging.error(f"HTTP ошибка при загрузке сессий: {response.status_code} - {e}")
            return []
    
        except Exception as e:
            print(f'Ошибка при загрузке списка сессий: {e}')
            logging.error(f'Ошибка при загрузке списка сессий: {e}')
            return []


    def get_urls_to_download(self, session_id: UUID) -> dict[str, str]:
        '''
        :return: dict{"filename_1": "url_to_download", ...}
        '''
        try:
            GET_SESSION_DOWNLOAD = f'{BASE_URL}/backups/sessions/{session_id}/download'
            response = self.session.get(
                url=GET_SESSION_DOWNLOAD,
                headers=self._headers(),
                timeout=(2, 5)
            )
            response.raise_for_status()
            data = response.json()
            urls = data.get('urls', {})
            if not urls:
                logging.error(f"Нет ссылок для скачивания session_id={session_id}")
                return {}
            return urls
        
        except Exception as e:
            print(f'Ошибка при получении ссылок для скачивания: {e}')
            logging.error(f'Ошибка при получении ссылок для скачивания: {e}, session_id={session_id}')
            return {}

    def get_logs(self):
        try:
            response = self.session.post(
                GET_LOG_URL, 
                headers=self._headers(), 
                timeout=(2, 5)
            )
            if response.status_code == 200:
                print(f"✅ Сервер OK: {response.text}")
            else:
                print(f"⚠️ Сервер {response.status_code}: {response.text}")
                print(f"🔍 Сервер headers: {response.headers}")
                logging.error(f'⚠️ Сервер {response.status_code}: {response.text},\n🔍 Сервер headers: {response.headers} ')
        except Exception as e:
            print(f"❌ Отчёт: {e}")
            logging.error(f'❌ Ошибка при получении логов - {self.get_logs.__name__}\n {e}')



    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.session.close()





class S3Download:
    """
    Класс для работы со скачиванием из S3
    """
    def __init__(self, urls: dict[str, str], session_id: UUID, server_client: BackupApiClient):
        self.server_client = server_client
        self.urls = urls
        self.session_id = session_id
        self.save_dir = DOWNLOAD_BACKUPS / str(session_id)
        self.save_dir.mkdir(exist_ok=True)


    def download_from_urls(self):
        logging.info(f'-------------------НАЧАЛО СКАЧИВАНИЯ {self.session_id}----------------------')
        for filename, url in self.urls.items():
            try:
                self._download_one(filename, url)
            except Exception as e:
                print(f'❌ Ошибка при скачивании {filename}: {e}')
                logging.error(f'❌ Ошибка при скачивании {filename}: {e}')

        logging.info(f'-------------------КОНЕЦ СКАЧИВАНИЯ {self.session_id}----------------------')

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
        logging.info(f"Файл {filename} скачан в {file_path}")










class S3Upload:
    """
    Класс для работы с загрузкой в S3
    """
    def __init__(self, selected_files: list[Path], server_client: BackupApiClient):
        self.selected_files = selected_files
        self.server_client = server_client
        
        self.session_id: str | None = None
        self.urls: dict[str, str] = {}
        self.results: list[UploadFileResult] = []

    def initialize(self):
        init_response = self.server_client.upload_init(self.selected_files)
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
        logging.info(f'-------------------НАЧАЛО СЕССИИ {self.session_id}----------------------')
        files_map = {p.name: p for p in self.selected_files}
        for filename, url in self.urls.items():
            try:
                file_path = files_map[filename]
                if not file_path:
                    print(f"Не найден путь к файлу {file_path}")
                    logging.error(f"Не найден путь к файлу {file_path}")
                    continue

                with open(file_path, 'rb') as f:
                    request = requests.put(url, data=f, timeout=60)
                
                if request.status_code == 200:
                    print(f'✅ Файл {filename} загружен')
                    self.results.append(UploadFileResult(filename=filename, status=BackupStatus.COMPLETED))
                    logging.info(f'Файл {filename} загружен')

                else:
                    print(f"❌ Файл {filename} не загружен: {request.status_code}")
                    self.results.append(UploadFileResult(filename=filename, status=BackupStatus.FAILED, error_msg=f's3_code: {request.status_code}'))
                    logging.error(f"❌ Файл {filename} не загружен: {request.status_code}")

            except Exception as e:
                msg = f"Исключение: {e}"
                print(f"❌ Ошибка при загрузке {filename}: {e}")
                self.results.append(UploadFileResult(filename=filename, status=BackupStatus.FAILED, error_msg=msg))
                logging.error(f"❌ Ошибка {filename}: {msg}")


    def finalize(self):
        finish_response = self.server_client.upload_finish(self.results, self.session_id)
        logging.info(f"Ответ сервера: {finish_response}")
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
            





def autorization(server_client: BackupApiClient):
    while True:
        console.clear() 
        console.print(Panel("[bold cyan]Авторизация[/bold cyan]", title="🔐 Вход в систему", width=40))
        
        username = console.input("[bold green]👤 Введите Логин: [/bold green]")
        password = getpass.getpass("🔑 Введите Пароль: ")
        
        with console.status("[bold yellow]🔄 Проверка данных...[/bold yellow]", spinner="dots"):
            user_data = UserLogin(username=username, password=password)
            response = server_client.login_request(user_data)
        
        if response["status_code"] == 200:
            console.print("[bold green]✅ Успешный вход! Загрузка системы...[/bold green]")
            time.sleep(1)
            token = response["response"]["access_token"]
            return token 
        else:
            console.print("[bold red]❌ Неверный логин или пароль![/bold red]")
            retry = console.input("[yellow]Попробовать снова? (y/n): [/yellow]")
            if retry.lower() != 'y':
                console.print("[bold red]⛔ Выход из программы.[/bold red]")
                exit() 
            
            console.print("🔄 Перезапуск формы входа...")
            time.sleep(1)





def download_flow(server_client: BackupApiClient):
    sessions: list[SessionDTO] = server_client.get_sessions()
    if not sessions:
        raise ContinueMainLoop('Не найдено успешно завершенных сессий.')
            
    print_sessions(sessions)
    session_id = select_session(sessions)
    if not session_id:
        raise ContinueMainLoop("Выбрана неправильная сессия.")

    urls = server_client.get_urls_to_download(session_id)
    if not urls:
        raise ContinueMainLoop("Нет ссылок для скачивания.")
    
    return urls, session_id

def print_sessions(sessions: list[SessionDTO]):
    table = Table(title="Ваши сессии")
    table.add_column("№", justify='right')
    table.add_column("Название", justify='right')
    table.add_column("Файлов", justify='right')
    table.add_column("Создан", justify='left')

    for i, session in enumerate(sessions, start=1):
        files_count = len(session.backups)

        if files_count == 0:
                last_dt_str = '-'
        else:
            last_dt = session.backups[-1].created_at
            last_dt_str = last_dt.strftime("%Y-%m-%d %H:%M")
            
        table.add_row(str(i), session.session_name, str(files_count), last_dt_str)
            
    console.print(table)

def select_session(sessions: list[SessionDTO]) -> UUID | None:
    n = len(sessions)

    while True:
        raw = console.input(f"Введите номер сессии (1-{n}), 0 - отмена ").strip()

        if raw == "0":
            return
        
        if not raw.isdigit():
            print("Введите число.")
            continue

        idx = int(raw)
        if not (1 <= idx <= n):
            print("Выбрана недопустимая сессия.")

        session_id = sessions[idx-1].id
        return session_id

def input_session_name() -> str:
    while True:
        raw = console.input(f'Введите название для бэкапа: ')
        
        if raw == "":
            print("Имя не может быть пустым.")
            continue

        if len(raw) > 12:
            print("Сликшом длинное название (максимум 12)")
            continue

        return raw
        

def main_loop():
    server_client = BackupApiClient()
    autorization(server_client)
    while True:
        print("\n--- Выберите действие ---")
        print("[m] - Монолитный архив")
        print("[s] - Раздельные архивы")
        print("[d] - Просмотр и выбор сессии для скачивания")
        print("[l] - Получить логи")
        print("[r] - Очистка backups/")
        print("[q] - Выход")
        
        mode = input("Ваш выбор: ").strip().lower()

        if mode == 'm':
            print(">>> Запуск создания монолитного архива...")
            arcive_tool = CreateArchive()
            archives = arcive_tool.create_monolite_archive()
            if archives:
                upload_session = server_client.create_upload_session(archives)
                upload_session.run_full_backup()
                send_to_telegram(archives) 

        elif mode == 's':
            print(">>> Запуск создания архивов...")
            arcive_tool = CreateArchive()
            archives = arcive_tool.create_archives()
            if archives:
                upload_session = server_client.create_upload_session(archives)
                upload_session.run_full_backup()
                send_to_telegram(archives)

        elif mode == 'd':
            print(">>> Загрузка сессий...")
            try:
                urls, session_id = download_flow(server_client)
            except ContinueMainLoop as e:
                print(e)
                continue

            downloader = server_client.create_download_session(urls, session_id)
            downloader.download_from_urls()
            

            



        elif mode == 'l':
            print(">>> Загрузка логов...")
            server_client.get_logs()

        elif mode == 'r':
            print(">>> Очистка backups/...")
            remove_backups()

        elif mode == 'q':
            print("Выход из программы.")
            sys.exit(0) 

        else:
            print("Ошибка: Неверная команда. Попробуйте снова.")

                        



# =========================================================================
if __name__ == "__main__":
    main_loop()
















