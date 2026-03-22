import typer
from pathlib import Path

from backuper_client.cli.cmd_backup import app as backup_app
from backuper_client.cli.cmd_auth import app as auth_app
from backuper_client.cli.cmd_settings import app as settings_app
from backuper_client.cli.cmd_transfer import app as transfer_app

from backuper_client.core.api import BackupApiClient
from backuper_client.core.schemas import UserSettings
from backuper_client.core.settings import Settings, Config
from backuper_client.core.state import State
from backuper_client.core.config import SETTINGS_JSON, CONFIG_JSON

app = typer.Typer()
app.add_typer(backup_app, name="backup")
app.add_typer(auth_app, name="auth")
app.add_typer(settings_app, name="settings")
app.add_typer(transfer_app, name="transfer")






@app.callback()
def callback(ctx: typer.Context):    
    config = Config(CONFIG_JSON).load()
    settings = Settings(SETTINGS_JSON)
    user_settings: UserSettings = settings.load()
    ctx.obj = State(
        server_client=BackupApiClient(), 
        user_settings=user_settings, 
        base_url=config.base_url, 
        api_key=config.api_key,    
    )


def main() -> None:
    app()





if __name__ == "__main__":
    main()












