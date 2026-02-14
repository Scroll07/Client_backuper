from uuid import UUID
import typer
from pathlib import Path
from rich.table import Table

from src.core.api import BackupApiClient
from src.core.archive import CreateArchive
from src.core.state import State
from src.core.schemas import BackupList, LocalBackup, SessionDTO
from src.core.transfer import send_to_telegram
from src.cli.ui import console
from src.core.config import BASE_DIR, UPLOAD_BACKUPS




app = typer.Typer()
upload_app = typer.Typer()
download_app = typer.Typer()


app.add_typer(upload_app, name="upload")
app.add_typer(download_app, name="download")


class ContinueMainLoop(Exception):
    pass

def get_list_backups() -> BackupList:
    backups_list = []
    
    items = sorted(UPLOAD_BACKUPS.rglob("*"),
                   key=lambda x: x.stat().st_mtime,
                   reverse=True)
    
    for backup_id, backup in enumerate(items, start=1):
        if backup.is_file():
            backups_list.append(LocalBackup(backup_id=backup_id, path=backup))

    return BackupList(backups=backups_list)



@app.callback()
def autorization_callback(ctx: typer.Context):
    state: State = ctx.obj
    if not state.server_client.access_token:
        typer.echo("Нужно авторизироваться")
        raise typer.Exit(code=1)


@upload_app.command("run")
def s3_upload(
    ctx: typer.Context,
    backup_id: int = typer.Option(..., "--backup_id", "-b", prompt="Введите номер бэкапа"),
    session_name: str = typer.Option(..., "--session_name", "-s", prompt="Введите имя сессии")
):
    backup_list = get_list_backups().backups
    if not backup_list:
        typer.echo("Нет бэкапов для отправки.")
        raise typer.Exit(code=1)
        
    if backup_id < 1 or backup_id > len(backup_list):
        typer.echo("Недопустимый айди бэкапа.")
        raise typer.Exit(code=1)

    backup_to_upload = backup_list[backup_id - 1].path
    
    if not backup_to_upload.exists() or not backup_to_upload.is_file():
        typer.echo(f"Файл бэкапа не найден: {backup_to_upload}")
        raise typer.Exit(code=1)


    state: State = ctx.obj
    server_client = state.server_client
    user_settings = state.user_settings
    
    user_profile = server_client.get_user_profile()
    
    upload_session = server_client.create_upload_session([backup_to_upload], session_name)
    upload_session.run_full_backup()

    if user_settings.send_telegram:
        send_to_telegram([backup_to_upload], user_profile.telegram_id)



def select_session(sessions: list[SessionDTO]) -> UUID | None:
    n = len(sessions)

    while True:
        raw = console.input(f"Введите номер сессии (1-{n}), 0 - отмена ").strip()

        if raw == "0":
            return None
        
        if not raw.isdigit():
            print("Введите число.")
            continue

        idx = int(raw)
        if not (1 <= idx <= n):
            print("Выбрана недопустимая сессия.")
            continue

        session_id = sessions[idx-1].id
        return session_id

def print_sessions(sessions: list[SessionDTO]):
    table = Table(title="Ваши сессии")
    table.add_column("№", justify='right')
    table.add_column("Название", justify='right')
    table.add_column("Файлов", justify='right')
    table.add_column("Создан", justify='left')

    for i, session in enumerate(sessions, start=1):
        files_count = len(session.backups)

        if files_count == 0:
                last_dt_str = '-'
        else:
            last_dt = session.backups[-1].created_at
            last_dt_str = last_dt.strftime("%Y-%m-%d %H:%M")
            
        table.add_row(str(i), session.session_name, str(files_count), last_dt_str)
            
    console.print(table)

def download_flow(server_client: BackupApiClient):
    sessions: list[SessionDTO] = server_client.get_sessions()
    if not sessions:
        raise ContinueMainLoop('Не найдено успешно завершенных сессий.')
            
    print_sessions(sessions)
    session_id = select_session(sessions)
    if not session_id:
        raise ContinueMainLoop("Выбрана неправильная сессия.")
        

    urls = server_client.get_urls_to_download(session_id)
    if not urls:
        raise ContinueMainLoop("Нет ссылок для скачивания.")
    
    return urls, session_id

@download_app.command("run") 
def s3_download(
    ctx: typer.Context,
):
    state: State = ctx.obj
    server_client = state.server_client
    user_settings = state.user_settings

    
    urls, session_id = download_flow(server_client)

    downloader = server_client.create_download_session(urls, session_id)
    downloader.download_from_urls()

@upload_app.command("list")
def list_backups_to_upload(
    ctx: typer.Context
):
    backups_list = get_list_backups().backups

    table = Table(title="Ваши бэкапы для отправки")
    table.add_column("№", justify="right")
    table.add_column("Название", justify="right")

    for backup in backups_list:
        idx = str(backup.backup_id)
        name = backup.path.name
        table.add_row(idx, name)
    
    console.print(table)

    
    







