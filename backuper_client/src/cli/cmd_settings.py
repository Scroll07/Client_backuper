import typer
from pathlib import Path
from typing import Literal
from dataclasses import dataclass

from src.core.schemas import BackupIgnore, UserSettings
from src.core.archive import CreateArchive
from src.core.state import State
from src.core.settings import Settings
from src.core.config import SETTINGS_FILE


app = typer.Typer()
settings_app = typer.Typer()

app.add_typer(settings_app)


@dataclass(frozen=True)
class IgnoreItem:
    kind: Literal["folder", "mask", "file"]
    value: str
    view: str

def get_ignore_list(user_ignore: BackupIgnore) -> list[IgnoreItem]:
    ignore_list: list[IgnoreItem] = []
    for folder in user_ignore.ignore_folders:
        ignore_list.append(IgnoreItem(kind="folder", value=folder, view=f"[{folder}]"))
    for mask in user_ignore.ignore_masks:
        ignore_list.append(IgnoreItem(kind="mask", value=mask, view=mask))
    for file in user_ignore.ignore_files:
        ignore_list.append(IgnoreItem(kind="file", value=file, view=file))
    return ignore_list
    
def validate_user_rule(user_rule: str, user_settings: UserSettings) -> UserSettings:
    if user_rule.endswith("/"):
        rule = user_rule.strip("/")
        user_settings.ignore.ignore_folders.append(rule)
    elif user_rule.startswith("?") or user_rule.startswith("*"):
        user_settings.ignore.ignore_masks.append(user_rule)
    else:
        user_settings.ignore.ignore_files.append(user_rule)
    return user_settings

def delete_rule(rule: IgnoreItem, user_settings: UserSettings):
    if rule.kind == "file":
        user_settings.ignore.ignore_files.remove(rule.value)
    elif rule.kind == "folder":
        user_settings.ignore.ignore_folders.remove(rule.value)
    elif rule.kind == "mask":
        user_settings.ignore.ignore_masks.remove(rule.value)
    return user_settings

@settings_app.command("edit")
def edit_settings(
    ctx: typer.Context,
    telegram: bool = typer.Option(
        False, 
        "--telegram", 
        help="Изменить настройки отправки в Телеграм."
    ),
    ignore_menu: bool = typer.Option(
        False,
        "--ignore",
        help="Изменить настройки ignore."
    )

):
    state: State = ctx.obj
    user_settings = state.user_settings
    settings_file = Settings(SETTINGS_FILE)

    if telegram:
        send_telegram = user_settings.send_telegram

        msg = (f'Отправка в телеграм {"ВКЛ" if send_telegram else "ВЫКЛ"}.\n'
               "Включить - 1, выключить 2, выйти - 0")
        
        while True:
            choice = typer.prompt(text=msg)
            if choice == "1":
                user_settings.send_telegram = True
                break
            if choice == "2":
                user_settings.send_telegram = False
                break
            if choice == "0":
                break
        
        settings_file.save(user_settings)

    if ignore_menu:
        msg = (
            "1 - Посмотреть ignore-правила\n"
            "2 - Добавить ignore-правила\n"
            "3 - Удалить ignore-правила\n"
            "0 - Выйти"
        )

        while True:
            choice = typer.prompt(text=msg)
            if choice == "1":
                ignore_list = get_ignore_list(user_settings.ignore)
                if not ignore_list:
                    typer.echo("Нет правил для просмотра.")
                    continue

                result = "Список ignore-правил:\n"
                for rule in ignore_list:
                    result += f"{rule.view}\n"
                
                typer.echo(result)
                
            if choice == "2":
                user_rule = typer.prompt("Введите новое правило")
                user_settings = validate_user_rule(user_rule ,user_settings)
                settings_file.save(user_settings)

            if choice == "3":
                ignore_list = get_ignore_list(user_settings.ignore)
                if not ignore_list:
                    typer.echo("Нет правил для удаления.")
                    continue

                result = "Список ignore-правил:\n"
                for i, rule in enumerate(ignore_list, start=1):
                    result += f"({i}) {rule.view}\n"
                
                typer.echo(result)

                idx = int(typer.prompt(f"Выберете правило для удаления 1-{len(ignore_list)}"))
                rule_to_delete = ignore_list[idx - 1]
                user_settings = delete_rule(rule_to_delete, user_settings)
                settings_file.save(user_settings)
                typer.echo(f"Правило {rule.value} удалено.")   

            if choice == "0":
                break

                


        












