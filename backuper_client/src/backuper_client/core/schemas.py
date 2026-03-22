from datetime import datetime
from enum import Enum
from pathlib import Path
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field
from dataclasses import dataclass
from typing import Literal







class UserProfile(BaseModel):
    username: str
    telegram_id: int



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





class BackupIgnore(BaseModel):
    ignore_folders: list[str] = Field(default_factory=lambda: [
        'backups', '__pycache__', 'build', 'dist', 'Upload_backups', 'Download_backups'
    ])
    ignore_files: list[str] = Field(default_factory=lambda: [
        'backuper.py', 'backuper.exe', 'backuper.spec'
    ])
    ignore_masks: list[str] = Field(default_factory=lambda: [
        "*.pyc", "*.log"
    ])

class UserSettings(BaseModel):
    send_telegram: bool = True
    ignore: BackupIgnore = Field(default_factory=BackupIgnore)
    bot_token: str = Field(default="UR_TOKEN")


class LocalBackup(BaseModel):
    backup_id: int
    path: Path

class BackupList(BaseModel):
    backups: list[LocalBackup]



class LocalSession(BaseModel):
    session_id: int
    path: Path

class SessionList(BaseModel):
    sessions: list[LocalSession]



