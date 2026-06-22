# AI-OCR｜日本語文書処理システム

EasyOCR をベースにした日本語文書向けの OCR システムです。画像から文字を読み取るだけでなく、チェックボックスの検出や前処理による精度改善を行い、結果を構造化された JSON として出力します。建築申請書・請求書・アンケートなど、業務でよく使われる帳票の処理を想定しています。

## 主な特徴

### OCR の基本機能
- **日本語・英語の認識**：`["ja", "en"]` の混在テキストに対応
- **チェックボックス検出**：帳票内のチェック欄を見つけ、チェック済み／未チェックを判定
- **前処理による精度改善**：ノイズ除去、コントラスト強化、傾き補正を自動で適用
- **GPU / CPU の自動切り替え**：GPU が使えない環境では自動的に CPU 処理へフォールバック

### 構造化出力
- **JSON への整形**：OCR の結果を、あらかじめ決めた JSON 構造に当てはめて出力
- **複数の帳票タイプに対応**：建築申請書・請求書・アンケート、および自動生成構造
- **構造の自動生成**：読み取った内容から JSON のひな形を自動で作成（手直し前提）
- **フィールドヒント**：自然言語のヒントを与えることで、項目の抽出精度を高められます

### API・インターフェース
- **FastAPI による REST API**：バックグラウンド処理に対応した Web API
- **Web インターフェース**：ブラウザから試せるアップロード用画面を同梱
- **処理状況のポーリング**：タスク ID を使って処理結果を取得

## ディレクトリ構成

```
AI-OCR/
├── src/                       # コア処理
│   ├── ocr_engine.py          # OCR エンジン本体
│   ├── json_structurer.py     # JSON 構造化
│   └── api.py                 # FastAPI サービス
├── tests/
│   └── test_samples.py        # 帳票ごとの構造定義（サンプル）
├── static/
│   └── index.html             # テスト用 Web 画面
├── main.py                    # コマンドラインから実行するエントリーポイント
├── start_api.py               # API サーバー起動スクリプト
├── test_ocr.py                # OCR の動作確認スクリプト
├── test_structure_generation.py  # 構造自動生成の動作確認スクリプト
├── requirements.txt           # 依存パッケージ
├── README.md                  # 本ファイル
├── LICENSES.md                # 依存パッケージのライセンス情報
└── USAGE.md                   # 詳しい使い方
```

## セットアップと実行

### 1. インストール

```bash
pip install -r requirements.txt

# Windows のコマンドプロンプトで文字化けする場合は文字コードを UTF-8 に
chcp 65001
```

### 2. コマンドラインから使う

```bash
# 自動構造で処理
python main.py --process image.jpg

# 建築申請書の構造で処理
python main.py --process image.jpg --structure construction

# 請求書の構造で処理
python main.py --process image.jpg --structure invoice

# アンケートの構造で処理
python main.py --process image.jpg --structure survey
```

### 3. API サーバーを起動する

```bash
python start_api.py
```

起動後、以下にアクセスできます。

- テスト用画面：http://localhost:8000/test
- API ドキュメント（Swagger UI）：http://localhost:8000/docs

### 4. 動作確認スクリプト

```bash
python test_ocr.py image.jpg
python test_ocr.py image.jpg skills
```

## API の使い方

### 文書をアップロードして処理する

```bash
curl -X POST "http://localhost:8000/process" \
     -F "file=@document.jpg" \
     -F "structure_type=construction" \
     -F "confidence_threshold=0.5"
```

### 処理結果を取得する

```bash
curl "http://localhost:8000/result/{task_id}"
```

### 指定できる構造タイプ

| タイプ | 内容 |
| --- | --- |
| `auto` | 内容から構造を自動判定 |
| `construction` | 建築・建設の申請書 |
| `invoice` | 請求書 |
| `survey` | アンケート・質問票 |

## 対応する帳票タイプ

### 1. 建築・建設の申請書
- 申請日・完成予定などのスケジュール
- 建築主の情報と区分
- 所在地・地域指定
- 工事種別のチェック欄（新築・改築・増築）
- 床面積の計算や建築仕様

### 2. 請求書
- 発行者の情報
- 請求先の情報
- 明細項目
- 金額の計算

### 3. アンケート・質問票
- 回答者の情報
- 設問番号と選択肢
- 複数選択・評価スケールの回答
- 満足度の評価
- 自由記述

## JSON 出力の構造

処理結果は、おおむね以下の形の JSON で返ります。

```json
{
  "処理情報": {
    "画像ファイル": "document.jpg",
    "処理日時": "2025-01-01T12:00:00",
    "OCRエンジン": "EasyOCR v1.7.1",
    "処理モード": "GPU",
    "使用構造": "建築申請書",
    "構造タイプ": "construction"
  },
  "検出結果": {
    "検出テキスト数": 25,
    "チェックボックス数": 4,
    "高信頼度テキスト数": 18,
    "構造化完成度": 0.85
  },
  "目標構造": { },
  "フィールドヒント": { },
  "OCR生データ": { },
  "構造化結果": { }
}
```

## 設定項目

### OCR エンジン
- **言語**：`["ja", "en"]`（日本語・英語）
- **GPU 利用**：自動検出し、使えなければ CPU にフォールバック
- **信頼度のしきい値**：0.0〜1.0（デフォルト 0.5）
- **前処理**：ノイズ除去・強化の有無を設定可能

