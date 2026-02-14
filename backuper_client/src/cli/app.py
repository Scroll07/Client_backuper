import typer
from pathlib import Path

from src.cli.cmd_backup import app as backup_app
from src.cli.cmd_auth import app as auth_app
from src.cli.cmd_settings import app as settings_app
from src.cli.cmd_transfer import app as transfer_app

from src.core.api import BackupApiClient
from src.core.schemas import UserSettings
from src.core.settings import Settings
from src.core.state import State
from src.core.config import SETTINGS_FILE

app = typer.Typer()
app.add_typer(backup_app, name="backup")
app.add_typer(auth_app, name="auth")
app.add_typer(settings_app, name="settings")
app.add_typer(transfer_app, name="transfer")






@app.callback()
def main(ctx: typer.Context):
    settings = Settings(SETTINGS_FILE)
    user_settings: UserSettings = settings.load()
    ctx.obj = State(server_client=BackupApiClient(), user_settings=user_settings)








if __name__=="__main__":
    app()












