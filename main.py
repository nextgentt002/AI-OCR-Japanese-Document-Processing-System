import argparse
import json
import logging
import sys
import os
from pathlib import Path
from typing import Dict, Any
from datetime import datetime

if sys.platform == "win32":
    import codecs
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='ignore')
    if hasattr(sys.stderr, 'reconfigure'):
        sys.stderr.reconfigure(encoding='utf-8', errors='ignore')

sys.path.append(str(Path(__file__).parent / "src"))

from src.ocr_engine import OCREngine
from src.json_structurer import JSONStructurer

from tests.test_samples import TestSample1, TestSample2, TestSample3

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('ai_ocr.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class OCRApplication:
    """メインアプリケーションクラス"""
    
    def __init__(self):
        """アプリケーション初期化"""
        self.ocr_engine = None
        self.json_structurer = None
        self.initialize_engines()
    
    def initialize_engines(self):
        """エンジン初期化"""
        logger.info("OCRエンジンを初期化中...")
        
        try:
            self.ocr_engine = OCREngine(languages=["ja", "en"], gpu=True)
            logger.info("GPU対応のOCRエンジンを初期化しました")
        except Exception as e:
            logger.warning(f"GPU初期化に失敗、CPUで再試行: {e}")
            try:
                self.ocr_engine = OCREngine(languages=["ja", "en"], gpu=False)
                logger.info("CPU対応のOCRエンジンを初期化しました")
            except Exception as e2:
                logger.error(f"OCRエンジンの初期化に失敗: {e2}")
                raise
        
        self.json_structurer = JSONStructurer()
        logger.info("JSON構造化エンジンを初期化しました")
    
    def process_image_with_structure(self, image_path: str, 
                                   target_structure: Dict[str, Any],
                                   field_hints: Dict[str, str] = None) -> Dict[str, Any]:
        """
        画像を処理して指定されたJSON構造で結果を返す
        
        Args:
            image_path: 処理対象画像パス
            target_structure: 目標JSON構造
            field_hints: フィールドヒント
            
        Returns:
            構造化された結果
        """
        logger.info(f"画像処理を開始: {image_path}")
        
        ocr_result = self.ocr_engine.process_image(image_path)
        
        structured_result = self.json_structurer.structure_results(
            ocr_result.get("ocr_results", []),
            ocr_result.get("checkbox_results", []),
            target_structure,
            field_hints
        )
        
        final_result = {
            "raw_ocr_result": ocr_result,
            "structured_result": structured_result,
            "processing_summary": {
                "image_path": image_path,
                "total_texts_detected": len(ocr_result.get("ocr_results", [])),
                "total_checkboxes_detected": len(ocr_result.get("checkbox_results", [])),
                "structure_completeness": structured_result.get("_metadata", {}).get("structure_completeness", 0)
            }
        }
        
        logger.info("画像処理完了")
        return final_result
    
    def process_image_with_predefined_structure(self, image_path: str, structure_type: str = "auto"):
        """
        事前定義された構造でOCR処理を実行
        
        Args:
            image_path: 画像ファイルパス
            structure_type: 構造タイプ ("construction", "invoice", "survey", "auto")
        """
        logger.info(f"事前定義構造でのOCR処理を開始: {image_path}, 構造タイプ: {structure_type}")
        
        if not Path(image_path).exists():
            logger.error(f"画像ファイルが見つかりません: {image_path}")
            return None
        
        try:
            logger.info("OCR処理を実行中...")
            ocr_result = self.ocr_engine.process_image(image_path)
            
            if structure_type == "construction":
                target_structure = TestSample1.get_target_structure()
                field_hints = TestSample1.get_field_hints()
                structure_name = "建築申請書"
            elif structure_type == "invoice":
                target_structure = TestSample2.get_target_structure()
                field_hints = TestSample2.get_field_hints()
                structure_name = "請求書"
            elif structure_type == "survey":
                target_structure = TestSample3.get_target_structure()
                field_hints = TestSample3.get_field_hints()
                structure_name = "アンケート"
            else:  # auto
                sample_texts = [r["text"] for r in ocr_result.get("ocr_results", [])]
                target_structure = self.json_structurer.generate_structure_template(sample_texts)
                field_hints = {}
                structure_name = "自動生成"
            
            logger.info(f"JSON構造化を実行中: {structure_name}")
            structured_result = self.json_structurer.structure_results(
                ocr_result.get("ocr_results", []),
                ocr_result.get("checkbox_results", []),
                target_structure,
                field_hints
            )
            
            complete_result = {
                "処理情報": {
                    "画像ファイル": image_path,
                    "処理日時": structured_result.get("_metadata", {}).get("processing_timestamp"),
                    "OCRエンジン": "EasyOCR v1.7.1",
                    "処理モード": "GPU" if self.ocr_engine.reader.gpu else "CPU",
                    "使用構造": structure_name,
                    "構造タイプ": structure_type
                },
                "検出結果": {
                    "検出テキスト数": len(ocr_result.get("ocr_results", [])),
                    "チェックボックス数": len(ocr_result.get("checkbox_results", [])),
                    "高信頼度テキスト数": len([r for r in ocr_result.get("ocr_results", []) if r.get("confidence", 0) >= 0.8]),
                    "構造化完成度": structured_result.get("_metadata", {}).get("structure_completeness", 0)
                },
                "目標構造": target_structure,
                "フィールドヒント": field_hints,
                "OCR生データ": ocr_result,
                "構造化結果": structured_result
            }
            
            print(f"\n■ {image_path} の処理結果 ({structure_name}構造)")
            print(f"  検出テキスト数: {len(ocr_result.get('ocr_results', []))}個")
            print(f"  チェックボックス数: {len(ocr_result.get('checkbox_results', []))}個")
            print(f"  高信頼度テキスト数: {len([r for r in ocr_result.get('ocr_results', []) if r.get('confidence', 0) >= 0.8])}個")
            print(f"  構造化完成度: {structured_result.get('_metadata', {}).get('structure_completeness', 0):.1%}")
            
            if ocr_result.get("ocr_results"):
                print(f"\n■ 検出されたテキスト (上位10件):")
                for i, result in enumerate(ocr_result.get("ocr_results", [])[:10]):
                    confidence = result.get("confidence", 0)
                    text = result.get("text", "")
                    print(f"  {i+1:2d}. [{confidence:.2f}] {text}")
                
                if len(ocr_result.get("ocr_results", [])) > 10:
                    print(f"     ... 他 {len(ocr_result.get('ocr_results', [])) - 10} 個のテキスト")
            
            if ocr_result.get("checkbox_results"):
                print(f"\n■ 検出されたチェックボックス:")
                for i, result in enumerate(ocr_result.get("checkbox_results", [])):
                    is_checked = result.get("is_checked", False)
                    confidence = result.get("confidence", 0)
                    status = "チェック済み" if is_checked else "未チェック"
                    print(f"  {i+1:2d}. [{confidence:.2f}] {status}")
            
            print(f"\n■ 構造化結果 ({structure_name}) - サンプル表示:")
            self._print_dict_sample(structured_result, max_depth=3)
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            image_name = Path(image_path).stem
            result_path = Path(f"structured_result_{structure_type}_{image_name}_{timestamp}.json")
            
            with open(result_path, "w", encoding="utf-8") as f:
                json.dump(complete_result, f, ensure_ascii=False, indent=2)
            
            logger.info(f"構造化結果を保存しました: {result_path}")
            print(f"\n■ 完全な結果が保存されました: {result_path}")
            
            return complete_result
            
        except Exception as e:
            logger.error(f"画像処理でエラー: {e}")
            print(f"エラー: {e}")
            return None
    
    def _print_dict_sample(self, data: Dict[str, Any], max_depth: int = 2, current_depth: int = 0):
        """辞書の内容をサンプル表示（深度制限あり）"""
        if current_depth >= max_depth:
            print("  " * current_depth + "...")
            return
            
        for key, value in list(data.items())[:5]:  # 最初の5項目のみ表示
            indent = "  " * current_depth
            if isinstance(value, dict):
                print(f"{indent}{key}:")
                self._print_dict_sample(value, max_depth, current_depth + 1)
            elif isinstance(value, list) and value:
                print(f"{indent}{key}: [配列 {len(value)}項目]")
                if isinstance(value[0], dict):
                    self._print_dict_sample(value[0], max_depth, current_depth + 1)
            else:
                value_str = str(value)
                if len(value_str) > 50:
                    value_str = value_str[:47] + "..."
                print(f"{indent}{key}: {value_str}")
        
        if len(data) > 5:
            print("  " * current_depth + f"... (他 {len(data) - 5} 項目)")
    
    def start_api_server(self):
        """APIサーバー起動"""
        logger.info("APIサーバーを起動します...")
        
        try:
            import uvicorn
            from src.api import app
            
            uvicorn.run(
                app,
                host="0.0.0.0",
                port=8000,
                log_level="info"
            )
        except ImportError:
            logger.error("uvicornがインストールされていません。以下のコマンドを実行してください: pip install uvicorn")
        except Exception as e:
            logger.error(f"APIサーバー起動でエラー: {e}")


def main():
    """メイン関数"""
    parser = argparse.ArgumentParser(
        description="AI-OCR システム - EasyOCRベースの文書処理システム",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用例:
  python main.py --process image.jpg                           # 自動構造で画像を処理
  python main.py --process image.jpg --structure construction  # 建築申請書構造で処理
  python main.py --process image.jpg --structure invoice       # 請求書構造で処理
  python main.py --process image.jpg --structure survey        # アンケート構造で処理
  python main.py --api                                         # APIサーバーを起動
  python main.py --version                                     # バージョン情報を表示
        """
    )
    
    parser.add_argument("--process", type=str, help="処理対象の画像ファイルパス")
    parser.add_argument("--structure", choices=["auto", "construction", "invoice", "survey"], 
                       default="auto", help="使用する構造タイプ (デフォルト: auto)")
    parser.add_argument("--api", action="store_true", help="APIサーバーを起動します") 
    parser.add_argument("--version", action="store_true", help="バージョン情報を表示します")
    
    args = parser.parse_args()
    
    if args.version:
        print("AI-OCR システム バージョン 1.0.0")
        print("著作権: (c) 2025 AI-OCR Project")
        print("商用利用ライセンス: Apache 2.0")
        return
    
    if not any([args.api, args.process]):
        parser.print_help()
        return
    
    try:
        app = OCRApplication()
        
        if args.api:
            app.start_api_server()
        elif args.process:
            app.process_image_with_predefined_structure(args.process, args.structure)
            
    except KeyboardInterrupt:
        logger.info("処理が中断されました")
    except Exception as e:
        logger.error(f"予期しないエラー: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main() 