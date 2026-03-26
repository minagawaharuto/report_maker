"""
Excel ヘッダー名 ↔ GAQL フィールドパスの対応辞書。

テンプレートのヘッダー行を読み取り、このマップに基づいて
動的に GAQL クエリを構築します。

新しいヘッダーを追加したい場合は:
1. このファイルに追加する（コードレベルの追加）
2. config.yaml の field_map_overrides に追加する（設定レベルの追加）
"""

# Excel ヘッダー名 → GAQL フィールドパスの対応表
# キー: Excel テンプレートのヘッダー行に記載する列名
# 値: Google Ads API の GAQL フィールドパス
FIELD_MAP: dict[str, str] = {
    # ---- 基本指標 ----
    "Impressions": "metrics.impressions",
    "インプレッション数": "metrics.impressions",
    "Clicks": "metrics.clicks",
    "クリック数": "metrics.clicks",
    "Cost": "metrics.cost_micros",
    "費用": "metrics.cost_micros",
    "CTR": "metrics.ctr",
    "クリック率": "metrics.ctr",
    "Avg. CPC": "metrics.average_cpc",
    "平均CPC": "metrics.average_cpc",
    "CPM": "metrics.average_cpm",
    "平均CPM": "metrics.average_cpm",

    # ---- コンバージョン関連 ----
    "Conversions": "metrics.conversions",
    "コンバージョン数": "metrics.conversions",
    "Conv. Rate": "metrics.conversion_rate",
    "コンバージョン率": "metrics.conversion_rate",
    "CVR": "metrics.conversion_rate",
    "Conv. Value": "metrics.conversions_value",
    "コンバージョン値": "metrics.conversions_value",
    "Cost / Conv.": "metrics.cost_per_conversion",
    "CPA": "metrics.cost_per_conversion",

    # ---- 広告属性 ----
    "Ad ID": "ad_group_ad.ad.id",
    "広告ID": "ad_group_ad.ad.id",
    "Ad Name": "ad_group_ad.ad.name",
    "広告名": "ad_group_ad.ad.name",
    "Ad Status": "ad_group_ad.status",
    "広告ステータス": "ad_group_ad.status",
    "Final URL": "ad_group_ad.ad.final_urls",
    "最終URL": "ad_group_ad.ad.final_urls",

    # ---- レスポンシブ検索広告 (RSA) ----
    "Headline 1": "ad_group_ad.ad.responsive_search_ad.headlines[0].text",
    "見出し1": "ad_group_ad.ad.responsive_search_ad.headlines[0].text",
    "Headline 2": "ad_group_ad.ad.responsive_search_ad.headlines[1].text",
    "見出し2": "ad_group_ad.ad.responsive_search_ad.headlines[1].text",
    "Headline 3": "ad_group_ad.ad.responsive_search_ad.headlines[2].text",
    "見出し3": "ad_group_ad.ad.responsive_search_ad.headlines[2].text",
    "Description 1": "ad_group_ad.ad.responsive_search_ad.descriptions[0].text",
    "説明文1": "ad_group_ad.ad.responsive_search_ad.descriptions[0].text",
    "Description 2": "ad_group_ad.ad.responsive_search_ad.descriptions[1].text",
    "説明文2": "ad_group_ad.ad.responsive_search_ad.descriptions[1].text",

    # ---- レスポンシブディスプレイ広告 (RDA) ----
    "Long Headline": "ad_group_ad.ad.responsive_display_ad.long_headline.text",
    "ロング見出し": "ad_group_ad.ad.responsive_display_ad.long_headline.text",
    "Business Name": "ad_group_ad.ad.responsive_display_ad.business_name",
    "会社名": "ad_group_ad.ad.responsive_display_ad.business_name",

    # ---- セグメント ----
    "Date": "segments.date",
    "日付": "segments.date",
    "Campaign": "campaign.name",
    "キャンペーン": "campaign.name",
    "Campaign ID": "campaign.id",
    "キャンペーンID": "campaign.id",
    "Ad Group": "ad_group.name",
    "広告グループ": "ad_group.name",
    "Ad Group ID": "ad_group.id",
    "広告グループID": "ad_group.id",
}

# 取得後に変換が必要なフィールドのマップ
# Google Ads API はコストを micros (1/1,000,000) 単位で返すため変換が必要
POST_PROCESS: dict[str, callable] = {
    "metrics.cost_micros": lambda v: round(v / 1_000_000, 2) if v else 0.0,
    "metrics.average_cpc": lambda v: round(v / 1_000_000, 2) if v else 0.0,
    "metrics.average_cpm": lambda v: round(v / 1_000_000, 2) if v else 0.0,
    "metrics.cost_per_conversion": lambda v: round(v / 1_000_000, 2) if v else 0.0,
}

# GAQL の SELECT 句に含めるフィールドとして有効なもの
# (headlines[0].text のような index アクセスは SELECT に使えないため、親フィールドに変換)
_GAQL_FIELD_NORMALIZATION: dict[str, str] = {
    "ad_group_ad.ad.responsive_search_ad.headlines[0].text": "ad_group_ad.ad.responsive_search_ad.headlines",
    "ad_group_ad.ad.responsive_search_ad.headlines[1].text": "ad_group_ad.ad.responsive_search_ad.headlines",
    "ad_group_ad.ad.responsive_search_ad.headlines[2].text": "ad_group_ad.ad.responsive_search_ad.headlines",
    "ad_group_ad.ad.responsive_search_ad.descriptions[0].text": "ad_group_ad.ad.responsive_search_ad.descriptions",
    "ad_group_ad.ad.responsive_search_ad.descriptions[1].text": "ad_group_ad.ad.responsive_search_ad.descriptions",
    "ad_group_ad.ad.responsive_display_ad.long_headline.text": "ad_group_ad.ad.responsive_display_ad.long_headline",
}


def normalize_for_gaql(field: str) -> str:
    """GAQL SELECT 句用にフィールドパスを正規化する。"""
    return _GAQL_FIELD_NORMALIZATION.get(field, field)


def get_merged_field_map(overrides: dict[str, str] | None = None) -> dict[str, str]:
    """組み込みマップと config.yaml のオーバーライドをマージして返す。"""
    merged = dict(FIELD_MAP)
    if overrides:
        merged.update(overrides)
    return merged
