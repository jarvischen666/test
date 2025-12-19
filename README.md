# Graylog API Client

使用 Python 透過 Token 認證方式與 Graylog API 互動的工具。

## 功能

- 取得 Graylog Alerts
- 查詢 Graylog Logs
- 支援命令列介面

## 安裝

使用 uv 安裝依賴：

```bash
uv venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
uv pip install -e .
```

## 配置

1. 建立環境變數檔案 `.env`：

```env
GRAYLOG_URL=https://your-graylog-server.com
GRAYLOG_TOKEN=your-api-token
GRAYLOG_API_VERSION=api  # 通常為 'api'
```

2. 或直接在程式中傳入參數

## 使用方式

### 命令列介面

```bash
# 取得所有 alerts
graylog-cli alerts

# 取得特定時間範圍的 alerts
graylog-cli alerts --from "2024-01-01T00:00:00.000Z" --to "2024-01-31T23:59:59.999Z"

# 查詢 logs
graylog-cli query --query "level:ERROR" --from "2024-01-01T00:00:00.000Z" --limit 100

# 查詢特定 stream 的 logs
graylog-cli query --query "*" --stream-id "your-stream-id" --limit 50
```

### Python API

```python
from graylog_client import GraylogClient
from datetime import datetime, timedelta

# 建立客戶端
client = GraylogClient(
    url="https://your-graylog-server.com",
    token="your-api-token"
)

# 取得 alerts
alerts = client.get_alerts()
for alert in alerts:
    print(f"Alert: {alert['title']} - {alert['description']}")

# 查詢 logs
logs = client.query_logs(
    query="level:ERROR",
    from_param=(datetime.now() - timedelta(hours=24)).isoformat() + "Z",
    limit=100
)
for log in logs['messages']:
    print(f"{log['timestamp']}: {log['message']}")
```

## API 說明

### GraylogClient 類別

#### 方法

- `get_alerts(from_param=None, to=None, skip=0, limit=100)` - 取得 alerts
- `query_logs(query="*", from_param=None, to=None, limit=100, offset=0, filter=None, stream_id=None)` - 查詢 logs

### 參數說明

- `query`: Graylog 查詢語法（類似 Lucene）
- `from_param`: 開始時間（ISO 8601 格式）
- `to`: 結束時間（ISO 8601 格式）
- `limit`: 回傳數量限制
- `offset`: 跳過的筆數
- `stream_id`: 特定 Stream ID
- `filter`: 額外的篩選條件

## 開發

安裝開發依賴：

```bash
uv pip install -e ".[dev]"
```

執行測試：

```bash
pytest
```

程式碼格式化：

```bash
black graylog_client/
```

型別檢查：

```bash
mypy graylog_client/
```

## 注意事項

1. 確保你的 Graylog API Token 有適當的權限
2. 查詢大量資料時請注意分頁參數的使用
3. 時間格式建議使用 ISO 8601 格式，例如：`2024-01-01T00:00:00.000Z`