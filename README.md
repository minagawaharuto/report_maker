# report_maker

Google 広告（クリエイティブ）のパフォーマンスデータを Google Ads API で取得し、
指定の Excel テンプレートに自動で書き込むツールです。

## 機能

- Google Ads API（GAQL）で広告クリエイティブのパフォーマンスデータを取得
- Excel テンプレートのヘッダー行を読み取り、自動でフィールドマッピング
- テンプレートのセルスタイル・書式を保持したまま出力
- 日付範囲は設定ファイルで柔軟に指定可能

## セットアップ

### 1. 依存ライブラリのインストール

```bash
pip install -r requirements.txt
```

### 2. Google Ads API 認証セットアップ

#### Step 1 - Developer Token の取得
1. Google Ads MCC（管理者アカウント）に `ads.google.com` でサインイン
2. **ツールと設定 → API センター** を開く
3. Developer Token を申請する（テストアカウントはすぐに利用可能）

#### Step 2 - Google Cloud OAuth2 クライアントの作成
1. `console.cloud.google.com` → **APIs & Services → 認証情報**
2. プロジェクトを作成（または既存のものを選択）
3. **有効な API** で「Google Ads API」を有効化
4. **認証情報を作成 → OAuth 2.0 クライアント ID** を選択（種類: デスクトップアプリ）
5. JSON をダウンロード → `client_id` と `client_secret` を控える

#### Step 3 - Refresh Token の生成
```bash
# google-ads ライブラリ付属のスクリプトを使用
python -m pip show google-ads  # インストール確認

# 以下のスクリプトを実行（Webブラウザが開きます）
# https://github.com/googleads/google-ads-python/blob/main/examples/authentication/generate_refresh_token.py
python generate_refresh_token.py --client_id YOUR_CLIENT_ID --client_secret YOUR_CLIENT_SECRET
```

#### Step 4 - google-ads.yaml の作成
プロジェクトルートに `google-ads.yaml` を作成（**絶対にコミットしないこと**）:

```yaml
developer_token: "YOUR_DEVELOPER_TOKEN"
client_id: "YOUR_CLIENT_ID.apps.googleusercontent.com"
client_secret: "YOUR_CLIENT_SECRET"
refresh_token: "YOUR_REFRESH_TOKEN"
# MCC（管理者アカウント）を使用している場合のみ以下を記入
# login_customer_id: "YOUR_MCC_ACCOUNT_ID"
use_proto_plus: true
```

#### Step 5 - 認証テスト
```bash
python -c "from report_maker.auth import get_client; c = get_client(); print('認証OK')"
```

### 3. 設定ファイルの作成

```bash
cp config.example.yaml config.yaml
```

`config.yaml` を編集して顧客IDや日付範囲を設定してください。

### 4. Excel テンプレートの配置

`templates/template.xlsx` を配置してください。

**テンプレートの条件:**
- 1行目がヘッダー行であること
- ヘッダー名は `report_maker/field_map.py` の `FIELD_MAP` に登録済みの名前を使用
- 未登録のヘッダーはスキップされます（警告ログが出ます）

**使用可能な主なヘッダー名:**

| ヘッダー名 | 内容 |
|-----------|------|
| Date / 日付 | 集計日 |
| Campaign / キャンペーン | キャンペーン名 |
| Ad Group / 広告グループ | 広告グループ名 |
| Ad ID / 広告ID | 広告ID |
| Impressions / インプレッション数 | 表示回数 |
| Clicks / クリック数 | クリック数 |
| Cost / 費用 | 費用（円） |
| CTR / クリック率 | クリック率 |
| Conversions / コンバージョン数 | コンバージョン数 |
| CVR / コンバージョン率 | コンバージョン率 |
| Headline 1〜3 / 見出し1〜3 | RSA 見出しテキスト |
| Description 1〜2 / 説明文1〜2 | RSA 説明文テキスト |

完全なリストは `report_maker/field_map.py` を参照してください。

**カスタムヘッダーの追加:**

`config.yaml` の `field_map_overrides` で追加できます:

```yaml
field_map_overrides:
  "動画再生数": "metrics.video_views"
  "ブランド": "campaign.name"
```

## 実行方法

```bash
python -m report_maker.main
# または設定ファイルを指定
python -m report_maker.main --config /path/to/config.yaml
```

出力ファイルは `output/report_YYYYMMDD_HHMMSS.xlsx` に保存されます。

## プロジェクト構成

```
report_maker/
├── google-ads.yaml          # 認証情報（gitignore）
├── config.yaml              # 実行時設定（gitignore）
├── config.example.yaml      # 設定ファイルのサンプル
├── requirements.txt
├── report_maker/
│   ├── main.py              # エントリポイント
│   ├── auth.py              # Google Ads クライアント生成
│   ├── fetcher.py           # GAQL クエリ・データ取得
│   ├── template_engine.py   # テンプレート読み込み・書き込み
│   ├── field_map.py         # ヘッダー ↔ GAQL フィールド対応表
│   └── utils.py             # ユーティリティ
├── templates/               # template.xlsx をここに配置
└── output/                  # 生成レポートの出力先
```
