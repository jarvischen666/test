"""Graylog API Client for fetching alerts and querying logs."""

import os
from typing import Any, Dict, List, Optional
import requests
from dotenv import load_dotenv

load_dotenv()


class GraylogClient:
    """Graylog API Client."""

    def __init__(
        self,
        url: Optional[str] = None,
        token: Optional[str] = None,
        api_version: str = "api",
        verify_ssl: bool = True,
    ) -> None:
        """初始化 Graylog 客戶端。

        Args:
            url: Graylog 伺服器 URL，若未提供則從環境變數 GRAYLOG_URL 讀取
            token: API Token，若未提供則從環境變數 GRAYLOG_TOKEN 讀取
            api_version: API 版本，預設為 'api'
            verify_ssl: 是否驗證 SSL 憑證
        """
        self.url = url or os.getenv("GRAYLOG_URL")
        if not self.url:
            raise ValueError("Graylog URL is required")

        self.token = token or os.getenv("GRAYLOG_TOKEN")
        if not self.token:
            raise ValueError("Graylog API Token is required")

        self.api_version = api_version
        self.verify_ssl = verify_ssl

        # 設定請求標頭
        self.headers = {
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

        # 建立 session
        self.session = requests.Session()
        self.session.headers.update(self.headers)
        self.session.verify = self.verify_ssl

    def _make_request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        json_data: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """發送 API 請求。

        Args:
            method: HTTP 方法 (GET, POST, PUT, DELETE)
            endpoint: API 端點
            params: 查詢參數
            json_data: JSON 資料

        Returns:
            API 回應資料

        Raises:
            requests.exceptions.RequestException: 請求失敗時拋出
        """
        url = f"{self.url}/{self.api_version}/{endpoint.lstrip('/')}"

        try:
            response = self.session.request(
                method=method,
                url=url,
                params=params,
                json=json_data
            )
            response.raise_for_status()

            # 某些 API 可能回傳空內容
            if response.content:
                return response.json()
            return {}

        except requests.exceptions.HTTPError as e:
            error_msg = f"HTTP {e.response.status_code}"
            if e.response.content:
                try:
                    error_detail = e.response.json()
                    error_msg += f": {error_detail.get('message', str(e.response.content))}"
                except:
                    error_msg += f": {e.response.content}"
            raise requests.exceptions.RequestException(error_msg) from e
        except requests.exceptions.RequestException as e:
            raise requests.exceptions.RequestException(f"Request failed: {str(e)}") from e

    def get_alerts(
        self,
        from_param: Optional[str] = None,
        to: Optional[str] = None,
        skip: int = 0,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        """取得 Graylog alerts。

        Args:
            from_param: 開始時間 (ISO 8601 格式)
            to: 結束時間 (ISO 8601 格式)
            skip: 跳過的筆數
            limit: 回傳數量限制

        Returns:
            alerts 列表
        """
        params = {
            "skip": skip,
            "limit": limit,
        }

        if from_param:
            params["from"] = from_param
        if to:
            params["to"] = to

        response = self._make_request("GET", "alerts", params=params)
        return response.get("alerts", [])

    def get_alert_by_id(self, alert_id: str) -> Dict[str, Any]:
        """根據 ID 取得特定 alert。

        Args:
            alert_id: Alert ID

        Returns:
            alert 資訊
        """
        return self._make_request("GET", f"alerts/{alert_id}")

    def query_logs(
        self,
        query: str = "*",
        from_param: Optional[str] = None,
        to: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
        filter: Optional[str] = None,
        stream_id: Optional[str] = None,
        sort: Optional[str] = None,
        decorate: bool = True,
    ) -> Dict[str, Any]:
        """查詢 Graylog logs。

        Args:
            query: 查詢語法 (類似 Lucene)
            from_param: 開始時間 (ISO 8601 格式或相對時間如 "1 hour ago")
            to: 結束時間 (ISO 8601 格式或相對時間)
            limit: 回傳數量限制 (最大 1000)
            offset: 跳過的筆數
            filter: 額外的篩選條件
            stream_id: 特定 Stream ID
            sort: 排序欄位，如 "timestamp:desc"
            decorate: 是否包含額外欄位資訊

        Returns:
            查詢結果，包含 messages 和 total
        """
        params = {
            "query": query,
            "limit": min(limit, 1000),  # Graylog API 限制
            "offset": offset,
            "decorate": str(decorate).lower(),
        }

        if from_param:
            params["from"] = from_param
        if to:
            params["to"] = to
        if filter:
            params["filter"] = filter
        if stream_id:
            params["stream_id"] = stream_id
        if sort:
            params["sort"] = sort

        response = self._make_request("GET", "search/universal/absolute", params=params)
        return response

    def get_streams(self) -> List[Dict[str, Any]]:
        """取得所有 streams。

        Returns:
            streams 列表
        """
        response = self._make_request("GET", "streams")
        return response.get("streams", [])

    def get_stream_by_id(self, stream_id: str) -> Dict[str, Any]:
        """根據 ID 取得特定 stream。

        Args:
            stream_id: Stream ID

        Returns:
            stream 資訊
        """
        return self._make_request("GET", f"streams/{stream_id}")

    def get_total_message_count(
        self,
        query: str = "*",
        from_param: Optional[str] = None,
        to: Optional[str] = None,
        stream_id: Optional[str] = None,
    ) -> int:
        """取得訊息總數。

        Args:
            query: 查詢語法
            from_param: 開始時間
            to: 結束時間
            stream_id: 特定 Stream ID

        Returns:
            訊息總數
        """
        # 使用 limit=1, offset=0 來取得 count
        params = {
            "query": query,
            "limit": 1,
            "offset": 0,
        }

        if from_param:
            params["from"] = from_param
        if to:
            params["to"] = to
        if stream_id:
            params["stream_id"] = stream_id

        response = self._make_request("GET", "search/universal/absolute", params=params)
        return response.get("total", 0)