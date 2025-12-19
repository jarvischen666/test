"""Command line interface for Graylog client."""

import json
from datetime import datetime, timedelta, timezone
from typing import Optional

import click
from .client import GraylogClient


def format_timestamp(timestamp_str: Optional[str]) -> str:
    """格式化時間戳記。"""
    if not timestamp_str:
        return "N/A"
    try:
        # Graylog API 回傳的時間戳記格式
        dt = datetime.fromisoformat(timestamp_str.replace("Z", "+00:00"))
        return dt.strftime("%Y-%m-%d %H:%M:%S")
    except:
        return timestamp_str


@click.group()
@click.option("--url", envvar="GRAYLOG_URL", help="Graylog server URL")
@click.option("--token", envvar="GRAYLOG_TOKEN", help="Graylog API token")
@click.option("--api-version", default="api", help="API version")
@click.option("--no-verify-ssl", is_flag=True, help="Skip SSL verification")
@click.pass_context
def cli(ctx: click.Context, url: str, token: str, api_version: str, no_verify_ssl: bool) -> None:
    """Graylog API Client - 取得 alerts 和查詢 logs。"""
    ctx.ensure_object(dict)
    try:
        ctx.obj["client"] = GraylogClient(
            url=url,
            token=token,
            api_version=api_version,
            verify_ssl=not no_verify_ssl,
        )
    except Exception as e:
        click.echo(f"錯誤: {str(e)}", err=True)
        ctx.exit(1)


@cli.command()
@click.option("--from", "from_param", help="開始時間 (ISO 8601 格式)")
@click.option("--to", help="結束時間 (ISO 8601 格式)")
@click.option("--limit", default=100, help="回傳數量限制 (預設: 100)")
@click.option("--skip", default=0, help="跳過的筆數 (預設: 0)")
@click.option("--format", "output_format", default="table", type=click.Choice(["table", "json"]), help="輸出格式")
@click.pass_context
def alerts(
    ctx: click.Context,
    from_param: Optional[str],
    to: Optional[str],
    limit: int,
    skip: int,
    output_format: str,
) -> None:
    """取得 Graylog alerts。"""
    client: GraylogClient = ctx.obj["client"]

    try:
        click.echo("正在取得 alerts...")
        alerts = client.get_alerts(
            from_param=from_param,
            to=to,
            limit=limit,
            skip=skip,
        )

        if not alerts:
            click.echo("沒有找到 alerts")
            return

        if output_format == "json":
            click.echo(json.dumps(alerts, indent=2, ensure_ascii=False))
        else:
            # 表格格式
            click.echo(f"\n找到 {len(alerts)} 個 alerts:\n")
            click.echo("-" * 100)
            for alert in alerts:
                click.echo(f"ID: {alert.get('id', 'N/A')}")
                click.echo(f"標題: {alert.get('title', 'N/A')}")
                click.echo(f"描述: {alert.get('description', 'N/A')}")
                click.echo(f"狀態: {alert.get('condition', {}).get('type', 'N/A')}")
                click.echo(f"時間: {format_timestamp(alert.get('triggered_at'))}")
                click.echo("-" * 100)

    except Exception as e:
        click.echo(f"錯誤: {str(e)}", err=True)
        ctx.exit(1)


@cli.command()
@click.option("--query", default="*", help="查詢語法 (預設: *)")
@click.option("--from", "from_param", help="開始時間 (ISO 8601 格式或相對時間如 '1 hour ago')")
@click.option("--to", help="結束時間 (ISO 8601 格式)")
@click.option("--limit", default=100, help="回傳數量限制 (預設: 100)")
@click.option("--offset", default=0, help="跳過的筆數 (預設: 0)")
@click.option("--stream-id", help="特定 Stream ID")
@click.option("--filter", help="額外的篩選條件")
@click.option("--sort", help="排序欄位 (例如: timestamp:desc)")
@click.option("--format", "output_format", default="table", type=click.Choice(["table", "json", "count"]), help="輸出格式")
@click.pass_context
def query(
    ctx: click.Context,
    query: str,
    from_param: Optional[str],
    to: Optional[str],
    limit: int,
    offset: int,
    stream_id: Optional[str],
    filter: Optional[str],
    sort: Optional[str],
    output_format: str,
) -> None:
    """查詢 Graylog logs。"""
    client: GraylogClient = ctx.obj["client"]

    try:
        if output_format == "count":
            click.echo("正在計算訊息總數...")
            count = client.get_total_message_count(
                query=query,
                from_param=from_param,
                to=to,
                stream_id=stream_id,
            )
            click.echo(f"總訊息數: {count}")
            return

        click.echo(f"正在查詢 logs (query: {query})...")
        result = client.query_logs(
            query=query,
            from_param=from_param,
            to=to,
            limit=limit,
            offset=offset,
            stream_id=stream_id,
            filter=filter,
            sort=sort,
        )

        messages = result.get("messages", [])
        total = result.get("total", 0)

        if output_format == "json":
            click.echo(json.dumps(result, indent=2, ensure_ascii=False))
        else:
            # 表格格式
            click.echo(f"\n查詢結果 (顯示 {len(messages)}/{total} 筆):\n")
            click.echo("-" * 120)
            for msg in messages:
                message_obj = msg.get("message", {})
                timestamp = format_timestamp(message_obj.get("timestamp"))
                level = message_obj.get("level", "N/A")
                source = message_obj.get("source", "N/A")
                message_text = str(message_obj.get("message", ""))[:80]
                if len(str(message_obj.get("message", ""))) > 80:
                    message_text += "..."

                click.echo(f"{timestamp} [{level:10}] {source:30} | {message_text}")
            click.echo("-" * 120)
            if total > limit:
                click.echo(f"\n提示: 共有 {total} 筆符合的訊息，使用 --offset 查看更多")

    except Exception as e:
        click.echo(f"錯誤: {str(e)}", err=True)
        ctx.exit(1)


