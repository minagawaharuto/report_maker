"""Google Ads API クライアントの生成。"""

import logging
import os

logger = logging.getLogger(__name__)


def get_client(config_path: str = "google-ads.yaml"):
    """
    google-ads.yaml から GoogleAdsClient を生成して返す。

    Parameters
    ----------
    config_path : str
        google-ads.yaml のパス。環境変数 GOOGLE_ADS_CONFIGURATION_FILE_PATH
        が設定されている場合はそちらが優先される。

    Returns
    -------
    GoogleAdsClient
    """
    try:
        from google.ads.googleads.client import GoogleAdsClient
    except ImportError:
        raise ImportError(
            "google-ads ライブラリがインストールされていません。\n"
            "  pip install google-ads"
        )

    # 環境変数が設定されていればそちらを優先
    effective_path = os.environ.get(
        "GOOGLE_ADS_CONFIGURATION_FILE_PATH", config_path
    )

    if not os.path.exists(effective_path):
        raise FileNotFoundError(
            f"google-ads.yaml が見つかりません: {effective_path}\n"
            "README.md の「認証セットアップ」を参照して作成してください。"
        )

    logger.info("Google Ads クライアントを初期化中: %s", effective_path)
    client = GoogleAdsClient.load_from_storage(effective_path, version="v17")
    logger.info("Google Ads クライアントの初期化完了")
    return client
