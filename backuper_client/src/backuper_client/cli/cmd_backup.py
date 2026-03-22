import typer
from pathlib import Path

from backuper_client.core.archive import CreateArchive
from backuper_client.core.state import State




app = typer.Typer()




def preview_msg(work_dir_name: str, folders: list[str], files: list[str]):
    msg = f'[{work_dir_name}]: '
    for folder in folders:
        msg += f'\n({folder})'
    for file in files:
        msg += f'\n{file}'
    
    return msg





@app.command("mono")
def monolite_archive(
    ctx: typer.Context,
    dir: Path = typer.Option(Path.cwd()),
    archive_name: str | None = typer.Option(
        None,
        "--name",
        help="Установить имя архива."
    )
):
    """
    Создать один монолитный ZIP-архив выбранной директории.

    По умолчанию архивируется текущая папка; имя архива можно не задавать (тогда оно генерируется).
    Правила ignore берутся из пользовательских настроек.
    """

    state: State = ctx.obj
    user_settings = state.user_settings
    archive_tool = CreateArchive(dir, user_settings.ignore)
    last_archives = archive_tool.create_monolite_archive(archive_name=archive_name)
    

@app.command("split")
def split_archives(
    ctx: typer.Context,
    dir: Path = typer.Option(Path.cwd()),
    part_mb: int = 40
):
    """
    Создать несколько архивов (частями) для выбранной директории.

    Файлы группируются по размеру так, чтобы каждый архив был примерно до part_mb мегабайт.
    Правила ignore берутся из пользовательских настроек.
    """

    state: State = ctx.obj    
    user_settings = state.user_settings
    archive_tool = CreateArchive(dir, user_settings.ignore)
    last_archives = archive_tool.create_archives(part_mb)


@app.command("list")
def list(
    ctx: typer.Context,
    dir: Path = typer.Option(Path.cwd())
):
    """
    Показать превью: какие папки и файлы попадут в бэкап.
    """
    
    state: State = ctx.obj    
    user_settings = state.user_settings
    
    archive_tool = CreateArchive(dir, user_settings.ignore)
    folders = []
    files = []
    work_dir_name = dir.name
    for child in dir.iterdir():
        if archive_tool.should_include(child):
            if child.is_file():
                files.append(child.name)
            else: 
                folders.append(child.name)

    msg = preview_msg(work_dir_name, folders, files)
    typer.echo(msg)