@cli.command()
@click.option("--format", "output_format", default="table", type=click.Choice(["table", "json"]), help="輸出格式")
@click.pass_context
def streams(ctx: click.Context, output_format: str) -> None:
    """列出所有 streams。"""
    client: GraylogClient = ctx.obj["client"]

    try:
        click.echo("正在取得 streams...")
        streams = client.get_streams()

        if output_format == "json":
            click.echo(json.dumps(streams, indent=2, ensure_ascii=False))
        else:
            click.echo(f"\n找到 {len(streams)} 個 streams:\n")
            click.echo("-" * 80)
            for stream in streams:
                click.echo(f"ID: {stream.get('id')}")
                click.echo(f"標題: {stream.get('title')}")
                click.echo(f"描述: {stream.get('description', 'N/A')}")
                click.echo(f"狀態: {'啟用' if stream.get('disabled') is False else '停用'}")
                click.echo("-" * 80)

    except Exception as e:
        click.echo(f"錯誤: {str(e)}", err=True)
        ctx.exit(1)


@cli.command()
@click.option("--query", default="*", help="查詢語法 (預設: *)")
@click.option("--hours", type=int, help="查詢最近 N 小時的訊息")
@click.option("--days", type=int, help="查詢最近 N 天的訊息")
@click.option("--stream-id", help="特定 Stream ID")
@click.pass_context
def recent(
    ctx: click.Context,
    query: str,
    hours: Optional[int],
    days: Optional[int],
    stream_id: Optional[str],
) -> None:
    """查詢最近的 logs。"""
    client: GraylogClient = ctx.obj["client"]

    if hours and days:
        click.echo("錯誤: 不能同時指定 --hours 和 --days", err=True)
        return

    # 計算時間範圍
    now = datetime.now(timezone.utc)
    if hours:
        from_time = (now - timedelta(hours=hours)).isoformat().replace("+00:00", "Z")
        click.echo(f"正在查詢最近 {hours} 小時的 logs...")
    elif days:
        from_time = (now - timedelta(days=days)).isoformat().replace("+00:00", "Z")
        click.echo(f"正在查詢最近 {days} 天的 logs...")
    else:
        from_time = (now - timedelta(hours=1)).isoformat().replace("+00:00", "Z")
        click.echo("正在查詢最近 1 小時的 logs...")

    try:
        result = client.query_logs(
            query=query,
            from_param=from_time,
            limit=100,
            stream_id=stream_id,
        )

        messages = result.get("messages", [])
        total = result.get("total", 0)

        if not messages:
            click.echo("沒有找到符合的訊息")
            return

        click.echo(f"\n找到 {total} 筆符合的訊息 (顯示最近 {len(messages)} 筆):\n")
        click.echo("-" * 120)
        for msg in messages:
            message_obj = msg.get("message", {})
            timestamp = format_timestamp(message_obj.get("timestamp"))
            level = message_obj.get("level", "N/A")
            source = message_obj.get("source", "N/A")
            message_text = str(message_obj.get("message", ""))[:80]
            if len(str(message_obj.get("message", ""))) > 80:
                message_text += "..."

            click.echo(f"{timestamp} [{level:10}] {source:30} | {message_text}")
        click.echo("-" * 120)

    except Exception as e:
        click.echo(f"錯誤: {str(e)}", err=True)
        ctx.exit(1)


def main() -> None:
    """命令列入口點。"""
    cli()


if __name__ == "__main__":
    main()