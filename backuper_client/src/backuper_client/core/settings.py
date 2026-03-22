from pathlib import Path
from pydantic import Field, BaseModel


from backuper_client.core.schemas import UserSettings



class Settings:
    '''Работа с settings.json'''
    def __init__(self, settings_path: Path) -> None:
        self.settings_path = settings_path
        self._create_file()

    def _create_file(self):
        if self.settings_path.exists():
            return
        
        data = UserSettings()

        self.settings_path.write_text(data.model_dump_json(indent=2), encoding='utf-8')

    def load(self) -> UserSettings:
        data = self.settings_path.read_text(encoding='utf-8')
        user_settings =  UserSettings.model_validate_json(data)
        return user_settings
    
    def save(self, user_settings: UserSettings):
        self.settings_path.write_text(user_settings.model_dump_json(indent=2), encoding='utf-8')



class ClientConfig(BaseModel):
    base_url: str = Field(default="http://hybridbackuper.ru.xsph.ru/site.wsgi")
    api_key: str = Field(default="n5LWAZgk2tWV2xsT4D0-7Oz7z3X8eSLRgeNIjVwsGVw")

    def normilized(self) -> "ClientConfig":
        return ClientConfig(
            base_url=self.base_url.strip(),
            api_key=self.api_key.strip()
        )


class Config:
    def __init__(self, config_path: Path) -> None:
        self.config_path = config_path
        self._create()

    def _create(self):
        if self.config_path.exists():
            return

        data = ClientConfig()
        self.config_path.write_text(data=data.model_dump_json(indent=2), encoding='utf-8')

    def load(self) -> ClientConfig:
        data = self.config_path.read_text(encoding='utf-8')
        cfg = ClientConfig.model_validate_json(data).normilized()
        if not cfg.base_url:
            raise ValueError("BASE_URL отсутствует в конфиге.")
        if not cfg.api_key:
            raise ValueError("API_KEY отсутствует в конфиге.")
        return cfg

    def save(self, user_config: ClientConfig):
        self.config_path.write_text(data=user_config.model_dump_json(indent=2), encoding='utf-8')




















