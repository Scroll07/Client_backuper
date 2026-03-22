from pathlib import Path
import logging
from logging.handlers import RotatingFileHandler
import sys

from backuper_client.core.config import LOGFILE

class AppLogger:
    def __init__(self, logfile: Path, level: int = logging.INFO) -> None:
        self.logfile = logfile
        self.level = level
        self.logger = logging.getLogger("Backup_client")

    def _setup_handlers(self):
        if self.logger.handlers:
            return

        formatter = logging.Formatter(
            fmt="[%(asctime)s] [%(levelname)s] [%(name)s] %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )

        self.logfile.mkdir(exist_ok=True)

        file_handler = RotatingFileHandler(
            filename=self.logfile,
            maxBytes=1024*1024*5,
            backupCount=3,
            encoding='utf-8'
        )

        file_handler.setFormatter(formatter)
        file_handler.setLevel(self.level)

        self.logger.addHandler(file_handler)

    def get_logger(self):
        return self.logger
    
app_logger = AppLogger(LOGFILE)
logger = app_logger.get_logger()


