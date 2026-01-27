from pathlib import Path
from datetime import datetime
import zipfile
import requests
import shutil
import sys
import logging
from pydantic import BaseModel, Field
import getpass
import time
from rich.console import Console
from rich.panel import Panel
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

BACKUPS = BASE_DIR / 'backups'
BACKUPS.mkdir(exist_ok=True)
LOGFILE = 'logfile.txt'
REPORT_URL = 'http://hybridbackuper.ru.xsph.ru/site.wsgi/upload'
GET_LOG_URL = 'http://hybridbackuper.ru.xsph.ru/site.wsgi/sendlogs'
CHECK_READY_URL = 'http://hybridbackuper.ru.xsph.ru/site.wsgi/check-ready' 
UPLOAD_INIT_URL = 'http://hybridbackuper.ru.xsph.ru/site.wsgi/upload/init'
UPLAOD_FINISH_URL = 'http://hybridbackuper.ru.xsph.ru/site.wsgi/upload/finish'
LOGIN_URL = "http://hybridbackuper.ru.xsph.ru/site.wsgi/auth/login"
API_KEY = 'n5LWAZgk2tWV2xsT4D0-7Oz7z3X8eSLRgeNIjVwsGVw'
BOT_TOKEN = '6907400459:AAGbyh3-IKkCQ0tstA3kN1ii2Q5-G_uT1Uc'
MY_ID = 1337097423


logging.basicConfig(
    filename=LOGFILE,
    level=logging.INFO,
    format='[%(asctime)s] [%(levelname)s] %(message)s',
    encoding='utf-8'
)
# UPLOAD_INIT_URL = "http://localhost:8000/backuper/upload/init"
# UPLAOD_FINISH_URL = "http://localhost:8000/backuper/upload/finish" 
# LOGIN_URL = "http://localhost:8000/auth/login"
# API_KEY = '123'

# ====================================
# SCHEMAS
# ====================================
class UploadFiles(BaseModel):
    filename: str = Field(min_length=1)
    size: int = Field(ge=0)

class UploadInitData(BaseModel):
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

# ====================================
# SCHEMAS
# ====================================

# ====================================
# ФУНКЦИИ
# ====================================
def should_include(file_path):
    ignore_folders = ['backups', '__pycache__', 'build', 'dist', '.git']
    ignore_files = ['backuper.py', 'config.py', 'backuper.exe', 'backuper.spec']

    if any(folder in file_path.parts for folder in ignore_folders):
        return False

    if file_path.suffix in ignore_files or file_path.name in ignore_files:
        return False

    if file_path.name.startswith('.'):
        return False
    
    return True

def transliterate(text):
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

