from pathlib import Path

from src.core.schemas import UserSettings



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

























