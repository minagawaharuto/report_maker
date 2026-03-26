"""
Excel テンプレートの読み込みとデータ書き込みを担当するモジュール。

テンプレートのヘッダー行（1行目）を読み取り、
field_map.py のマッピングに基づいて GAQL フィールドを解決します。
取得したデータをテンプレートのスタイルを保持したまま2行目以降に書き込みます。
"""

import logging
import shutil
from typing import Any

import openpyxl

from .field_map import get_merged_field_map

logger = logging.getLogger(__name__)


def read_template_headers(template_path: str) -> list[str]:
    """
    Excel テンプレートの1行目からヘッダー名のリストを取得する。

    空白セルはスキップします。

    Parameters
    ----------
    template_path : str
        template.xlsx のパス

    Returns
    -------
    list[str]
        ヘッダー名のリスト（列順）
    """
    wb = openpyxl.load_workbook(template_path, read_only=True, data_only=True)
    ws = wb.active
    headers = []
    for cell in next(ws.iter_rows(min_row=1, max_row=1)):
        val = cell.value
        if val is not None and str(val).strip():
            headers.append(str(val).strip())
    wb.close()
    logger.info("テンプレートから %d 列のヘッダーを読み取りました: %s", len(headers), headers)
    return headers


def resolve_fields(
    headers: list[str],
    overrides: dict[str, str] | None = None,
) -> tuple[list[str], dict[str, str]]:
    """
    Excel ヘッダーを GAQL フィールドパスに解決する。

    未認識のヘッダーは WARNING を出してスキップします。

    Parameters
    ----------
    headers : list[str]
        テンプレートのヘッダー名リスト
    overrides : dict[str, str] | None
        config.yaml の field_map_overrides

    Returns
    -------
    tuple[list[str], dict[str, str]]
        - gaql_fields: GAQL SELECT 用フィールドパスリスト（重複なし）
        - header_to_gaql: {ヘッダー名: GAQLフィールドパス} のマップ
    """
    field_map = get_merged_field_map(overrides)
    # 大文字小文字・前後空白を無視したルックアップ用に正規化
    normalized_map = {k.strip().lower(): v for k, v in field_map.items()}

    header_to_gaql: dict[str, str] = {}
    for header in headers:
        gaql_field = normalized_map.get(header.strip().lower())
        if gaql_field:
            header_to_gaql[header] = gaql_field
        else:
            logger.warning(
                "ヘッダー '%s' は field_map に登録されていません。この列はスキップされます。"
                " config.yaml の field_map_overrides で追加できます。",
                header,
            )

    gaql_fields = list(set(header_to_gaql.values()))
    logger.info(
        "マッピング済みヘッダー: %d / %d 列", len(header_to_gaql), len(headers)
    )
    return gaql_fields, header_to_gaql


def write_output(
    template_path: str,
    rows: list[dict[str, Any]],
    headers: list[str],
    output_path: str,
) -> None:
    """
    テンプレートをコピーし、データ行を2行目以降に書き込んで保存する。

    テンプレートのセルスタイル・書式・マージセルは保持されます。

    Parameters
    ----------
    template_path : str
        元テンプレートファイルのパス
    rows : list[dict]
        {Excel ヘッダー: 値} の dict のリスト
    headers : list[str]
        テンプレートの全ヘッダーリスト（列順を保持するため）
    output_path : str
        出力ファイルのパス
    """
    # テンプレートをコピーしてスタイルを保持
    shutil.copy2(template_path, output_path)
    wb = openpyxl.load_workbook(output_path)
    ws = wb.active

    # ヘッダー行（1行目）のどの列に何が入るかをインデックスで把握
    header_col_index: dict[str, int] = {}
    for col_idx, cell in enumerate(
        next(ws.iter_rows(min_row=1, max_row=1)), start=1
    ):
        val = cell.value
        if val is not None and str(val).strip():
            header_col_index[str(val).strip()] = col_idx

    # 2行目からデータを書き込む
    for row_idx, row_data in enumerate(rows, start=2):
        for header, col_idx in header_col_index.items():
            value = row_data.get(header)
            ws.cell(row=row_idx, column=col_idx, value=value)

    wb.save(output_path)
    wb.close()
    logger.info("レポートを保存しました: %s (%d 行)", output_path, len(rows))
