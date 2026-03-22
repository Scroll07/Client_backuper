import time
import typer
from pathlib import Path
from rich.panel import Panel


from backuper_client.cli.ui import console
from backuper_client.core.secrets import save_token
from backuper_client.core.schemas import UserLogin
from backuper_client.core.api import BackupApiClient

app = typer.Typer()


@app.command("login")
def autorization(
    ctx: typer.Context,
    username: str = typer.Option(..., prompt=True),
    password: str = typer.Option(..., hide_input=True, prompt=True),
):
    """
    Авторизация пользователя в системе.

    Запрашивает логин/пароль, отправляет запрос на сервер и, при успехе, сохраняет access token
    в клиенте, чтобы другие команды могли работать без повторного входа.
    """
    server_client: BackupApiClient = ctx.obj.server_client
    console.clear() 
    console.print(Panel("[bold cyan]Авторизация[/bold cyan]", title="🔐 Вход в систему", width=40))
        
    with console.status("[bold yellow]🔄 Проверка данных...[/bold yellow]", spinner="dots"):
        user_data = UserLogin(username=username, password=password)
        response = server_client.login_request(user_data)
        
    if response["status_code"] == 200:
        token = response["response"]["access_token"]
        server_client.access_token = token
        save_token(token)
        console.print("[bold green]✅ Успешный вход! Загрузка системы...[/bold green]")
        time.sleep(1)

        #СОХРАНИТЬ ТОКЕН

    else:
        console.print("[bold red]❌ Неверный логин или пароль![/bold red]")



















