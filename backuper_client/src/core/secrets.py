import keyring
from keyring.errors import PasswordDeleteError

SERVICE = 'Backuper-client'

def save_token(token):
    try:
        keyring.delete_password(SERVICE, "token")
    except PasswordDeleteError as e:
        pass
    keyring.set_password(SERVICE, "token", token)

def get_token():
    token = keyring.get_password(SERVICE, "token")
    return token