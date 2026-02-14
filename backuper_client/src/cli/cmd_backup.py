import typer
from pathlib import Path

from src.core.archive import CreateArchive
from src.core.state import State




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
):
    state: State = ctx.obj
    user_settings = state.user_settings
    archive_tool = CreateArchive(dir, user_settings.ignore)
    last_archives = archive_tool.create_monolite_archive()
    

@app.command("split")
def split_archives(
    ctx: typer.Context,
    dir: Path = typer.Option(Path.cwd()),
    part_mb: int = 40
):
    state: State = ctx.obj    
    user_settings = state.user_settings
    archive_tool = CreateArchive(dir, user_settings.ignore)
    last_archives = archive_tool.create_archives(part_mb)


@app.command("list")
def list(
    ctx: typer.Context,
    dir: Path = typer.Option(Path.cwd())
):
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





