from uuid import UUID
import typer
from pathlib import Path
from rich.table import Table
from pydantic import BaseModel
from requests.exceptions import HTTPError, ConnectionError, ConnectTimeout, ReadTimeout

from backuper_client.core.api import BackupApiClient
from backuper_client.core.state import State
from backuper_client.core.schemas import BackupList, LocalBackup, SessionDTO, SessionList, LocalSession
from backuper_client.core.transfer import send_to_telegram
from backuper_client.cli.ui import console
from backuper_client.core.config import UPLOAD_BACKUPS
from backuper_client.core.logger import logger
from backuper_client.core.secrets import clear_token


app = typer.Typer()
upload_app = typer.Typer()
download_app = typer.Typer()


app.add_typer(upload_app, name="upload")
app.add_typer(download_app, name="download")


class ContinueMainLoop(Exception):
    pass



def get_list_sessions() -> SessionList:
    sessions_list = []

    items = sorted(UPLOAD_BACKUPS.iterdir(),
                   key=lambda x: x.stat().st_mtime,
                   reverse=True)


    for id, session in enumerate(items, start=1):
        if session.is_dir():
            sessions_list.append(LocalSession(session_id=id, path=session))

    return SessionList(sessions=sessions_list)





def print_sessions_to_upload():
    sessions_list = get_list_sessions()
    if not sessions_list:
        raise ContinueMainLoop("У вас нет бэкапов.")
    
    sessions = sessions_list.sessions
    table = Table(title="\nВаши сессии для отправки")
    table.add_column("№", justify="right")
    table.add_column("Название", justify="right")

    for session in sessions:
        idx = str(session.session_id)
        name = session.path.name
        table.add_row(idx, name)
    
    console.print(table)
    return sessions_list





def select_session(sessions: list[SessionDTO]) -> SessionDTO | None:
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
        
        return sessions[idx-1] 

def print_sessions(sessions: list[SessionDTO]):
    table = Table(title="Ваши сессии")
    table.add_column("№", justify='right')
    table.add_column("Название", justify='right')
    table.add_column("Файлов", justify='center')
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
    session = select_session(sessions)
    if session is None:
        raise ContinueMainLoop("Выход.")
    
       

    urls = server_client.get_urls_to_download(session.id)
    if not urls:
        raise ContinueMainLoop("Нет ссылок для скачивания.")
    
    return session, urls


@app.callback()
def autorization_callback(ctx: typer.Context):
    state: State = ctx.obj
    server_client = state.server_client
    
    if not server_client.access_token:
        typer.echo("Нужно авторизоваться.")
        raise typer.Exit(code=1)

    try:
        server_client.get_user_profile()
    except HTTPError as e:
        code = e.response.status_code if e.response else None
        if code == 401:
            typer.echo("Код невалидный/истёк. Выполните: b auth login")
            raise typer.Exit(code=1)

        if code == 403:
            typer.echo("Нет прав (403). Токен может быть валидный, но токен запрещен.")
            raise typer.Exit(code=1)
    
    except (
        ConnectionError,
        ConnectTimeout,
        ReadTimeout,
    ) as e:
        typer.echo(f"Сервер недоступен: {e}")
        logger.error(f"Ошибка авторизации: {e}")







@upload_app.command("run")
def s3_upload(
    ctx: typer.Context,
    session_id: int = typer.Option(..., "--backup_id", "-b", prompt="Введите номер бэкапа"),
    session_name: str = typer.Option(..., "--session_name", "-s", prompt="Введите имя сессии")
):
    """
    Загрузить выбранный локальный бэкап на сервер/S3.
    """

    sessions_list = get_list_sessions().sessions
    if not sessions_list:
        typer.echo("Нет бэкапов для отправки.")
        raise typer.Exit(code=1)
        
    if session_id < 1 or session_id > len(sessions_list):
        typer.echo("Недопустимый айди бэкапа.")
        raise typer.Exit(code=1)

    session_dir = sessions_list[session_id - 1].path
    
    if not session_dir.exists() or not session_dir.is_dir():
        typer.echo(f"Папка бэкапа не найден: {session_dir}")
        raise typer.Exit(code=1)

    session_files = [file for file in session_dir.rglob("*") if file.is_file()]

    if not session_files:
        typer.echo(f"В папке нет файлов для отправки: {session_dir}")
        raise typer.Exit(code=1)

    state: State = ctx.obj
    server_client = state.server_client
    user_settings = state.user_settings
    
    user_profile = server_client.get_user_profile()
    
    upload_session = server_client.create_upload_session(session_files, session_name)
    upload_session.run_full_backup()

    if user_settings.send_telegram:
        #Проверка на размер файлов
        send_to_telegram(session_files, user_profile.telegram_id, user_settings.bot_token)



@download_app.command("run") 
def s3_download(
    ctx: typer.Context,
):
    """
    Скачать бэкапы выбранной сессии по ссылкам.

    Предлагает выбрать сессию, запрашивает ссылки на скачивание и запускает S3Download.
    """
    state: State = ctx.obj
    server_client = state.server_client
    user_settings = state.user_settings

    try:
        session, urls = download_flow(server_client)

        downloader = server_client.create_download_session(urls, session)
        downloader.download_from_urls()
    
    except ContinueMainLoop as e:
        typer.echo(e)

    except Exception as e:
        typer.echo(f"Ошибка: {e}")
        logger.error(f"Ошибка при s3_download: {e}")


    
# @upload_app.command("del")
# def delete_upload_backup(
#     ctx: typer.Context,
# ):
#     while True:
#         try:
#             msg = f"\nВведите номер сессии для удаления от 1 до {len(backups)}"

#             choice = typer.prompt(msg)



#         except ContinueMainLoop as e:
#             typer.echo(e)
#             break










@upload_app.command("list")
def list_backups_to_upload(
    ctx: typer.Context
):
    """
    Показать список локальных сессий, доступных для отправки.

    Сканирует UPLOAD_BACKUPS и выводит таблицу с номером и именем сессии.
    """
    print_sessions_to_upload()