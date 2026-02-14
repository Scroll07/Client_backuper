from pathlib import Path
import sys


if getattr(sys, 'frozen', False):
    BASE_DIR = Path(sys.executable).resolve().parent
else:
    BASE_DIR = Path(__file__).resolve().parent.parent.parent

UPLOAD_BACKUPS = BASE_DIR / 'Upload_backups'
DOWNLOAD_BACKUPS = BASE_DIR / 'Download_backups'
SETTINGS = BASE_DIR / 'settings'

UPLOAD_BACKUPS.mkdir(exist_ok=True)
DOWNLOAD_BACKUPS.mkdir(exist_ok=True)
SETTINGS.mkdir(exist_ok=True)

LOGFILE = SETTINGS /'log_client.txt'
SETTINGS_FILE = SETTINGS / 'settings.json'

# BASE_URL = 'http://hybridbackuper.ru.xsph.ru/site.wsgi'
BASE_URL = 'http://localhost:8000'


# API_KEY = 'n5LWAZgk2tWV2xsT4D0-7Oz7z3X8eSLRgeNIjVwsGVw'
API_KEY='123'

BOT_TOKEN = '6907400459:AAGbyh3-IKkCQ0tstA3kN1ii2Q5-G_uT1Uc'