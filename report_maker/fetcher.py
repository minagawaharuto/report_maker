"""
Google Ads API からデータを取得するモジュール。

GAQL クエリを動的に構築し、search_stream で結果を取得して
list[dict] 形式に変換して返します。
"""

import logging
import re
from typing import Any

from .field_map import POST_PROCESS, normalize_for_gaql

logger = logging.getLogger(__name__)


def build_query(
    gaql_fields: list[str],
    date_start: str,
    date_end: str,
    from_resource: str = "ad_group_ad",
) -> str:
    """
    GAQL クエリ文字列を動的に構築する。

    Parameters
    ----------
    gaql_fields : list[str]
        SELECT に含める GAQL フィールドパスのリスト
    date_start : str
        開始日 (YYYY-MM-DD)
    date_end : str
        終了日 (YYYY-MM-DD)
    from_resource : str
        FROM 句のリソース名

    Returns
    -------
    str
        GAQL クエリ文字列
    """
    # headlines[0].text などを SELECT 可能な親フィールドに正規化
    select_fields = sorted(set(normalize_for_gaql(f) for f in gaql_fields))

    # 必須フィールドが欠けていれば追加
    required = ["segments.date", "ad_group_ad.ad.id"]
    for req in required:
        if req not in select_fields:
            select_fields.append(req)

    select_clause = ",\n  ".join(select_fields)
    query = (
        f"SELECT\n  {select_clause}\n"
        f"FROM {from_resource}\n"
        f"WHERE segments.date BETWEEN '{date_start}' AND '{date_end}'\n"
        f"  AND ad_group_ad.status != 'REMOVED'\n"
        f"ORDER BY segments.date DESC"
    )
    logger.debug("構築された GAQL クエリ:\n%s", query)
    return query


def _extract_indexed_value(obj: Any, field_path: str) -> Any:
    """
    "ad_group_ad.ad.responsive_search_ad.headlines[0].text" のような
    インデックス付きフィールドパスから値を取り出す。
    """
    # インデックス付きパターンを検出
    index_pattern = re.compile(r"(\w+)\[(\d+)\]")

    parts = field_path.split(".")
    current = obj
    i = 0
    while i < len(parts):
        part = parts[i]
        m = index_pattern.fullmatch(part)
        if m:
            attr_name, idx = m.group(1), int(m.group(2))
            current = getattr(current, attr_name, None)
            if current is None:
                return None
            try:
                current = current[idx]
            except (IndexError, TypeError):
                return None
        else:
            current = getattr(current, part, None)
            if current is None:
                return None
        i += 1
    return current


def _row_to_dict(row, header_to_gaql: dict[str, str]) -> dict[str, Any]:
    """
    API レスポンスの 1 行を {ヘッダー名: 値} の dict に変換する。
    POST_PROCESS の変換も適用する。
    """
    result: dict[str, Any] = {}
    for header, gaql_field in header_to_gaql.items():
        value = _extract_indexed_value(row, gaql_field)

        # repeated フィールド（リスト）の場合は最初の要素のテキストを取得
        if hasattr(value, "__iter__") and not isinstance(value, (str, bytes)):
            try:
                value = list(value)
                value = value[0] if value else None
            except Exception:
                value = None

        # POST_PROCESS 変換（cost_micros など）
        if gaql_field in POST_PROCESS:
            try:
                value = POST_PROCESS[gaql_field](value)
            except Exception:
                value = None

        # proto-plus オブジェクトを Python ネイティブ型に変換
        if hasattr(value, "__class__") and value.__class__.__name__ == "AdTextAsset":
            value = getattr(value, "text", str(value))
        elif hasattr(value, "value"):
            # proto-plus の wrapped value
            value = value.value

        result[header] = value

    return result


def fetch_ad_performance(
    client,
    customer_id: str,
    query: str,
    header_to_gaql: dict[str, str],
) -> list[dict[str, Any]]:
    """
    Google Ads API から広告パフォーマンスデータを取得する。

    Parameters
    ----------
    client : GoogleAdsClient
    customer_id : str
        ハイフンなしの顧客ID
    query : str
        GAQL クエリ文字列
    header_to_gaql : dict[str, str]
        Excel ヘッダー名 → GAQL フィールドパスのマップ

    Returns
    -------
    list[dict]
        各行が {Excel ヘッダー: 値} の dict のリスト
    """
    service = client.get_service("GoogleAdsService")
    # ハイフンを除去
    cid = customer_id.replace("-", "")

    logger.info("Google Ads API へのクエリを実行中 (customer_id: %s)", cid)
    rows_raw = []

    try:
        stream = service.search_stream(customer_id=cid, query=query)
        for batch in stream:
            for row in batch.results:
                rows_raw.append(_row_to_dict(row, header_to_gaql))
    except Exception as exc:
        logger.error("Google Ads API エラー: %s", exc)
        raise

    logger.info("取得した行数: %d", len(rows_raw))
    return rows_raw
