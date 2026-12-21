import threading
import time
import requests


class EudicAPIError(RuntimeError):
    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


class EudicClient:
    BASE_URL = "https://api.frdic.com/api/open/v1/studylist"

    def __init__(
        self,
        token: str,
        category_id: str,
        timeout: int = 20,
        proxy_url: str | None = None,
        min_request_interval: float = 2.5,
        network_retries: int = 2,
    ) -> None:
        self.category_id = category_id
        self.timeout = timeout
        self.proxies = (
            {"http": proxy_url, "https": proxy_url} if proxy_url else {}
        )
        self.min_request_interval = max(0.0, min_request_interval)
        self.network_retries = max(0, network_retries)
        self._rate_lock = threading.Lock()
        self._last_request_at = 0.0
        self._local = threading.local()
        self.headers = {
            "Authorization": token,
            "User-Agent": "Mozilla/5.0",
            "Content-Type": "application/json",
        }

    def _get_session(self) -> requests.Session:
        session = getattr(self._local, "session", None)
        if session is None:
            session = requests.Session()
            session.trust_env = False
            self._local.session = session
        return session

    def _reset_session(self) -> None:
        session = getattr(self._local, "session", None)
        if session is not None:
            session.close()
            self._local.session = None

    def _wait_rate_limit(self) -> None:
        if self.min_request_interval <= 0:
            return
        with self._rate_lock:
            now = time.monotonic()
            wait_seconds = self.min_request_interval - (now - self._last_request_at)
            if wait_seconds > 0:
                time.sleep(wait_seconds)
            self._last_request_at = time.monotonic()

    def _request(self, method: str, path: str, **kwargs) -> requests.Response:
        last_error: requests.exceptions.RequestException | None = None
        for attempt in range(self.network_retries + 1):
            self._wait_rate_limit()
            try:
                return self._get_session().request(
                    method,
                    f"{self.BASE_URL}/{path}",
                    headers=self.headers,
                    timeout=self.timeout,
                    proxies=self.proxies,
                    **kwargs,
                )
            except (
                requests.exceptions.SSLError,
                requests.exceptions.ConnectionError,
                requests.exceptions.Timeout,
            ) as error:
                last_error = error
                self._reset_session()
                if attempt < self.network_retries:
                    time.sleep(2 * (attempt + 1))
                    continue
                raise EudicAPIError(f"欧路 API 网络请求失败: {error}") from error
            except requests.exceptions.RequestException as error:
                raise EudicAPIError(f"欧路 API 网络请求失败: {error}") from error

        raise EudicAPIError(f"欧路 API 网络请求失败: {last_error}") from last_error

    def push_words(self, words: list[str]) -> str:
        response = self._request(
            "POST",
            "words",
            json={"language": "en", "id": self.category_id, "words": words},
        )
        if response.status_code != 201:
            raise EudicAPIError(
                f"生词推送失败，状态码 {response.status_code}: {response.text}",
                response.status_code,
            )

        try:
            return response.json().get("message", "")
        except ValueError:
            return ""

    def get_note(self, word: str) -> str | None:
        response = self._request(
            "GET",
            "note",
            params={"language": "en", "word": word},
        )
        if response.status_code == 404:
            return None
        if response.status_code != 200:
            raise EudicAPIError(
                f"查询 '{word}' 笔记失败，状态码 {response.status_code}: {response.text}",
                response.status_code,
            )

        try:
            data = response.json().get("data") or {}
        except ValueError as error:
            raise EudicAPIError(f"查询 '{word}' 笔记时收到无效 JSON") from error
        return data.get("note")

    def push_note(self, word: str, note: str) -> None:
        response = self._request(
            "POST",
            "note",
            json={"language": "en", "word": word, "note": note},
        )
        if response.status_code != 201:
            raise EudicAPIError(
                f"'{word}' 笔记推送失败，状态码 {response.status_code}: {response.text}",
                response.status_code,
            )