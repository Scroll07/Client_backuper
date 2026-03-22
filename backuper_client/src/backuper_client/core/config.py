from pathlib import Path
import sys
from platformdirs import user_data_dir, user_log_dir, user_config_dir

# if getattr(sys, 'frozen', False):
#     BASE_DIR = Path(sys.executable).resolve().parent
# else:
#     BASE_DIR = Path(__file__).resolve().parent.parent.parent


APP_NAME = 'backuper-client'
APP_AUTHOR = "Hybrid"

DATA_DIR = Path(user_data_dir(APP_NAME, APP_AUTHOR))
LOG_DIR = Path(user_log_dir(APP_NAME, APP_AUTHOR))
CONFIG_DIR = Path(user_config_dir(APP_NAME, APP_AUTHOR))

UPLOAD_BACKUPS = DATA_DIR / 'Upload_backups'
DOWNLOAD_BACKUPS = DATA_DIR / 'Download_backups'
SETTINGS_JSON = CONFIG_DIR / 'settings.json'
CONFIG_JSON = CONFIG_DIR / "config.json"
LOGFILE =  LOG_DIR /'log_client.txt'

for p in (UPLOAD_BACKUPS, DOWNLOAD_BACKUPS, CONFIG_DIR, LOG_DIR):
    p.mkdir(parents=True, exist_ok=True)