def create_monolite_archive():
    """Создаёт ZIP-архив папки"""
    try:
        current_date = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
        folder_name = transliterate(BASE_DIR.name)
        archive_name = f'{folder_name}_{current_date}.zip'
        backup_path = BACKUPS / f'backup_{current_date}'
        archive_path = backup_path / archive_name
        backup_path.mkdir(exist_ok=True)

        print(f"\n📦 Архивирование папки: {BASE_DIR}")
        
        added_files = 0
        with zipfile.ZipFile(archive_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for file_path in BASE_DIR.rglob('*'):
                if file_path.is_file():
                    if should_include(file_path):
                        arc_name = file_path.relative_to(BASE_DIR)
                        zipf.write(file_path, arc_name)
                        added_files += 1
        
        print(f"✅ Архив создан: {archive_path.name}")
        print(f"📁 Добавлено файлов: {added_files}")
        print(f"💾 Размер архива: {archive_path.stat().st_size / (1024 * 1024):.2f} МБ")

        return [archive_path]
    except Exception as e:
        print(f'❌ Ошибка создания архива: {e}')
        logging.error(f'❌ Ошибка создания архива: {e}, funcname= {create_monolite_archive.__name__}')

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
    
    print("📝 Отправка отчёта...")
    try:
        headers = {'X-API-Key': API_KEY}
        response = requests.post(
            REPORT_URL, 
            json={'filenames': filenames},
            headers=headers, 
            timeout=10
        )
        if response.status_code == 200:
            print(f"✅ Сервер OK: {response.text}")
        else:
            print(f"⚠️ Сервер {response.status_code}: {response.text}")
            print(f"🔍 Сервер headers: {response.headers}")
            logging.error(f'⚠️ Сервер {response.status_code}: {response.text},\n🔍 Сервер headers: {response.headers} ')
    except Exception as e:
        print(f"❌ Отчёт: {e}")
        logging.error(f'❌ Ошибка при отправке файлов - {send_to_telegram.__name__}\n {e}')


def get_logs():
    try:
        headers = {'X-API-Key': API_KEY}
        response = requests.post(
            GET_LOG_URL, 
            headers=headers, 
            timeout=10
        )
        if response.status_code == 200:
            print(f"✅ Сервер OK: {response.text}")
        else:
            print(f"⚠️ Сервер {response.status_code}: {response.text}")
            print(f"🔍 Сервер headers: {response.headers}")
            logging.error(f'⚠️ Сервер {response.status_code}: {response.text},\n🔍 Сервер headers: {response.headers} ')
    except Exception as e:
        print(f"❌ Отчёт: {e}")
        logging.error(f'❌ Ошибка при получении логов - {get_logs.__name__}\n {e}')

def get_files_to_backup(base_dir: Path) -> list:
    try:
        files = [p for p in base_dir.rglob('*') if p.is_file() and should_include(p)]
        files.sort(key=lambda p: p.stat().st_size, reverse=True)
        print(f"📋 Найдено файлов: {len(files)}")
        return files
    except Exception as e:
        print(f'Ошибка при создании списка файлов: {e}')
        logging.error(f'Ошибка при создании списка файлов: {e}, funcname= {get_files_to_backup.__name__}')
        return []




def group_files(files: list, max_size: int=40) -> list:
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
        logging.error(f'Ошибка при создании групп файлов: {e}, funcname= {group_files.__name__}')
        return []

def create_archives() -> list[Path]:
    try:
        files = get_files_to_backup(BASE_DIR)
        if not files:
            return []
        groups = group_files(files)
        archives = []
        current_date = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
        folder_name = transliterate(BASE_DIR.name)
        MB = 1024 * 1024
        for i, group in enumerate(groups):
            name = f'PART_{i+1:02d}_{folder_name}_{current_date}.zip'
            backup_path = BACKUPS / f'backup_{current_date}'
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
        logging.error(f'Ошибка при создании архива: {e}, funcname= {create_archives.__name__}')
        return []

def check_ready_to_backup() -> bool:
    try:
        response = requests.get(
            url=CHECK_READY_URL,
            headers={'x-api-key': API_KEY}, 
            timeout=10
        )

        return response.status_code == 200
    except requests.RequestException as e:
        logging.error(f"Ошибка проверки готовности: {e}")
        return False


def startup():
    logging.info("Проверка готовности к бэкапу...")
    ready = check_ready_to_backup()
    if not ready:
        logging.info("Превышен лимит")
        sys.exit(1)  

def remove_backups():
    remove_input = input("\nУдалить папку 'backups' и архивы? (y/n): ").strip().lower()
    if remove_input == 'y':
        try:
            if BACKUPS.exists():
                shutil.rmtree(BACKUPS)
                print('✅ Папка backups удалена.')
            print('✅ Очистка завершена.')
            BACKUPS.mkdir(exist_ok=True)
        except Exception as e:
            print(f'❌ Ошибка очистки: {e}')

def login_request(userdata: UserLogin) -> dict:
    headers = {
        "X-API-Key": API_KEY,
    }
    json = {
        "username": userdata.username,
        "password": userdata.password,
    }
    request = requests.post(
        LOGIN_URL,
        headers=headers,
        json=json,
        timeout=15
    )
    response = {
        "status_code": request.status_code,
        "response": request.json()
    }
    return response




console = Console()

def autorization():
    while True:
        console.clear() 
        console.print(Panel("[bold cyan]Авторизация[/bold cyan]", title="🔐 Вход в систему", width=40))
        
        username = console.input("[bold green]👤 Введите Логин: [/bold green]")
        password = getpass.getpass("🔑 Введите Пароль: ")
        
        with console.status("[bold yellow]🔄 Проверка данных...[/bold yellow]", spinner="dots"):
            user_data = UserLogin(username=username, password=password)
            response = login_request(user_data)
        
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






class S3Upload:
    """
    Класс для работы с загрузкой в S3
    """
    def __init__(self, selected_files: list[Path], access_token: str):
        self.selected_files = selected_files
        self.access_token = access_token
        self.session_id: UUID | None = None
        

    def get_upload_data(self) -> UploadInitData:
        files_list = []
        for file in self.selected_files:
            if file.exists():
                file_data = {"filename": file.name, "size": file.stat().st_size}
                files_list.append(file_data)
        return UploadInitData(files=files_list)

    def upload_init(self):
        upload_data = self.get_upload_data()
        headers = {
            "X-API-Key": API_KEY,
            "access-token": self.access_token,
        }
        json_data = upload_data.model_dump()

        try:
            response = requests.post(
                UPLOAD_INIT_URL,
                headers=headers,
                json=json_data,
                timeout=10
            )
            if response.status_code == 422:
                print(f"🔥 ОШИБКА ВАЛИДАЦИИ: {response.json()}")
            response.raise_for_status()
            return response.json()
            
        except requests.exceptions.RequestException as e:
            logging.error(f"Ошибка init запроса: {e}")
            return None


    def upload_to_s3(self, urls: dict[str, str]) -> list[UploadFileResult]:
        results = []

        files_map = {p.name: p for p in self.selected_files}

        for filename, url in urls.items():
            file_path = files_map.get(filename)

            if not file_path:
                print(f"⚠️ Ссылка есть, а файла {filename} нет на диске!")
                results.append(UploadFileResult(filename=filename, status=BackupStatus.FAILED, error_msg="Файл отстуствует на диске."))
                continue

            try:
                print(f"Загрузка {filename}")
                with open(file_path, 'rb') as f:
                    request = requests.put(url, data=f, timeout=60)

                if request.status_code == 200:
                    print(f'✅ Файл {filename} загружен')
                    results.append(UploadFileResult(filename=filename, status=BackupStatus.COMPLETED))
                    logging.info(f'Файл {filename} загружен')
                else:
                    print(f"❌ Файл {filename} не загружен: {request.status_code}")
                    results.append(UploadFileResult(filename=filename, status=BackupStatus.FAILED, error_msg=f"S3 code, {request.status_code}"))
                    logging.error(f"❌ Файл {filename} не загружен: {request.status_code}")

            except Exception as e:
                print(f"❌ Файл {filename} не загружен: {request.status_code}")
                results.append(UploadFileResult(filename=filename, status=BackupStatus.FAILED, error_msg=f"Ошибка, {e}"))
                logging.error(f"❌ Файл {filename} не загружен: {request.status_code}")

        return results


    def upload_finish(self, results: list[UploadFileResult]):
        payload = UploadFinishRequest(session_id=self.session_id, files=results)
        json_payload = payload.model_dump(mode='json')
        headers = {
            "X-API-Key": API_KEY,
            "access-token": self.access_token,
        }
        try:
            response = requests.post(UPLAOD_FINISH_URL, headers=headers, json=json_payload, timeout=60)
            return response.json()
        except Exception as e:
            print(f'Ошикба при отправке отчета: {e}')
            logging.error(f'Ошикба при отправке отчета: {e}')

    def run_full_backup(self):
        init_response = self.upload_init()
        if not init_response:
            print("Нет ответа от сервера")
            return
        
        self.session_id = init_response["session_id"]
        urls = init_response["urls"]

        print("--- Start Upload S3 ---")
        upload_results = self.upload_to_s3(urls)
        
        print("--- Start Finish Report ---")
        
        finish_response = self.upload_finish(upload_results)
        print(f"Овтет сервера: {finish_response}")
            


def main_loop():
    access_token = autorization()
    while True:
        print("\n--- Выберите действие ---")
        print("[m] - Монолитный архив")
        print("[s] - Раздельные архивы")
        print("[l] - Получить логи")
        print("[r] - Очистка backups/")
        print("[q] - Выход")
        
        mode = input("Ваш выбор: ").strip().lower()

        if mode == 'm':
            print(">>> Запуск создания монолитного архива...")
            archives = create_monolite_archive()
            if archives:
                upload = S3Upload(archives, access_token)
                upload.run_full_backup()
                send_to_telegram(archives) 
                # startup()

        elif mode == 's':
            print(">>> Запуск создания архивов...")
            archives = create_archives()
            if archives:
                upload = S3Upload(archives, access_token)
                upload.run_full_backup()
                send_to_telegram(archives)
                # startup()

        elif mode == 'l':
            print(">>> Загрузка логов...")
            get_logs()

        elif mode == 'r':
            print(">>> Очистка backups/...")
            remove_backups()

        elif mode == 'q':
            print("Выход из программы.")
            sys.exit(0) 

        else:
            print("Ошибка: Неверная команда. Попробуйте снова.")
                        



# =========================================================================
# startup()
if __name__ == "__main__":
    main_loop()
















