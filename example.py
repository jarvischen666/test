"""Graylog API 使用範例。"""

import os
from datetime import datetime, timedelta, timezone
from graylog_client import GraylogClient

def main():
    """示範如何使用 GraylogClient。"""

    # 方式 1: 從環境變數讀取配置
    # 請先設定 .env 檔案或環境變數
    try:
        client = GraylogClient()
    except ValueError as e:
        print(f"配置錯誤: {e}")
        print("請設定 GRAYLOG_URL 和 GRAYLOG_TOKEN 環境變數")
        return

    # 方式 2: 直接傳入參數
    # client = GraylogClient(
    #     url="https://your-graylog-server.com",
    #     token="your-api-token"
    # )

    print("\n=== Graylog API 範例 ===\n")

    # 1. 取得所有 alerts
    print("1. 取得最近 7 天的 alerts:")
    print("-" * 60)
    try:
        from_time = (datetime.now(timezone.utc) - timedelta(days=7)).isoformat().replace("+00:00", "Z")
        alerts = client.get_alerts(from_param=from_time, limit=10)

        if alerts:
            for alert in alerts[:3]:  # 只顯示前 3 個
                print(f"ID: {alert.get('id')}")
                print(f"標題: {alert.get('title')}")
                print(f"描述: {alert.get('description', 'N/A')}")
                print(f"觸發時間: {alert.get('triggered_at', 'N/A')}")
                print("-" * 60)
        else:
            print("沒有找到 alerts")
    except Exception as e:
        print(f"取得 alerts 失敗: {e}")

    # 2. 查詢錯誤級別的 logs
    print("\n\n2. 查詢最近 24 小時的 ERROR 級別 logs:")
    print("-" * 60)
    try:
        from_time = (datetime.now(timezone.utc) - timedelta(hours=24)).isoformat().replace("+00:00", "Z")
        result = client.query_logs(
            query="level:ERROR",
            from_param=from_time,
            limit=10,
            sort="timestamp:desc"
        )

        messages = result.get("messages", [])
        total = result.get("total", 0)

        if messages:
            print(f"找到 {total} 筆 ERROR logs，顯示前 {len(messages)} 筆:\n")
            for msg in messages[:5]:
                message_obj = msg.get("message", {})
                timestamp = message_obj.get("timestamp")
                source = message_obj.get("source", "N/A")
                message_text = message_obj.get("message", "")

                print(f"時間: {timestamp}")
                print(f"來源: {source}")
                print(f"訊息: {message_text[:200]}...")
                print("-" * 60)
        else:
            print("沒有找到 ERROR logs")
    except Exception as e:
        print(f"查詢 logs 失敗: {e}")

    # 3. 查詢特定來源的 logs
    print("\n\n3. 查詢特定來源的 logs:")
    print("-" * 60)
    try:
        # 替換 "your-server-name" 為實際的伺服器名稱
        result = client.query_logs(
            query='source:"your-server-name"',
            from_param="1 hour ago",
            limit=5
        )

        messages = result.get("messages", [])

        if messages:
            for msg in messages:
                message_obj = msg.get("message", {})
                timestamp = message_obj.get("timestamp")
                level = message_obj.get("level", "N/A")
                message_text = message_obj.get("message", "")

                print(f"[{level}] {timestamp}")
                print(f"{message_text[:150]}...")
                print("-" * 60)
        else:
            print("沒有找到來源為 'your-server-name' 的 logs")
            print("請將查詢條件中的 'your-server-name' 替換為實際的來源")
    except Exception as e:
        print(f"查詢失敗: {e}")

    # 4. 取得所有 streams
    print("\n\n4. 取得所有 streams:")
    print("-" * 60)
    try:
        streams = client.get_streams()

        if streams:
            for stream in streams[:5]:  # 只顯示前 5 個
                print(f"ID: {stream.get('id')}")
                print(f"標題: {stream.get('title')}")
                print(f"描述: {stream.get('description', 'N/A')}")
                print(f"狀態: {'啟用' if not stream.get('disabled') else '停用'}")
                print("-" * 60)

            if len(streams) > 5:
                print(f"... 還有 {len(streams) - 5} 個 streams")
        else:
            print("沒有找到 streams")
    except Exception as e:
        print(f"取得 streams 失敗: {e}")

    # 5. 使用特定 stream ID 查詢
    print("\n\n5. 使用特定 stream ID 查詢:")
    print("-" * 60)
    try:
        # 取得第一個 stream 作為範例
        streams = client.get_streams()
        if streams:
            first_stream = streams[0]
            stream_id = first_stream.get("id")
            stream_title = first_stream.get("title")

            print(f"使用 stream '{stream_title}' (ID: {stream_id})")

            # 查詢該 stream 的 logs
            result = client.query_logs(
                query="*",
                from_param="30 minutes ago",
                limit=5,
                stream_id=stream_id
            )

            messages = result.get("messages", [])
            if messages:
                for msg in messages:
                    message_obj = msg.get("message", {})
                    timestamp = message_obj.get("timestamp")
                    message_text = message_obj.get("message", "")

                    print(f"{timestamp}")
                    print(f"{message_text[:100]}...")
                    print("-" * 60)
            else:
                print("這個 stream 沒有最近的 logs")
        else:
            print("沒有可用的 streams")
    except Exception as e:
        print(f"查詢 stream logs 失敗: {e}")

    print("\n\n=== 範例結束 ===")


if __name__ == "__main__":
    main()