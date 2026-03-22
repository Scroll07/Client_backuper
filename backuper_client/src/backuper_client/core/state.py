from dataclasses import dataclass

from backuper_client.core.api import BackupApiClient
from backuper_client.core.schemas import UserSettings





@dataclass
class State:
    server_client: BackupApiClient
    user_settings: UserSettings
    base_url: str
    api_key: str