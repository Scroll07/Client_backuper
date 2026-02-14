from dataclasses import dataclass

from src.core.api import BackupApiClient
from src.core.schemas import UserSettings





@dataclass
class State:
    server_client: BackupApiClient
    user_settings: UserSettings