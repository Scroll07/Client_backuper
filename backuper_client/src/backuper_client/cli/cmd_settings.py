import typer
from pathlib import Path
from typing import Literal
from dataclasses import dataclass

from backuper_client.core.schemas import BackupIgnore, UserSettings
from backuper_client.core.state import State
from backuper_client.core.settings import Settings
from backuper_client.core.config import SETTINGS_JSON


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


def telegram_send_menu(user_settings: UserSettings, settings_file: Settings):
    while True:
        send_telegram = user_settings.send_telegram
        msg = (f'\nОтправка в телеграм {"ВКЛ" if send_telegram else "ВЫКЛ"}.\n'
                        "Включить - 1, выключить 2, назад - 0")
        
        choice = typer.prompt(text=msg)

        if choice == "1":
            user_settings.send_telegram = True
            continue
        if choice == "2":
            user_settings.send_telegram = False
            continue
        if choice == "0":
            return
        settings_file.save(user_settings)

def bot_token_menu(user_settings: UserSettings, settings_file: Settings):
    msg = (
            "\n1 - Посмотреть бот токен\n"
            "2 - Изменить бот токен\n"
            "0 - Назад"
        )

    while True:
        choice = typer.prompt(msg)
            
        if choice == "1":
            user_token = user_settings.bot_token
            typer.echo(f"Ваш токен: {user_token}")
            continue

        if choice == "2":
            user_input = typer.prompt("Введите ваш токен (ввод скрыт)", hide_input=True)
            user_settings.bot_token = user_input
            settings_file.save(user_settings)
            typer.echo("Токен сохранен.")
            continue

        if choice == "0":
            return


@settings_app.command("edit")
def edit_settings(
    ctx: typer.Context,
    telegram: bool = typer.Option(
        False, 
        "--telegram", 
        help="Меню автоотправки и токена бота;"
    ),
    ignore_menu: bool = typer.Option(
        False,
        "--ignore",
        help="Просмотр/добавление/удаление ignore-правил;"
    ),
):
    """
    Редактор настроек приложения (интерактивные меню).

    """
    state: State = ctx.obj
    user_settings = state.user_settings
    settings_file = Settings(SETTINGS_JSON)

    if telegram:

        msg = (
            "\n1 - Автоотправка в телеграмм\n"
            "2 - Настроить Токен бота\n"
            "0 - Выйти"
        )
        while True:
            choice = typer.prompt(text=msg)

            if choice == "1":
                telegram_send_menu(user_settings=user_settings, settings_file=settings_file)
                continue

            if choice == "2":
                bot_token_menu(user_settings=user_settings, settings_file=settings_file)
                continue

            if choice == "0":
                break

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


        












