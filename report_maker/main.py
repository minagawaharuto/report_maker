"""
report_maker エントリポイント。

使い方:
    python -m report_maker.main
    python -m report_maker.main --config /path/to/config.yaml
"""

import argparse
import logging
import os
import sys

import yaml

from .auth import get_client
from .fetcher import build_query, fetch_ad_performance
from .template_engine import read_template_headers, resolve_fields, write_output
from .utils import ensure_dir, resolve_date_range, setup_logging, stamp_output_path

logger = logging.getLogger(__name__)


def load_config(config_path: str) -> dict:
    if not os.path.exists(config_path):
        print(
            f"エラー: 設定ファイルが見つかりません: {config_path}\n"
            "config.example.yaml を config.yaml にコピーして設定してください。",
            file=sys.stderr,
        )
        sys.exit(1)
    with open(config_path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def main(config_path: str = "config.yaml") -> None:
    config = load_config(config_path)

    # ロギング初期化
    setup_logging(config.get("log_level", "INFO"))
    logger.info("=== report_maker 開始 ===")

    # 設定値の読み取り
    customer_id = str(config["customer_id"])
    date_range_cfg = config.get("date_range", {"preset": "last_30_days"})
    template_path = config.get("template_path", "templates/template.xlsx")
    output_dir = config.get("output_dir", "output/")
    from_resource = config.get("from_resource", "ad_group_ad")
    field_map_overrides = config.get("field_map_overrides") or {}

    # テンプレートの存在確認
    if not os.path.exists(template_path):
        logger.error(
            "テンプレートファイルが見つかりません: %s\n"
            "templates/ フォルダに template.xlsx を配置してください。",
            template_path,
        )
        sys.exit(1)

    # 日付範囲の解決
    date_start, date_end = resolve_date_range(date_range_cfg)
    logger.info("集計期間: %s 〜 %s", date_start, date_end)

    # テンプレートヘッダーの読み取りとフィールド解決
    headers = read_template_headers(template_path)
    gaql_fields, header_to_gaql = resolve_fields(headers, field_map_overrides)

    if not header_to_gaql:
        logger.error(
            "テンプレートの列がひとつも field_map に一致しませんでした。\n"
            "field_map.py または config.yaml の field_map_overrides を確認してください。"
        )
        sys.exit(1)

    # Google Ads API クライアントの初期化
    client = get_client()

    # GAQL クエリの構築とデータ取得
    query = build_query(gaql_fields, date_start, date_end, from_resource)
    rows = fetch_ad_performance(client, customer_id, query, header_to_gaql)

    if not rows:
        logger.warning("取得データが0件でした。期間や顧客IDを確認してください。")

    # 出力ファイルへの書き込み
    ensure_dir(output_dir)
    output_path = stamp_output_path(output_dir)
    write_output(template_path, rows, headers, output_path)

    print(f"\n完了: {output_path}")
    logger.info("=== report_maker 終了 ===")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Google Ads → Excel レポート生成")
    parser.add_argument(
        "--config",
        default="config.yaml",
        help="設定ファイルのパス (デフォルト: config.yaml)",
    )
    args = parser.parse_args()
    main(args.config)
