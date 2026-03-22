from uuid import UUID
from urllib3 import Retry
from requests.adapters import HTTPAdapter
import requests
from pathlib import Path

from backuper_client.core.secrets import save_token, get_token
from backuper_client.core.logger import logger
from backuper_client.core.schemas import SessionsData, UploadFileResult, UploadFinishRequest, UploadInitData, UserLogin, UserProfile, SessionDTO
from backuper_client.core.transfer import S3Download, S3Upload
from backuper_client.core.settings import Config
from backuper_client.core.config import CONFIG_JSON


class BackupApiClient:
    def __init__(self):
        self.session = self.create_http()
        self._load_config()

        self.access_token: str | None = get_token()
        self.uploader: S3Upload | None = None
        self.downloader: S3Download | None = None

    def _load_config(self):
        self.config = Config(CONFIG_JSON)
        cfg = self.config.load()
        self.api_key = cfg.api_key
        self.base_url = cfg.base_url


    def create_http(self):
        session = requests.Session()

        retry = Retry(
            total=3,
            backoff_factor=1,
            status_forcelist=[502, 503, 504],
            allowed_methods=["GET", "POST"],
        )

        adapter = HTTPAdapter(max_retries=retry)

        session.mount("http://", adapter)
        session.mount("https://", adapter)

        return session

    def create_upload_session(self, selected_files: list[Path], session_name: str):
        self.uploader = S3Upload(selected_files, session_name, self)
        return self.uploader
    
    def create_download_session(self, urls: dict[str, str], session: SessionDTO):
        self.downloader = S3Download(urls, self, session)
        return self.downloader
    
    def _save_token(self, token):
        self.access_token = token
        save_token(token)


    def _headers(self) -> dict[str, str]:
        headers = {"X-API-Key": self.api_key,}
        if self.access_token:
            headers["Authorization"] = f'Bearer {self.access_token}'
        return headers
        
    def login_request(self, userdata: UserLogin) -> dict:
        LOGIN_URL = f'{self.base_url}/auth/login'
        headers = self._headers()
        json = {
            "username": userdata.username,
            "password": userdata.password,
        }
        request = self.session.post(
            LOGIN_URL,
            headers=headers,
            json=json,
            timeout=(2, 5)
        )
        
        data = request.json()
        if request.status_code == 200 and "access_token" in data:
            self._save_token(data["access_token"])
        
        response = {
            "status_code": request.status_code,
            "response": data
        }
        return response
    

    def get_upload_data(self, selected_files: list[Path], session_name: str) -> UploadInitData:
        # session_name = input_session_name()
        files_list = []
        for file in selected_files:
            if file.exists():
                file_data = {"filename": file.name, "size": file.stat().st_size}
                files_list.append(file_data)
        return UploadInitData(session_name=session_name, files=files_list)

    def upload_init(self, selected_files: list[Path], session_name: str):
        '''
        Возвращает {"ok": True, "session_id": str ,"urls": upload_urls: dict[filename: url]}
        '''
        UPLOAD_INIT_URL = f'{self.base_url}/backuper/upload/init'

        upload_data = self.get_upload_data(selected_files, session_name)
        headers = self._headers()
        json_data = upload_data.model_dump()

        try:
            response = self.session.post(
                UPLOAD_INIT_URL,
                headers=headers,
                json=json_data,
                timeout=(2, 5)
            )
            if response.status_code == 422:
                print(f"🔥 ОШИБКА ВАЛИДАЦИИ: {response.json()}")
            response.raise_for_status()
            return response.json()
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Ошибка init запроса: {e}")
            return None


    
    def upload_finish(self, results: list[UploadFileResult], session_id):
        UPLAOD_FINISH_URL = f'{self.base_url}/backuper/upload/finish'

        payload = UploadFinishRequest(session_id=session_id, files=results)
        json_payload = payload.model_dump(mode='json')
        headers = self._headers()
        try:
            response = self.session.post(UPLAOD_FINISH_URL, headers=headers, json=json_payload, timeout=60)
            return response.json()
        except Exception as e:
            print(f'Ошикба при отправке отчета: {e}')
            logger.error(f'Ошикба при отправке отчета: {e}')


    def get_sessions(self):
        GET_SESSIONS_URL = f'{self.base_url}/backups/sessions' 
        try:
            response = self.session.get(
                url=GET_SESSIONS_URL,
                headers=self._headers(),
                params={"limit": 20, "offset": 0},
                timeout=(2, 5)
            )
            response.raise_for_status()

            data = response.json()
            sessions_data = SessionsData.model_validate(data)
            return sessions_data.sessions
        
        except requests.HTTPError as e:
            print(f"HTTP ошибка при загрузке сессий: {response.status_code} - {e}")
            logger.error(f"HTTP ошибка при загрузке сессий: {response.status_code} - {e}")
            return []
    
        except Exception as e:
            print(f'Ошибка при загрузке списка сессий: {e}')
            logger.error(f'Ошибка при загрузке списка сессий: {e}')
            return []


    def get_urls_to_download(self, session_id: UUID) -> dict[str, str]:
        '''
        :return: dict{"filename_1": "url_to_download", ...}
        '''
        try:
            GET_SESSION_DOWNLOAD = f'{self.base_url}/backups/sessions/{session_id}/download'
            response = self.session.get(
                url=GET_SESSION_DOWNLOAD,
                headers=self._headers(),
                timeout=(2, 5)
            )
            response.raise_for_status()
            data = response.json()
            urls = data.get('urls', {})
            if not urls:
                logger.error(f"Нет ссылок для скачивания session_id={session_id}")
                return {}
            return urls
        
        except Exception as e:
            print(f'Ошибка при получении ссылок для скачивания: {e}')
            logger.error(f'Ошибка при получении ссылок для скачивания: {e}, session_id={session_id}')
            return {}

    def get_logs(self):
        try:
            GET_LOG_URL = f'{self.base_url}/sendlogs'
            response = self.session.post(
                GET_LOG_URL, 
                headers=self._headers(), 
                timeout=(2, 5)
            )
            if response.status_code == 200:
                print(f"✅ Сервер OK: {response.text}")
            else:
                print(f"⚠️ Сервер {response.status_code}: {response.text}")
                print(f"🔍 Сервер headers: {response.headers}")
                logger.error(f'⚠️ Сервер {response.status_code}: {response.text},\n🔍 Сервер headers: {response.headers} ')
        except Exception as e:
            print(f"❌ Отчёт: {e}")
            logger.error(f'❌ Ошибка при получении логов - {self.get_logs.__name__}\n {e}')

    def get_user_profile(self) -> UserProfile:
        USER_PROFILE_GET = f'{self.base_url}/users/profile'
        
        response = self.session.get(url=USER_PROFILE_GET,
                                    headers=self._headers(),
                                    timeout=(2, 5))
        response.raise_for_status()
        data = response.json()
        user_profile = UserProfile.model_validate(data)
        
        return user_profile


    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.session.close()