### JSON 構造化
- **フィールドヒント**：抽出を助ける自然言語の説明
- **自動構造生成**：内容に応じた構造の動的生成
- **検証**：構造との適合チェック
- **カスタムテンプレート**：独自の帳票構造を定義可能

## 処理の流れ

### 構造化 OCR 処理

```
リクエスト受付 → ファイル保存 → 前処理 → OCR 実行 →
チェックボックス検出 → 構造選択 → JSON 構造化 → 結果返却
```

### 構造の自動生成

```
画像アップロード → 基本 OCR 処理 → パターン分析 →
文書タイプ判定 → 構造の自動生成 → フィールドヒント生成 →
編集指示の生成 → 結果返却
```

自動生成された構造は **手直しすることを前提** にしています。郵便番号・電話番号・金額などのパターンを検出し、項目名やデータ型を用途に合わせて編集できるよう、編集ガイドも合わせて返します。

## 高度な機能

### 前処理パイプライン
1. **ノイズ除去**：ガウシアンブラーとモルフォロジー演算
2. **コントラスト強化**：CLAHE（適応的ヒストグラム平坦化）
3. **傾き補正**：ハフ変換による直線検出と回転補正
4. **解像度の最適化**：OCR に適したサイズへ自動スケーリング

### チェックボックス検出
- 輪郭ベースの検出（アスペクト比でフィルタリング）
- 塗りつぶし量からチェック済み／未チェックを判定
- フォーム項目との位置関係を考慮
- 検出結果に信頼度スコアを付与

### エラーハンドリング
- 処理に失敗しても可能な範囲で結果を返す
- 詳細なログ出力
- 各処理段階での検証

## 構造自動生成 API

```
POST /generate-structure
```

画像から JSON 構造のひな形を自動生成します。

**パラメータ**
- `file`：画像ファイル
- `confidence_threshold`：OCR の信頼度しきい値（デフォルト 0.3）
- `analysis_mode`：分析モード
  - `basic`：基本分析
  - `comprehensive`：標準分析（デフォルト）
  - `detailed`：詳細分析（構造改善の提案を含む）

**レスポンス例**

```json
{
  "generation_info": {
    "task_id": "uuid",
    "file_name": "document.jpg",
    "analysis_mode": "comprehensive",
    "detected_text_count": 25,
    "detected_field_count": 8
  },
  "generated_structure": {
    "基本情報": {
      "会社名": "○○○○",
      "郵便番号": "000-0000",
      "電話番号": "000-0000-0000"
    },
    "選択項目": {
      "項目1": false,
      "項目2": false
    }
  },
  "field_hints": {
    "郵便番号": "3桁-4桁の数字形式（例：123-4567）",
    "電話番号": "市外局番-市内局番-加入者番号形式"
  },
  "usage_note": "この構造は手直し前提で生成されています。項目名・データ型・構造を用途に応じて編集してください。"
}
```

## 動作環境の目安

- **メモリ**：4GB 以上（GPU 利用時は 8GB 以上を推奨）
- **ストレージ**：モデル用に 2GB 以上の空き容量
- **CPU**：マルチコアを推奨
- **GPU**：CUDA 対応 GPU があれば高速に処理できます（任意）

### 精度を上げるコツ
- GPU が使える環境では GPU を利用する
- 文書の品質に合わせて信頼度しきい値を調整する
- 照明・解像度を整えてから読み取る
- まとめて処理する場合はバッチ処理を活用する

## トラブルシューティング

| 症状 | 対処 |
| --- | --- |
| GPU の初期化に失敗する | 自動的に CPU 処理へ切り替わります。そのまま利用できます |
| OCR の精度が低い | 信頼度しきい値の調整、または画像品質の改善を試してください |
| 依存パッケージが足りない | `pip install -r requirements.txt` を実行してください |
| ポートが使用中 | `start_api.py` のポート設定を変更するか、既存プロセスを終了してください |

## 連携の例

### Python から使う

```python
from src.ocr_engine import OCREngine
from src.json_structurer import JSONStructurer

ocr = OCREngine(languages=["ja", "en"])
structurer = JSONStructurer()

ocr_result = ocr.process_image("document.jpg")
structured = structurer.structure_results(
    ocr_result.get("ocr_results", []),
    ocr_result.get("checkbox_results", []),
    target_structure,
    field_hints,
)
```

### REST API から使う（JavaScript）

```javascript
const formData = new FormData();
formData.append('file', fileInput.files[0]);
formData.append('structure_type', 'construction');

fetch('/process', { method: 'POST', body: formData })
  .then(response => response.json())
  .then(data => pollForResults(data.task_id));
```

## ライセンス

依存パッケージはいずれも商用利用が可能なライセンスです。

- **EasyOCR**：Apache 2.0
- **OpenCV**：Apache 2.0
- **FastAPI**：MIT
- **PyTorch**：BSD-3-Clause

詳細は [LICENSES.md](LICENSES.md) を参照してください。

## ドキュメント

- **API ドキュメント**：サーバー起動中に `/docs` で確認できます
- **詳しい使い方**：[USAGE.md](USAGE.md)
- **構造定義のサンプル**：[tests/test_samples.py](tests/test_samples.py)

---

業務文書・帳票の処理を想定したシステムです。読み取り精度を高めるため、文書はできるだけ明るく、まっすぐな向きで、高解像度の画像を用意することをおすすめします。
