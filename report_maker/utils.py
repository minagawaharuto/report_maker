"""ユーティリティ: 日付処理、ロギング、ファイルパス生成。"""

import logging
import os
from datetime import datetime, date, timedelta
from calendar import monthrange


def setup_logging(level: str = "INFO") -> None:
    """アプリケーション全体のログ設定を初期化する。"""
    numeric_level = getattr(logging, level.upper(), logging.INFO)
    logging.basicConfig(
        level=numeric_level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


def resolve_date_range(date_range_config: dict) -> tuple[str, str]:
    """
    config の date_range 設定を (start_date, end_date) の文字列タプルに変換する。

    サポートする preset:
      - last_7_days
      - last_30_days
      - last_month
      - this_month
      - custom (start / end を直接指定)
    """
    preset = date_range_config.get("preset", "last_30_days")
    today = date.today()

    if preset == "last_7_days":
        start = today - timedelta(days=7)
        end = today - timedelta(days=1)
    elif preset == "last_30_days":
        start = today - timedelta(days=30)
        end = today - timedelta(days=1)
    elif preset == "last_month":
        first_of_this_month = today.replace(day=1)
        last_month_end = first_of_this_month - timedelta(days=1)
        last_month_start = last_month_end.replace(day=1)
        start = last_month_start
        end = last_month_end
    elif preset == "this_month":
        start = today.replace(day=1)
        end = today
    elif preset == "custom":
        start_str = date_range_config.get("start")
        end_str = date_range_config.get("end")
        if not start_str or not end_str:
            raise ValueError(
                "date_range.preset が 'custom' の場合は start と end を指定してください"
            )
        return str(start_str), str(end_str)
    else:
        raise ValueError(
            f"不明な date_range.preset: '{preset}'. "
            "有効な値: last_7_days, last_30_days, last_month, this_month, custom"
        )

    return start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d")


def stamp_output_path(output_dir: str, prefix: str = "report") -> str:
    """
    タイムスタンプ付きの出力ファイルパスを生成する。
    例: output/report_20260326_143022.xlsx
    """
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{prefix}_{ts}.xlsx"
    return os.path.join(output_dir, filename)


def ensure_dir(path: str) -> None:
    """ディレクトリが存在しない場合は作成する。"""
    os.makedirs(path, exist_ok=True)
