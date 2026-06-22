#!/usr/bin/env python3
"""
日本語文書OCRテストスクリプト
画像を処理し、構造化されたJSON結果を出力します
"""

import sys
import json
import asyncio
from pathlib import Path
from datetime import datetime

# src をパスに追加
sys.path.insert(0, str(Path(__file__).parent / "src"))

from ocr_engine import OCREngine
from json_structurer import JSONStructurer
from tests.test_samples import TestSample1, TestSample2, TestSample3


class OCRTester:
    """完全OCRテストシステム"""
    
    def __init__(self):
        self.ocr_engine = None
        self.json_structurer = None
        self.setup_engines()
    
    def setup_engines(self):
        """OCRとJSON構造化エンジンを初期化"""
        print("システムを初期化しています...")
        try:
            # 最初にGPUを試行
            self.ocr_engine = OCREngine(languages=["ja", "en"], gpu=True)
            print("GPU OCRエンジンを初期化しました")
        except Exception as e:
            print(f"GPU初期化に失敗しました。CPUを使用します: {e}")
            self.ocr_engine = OCREngine(languages=["ja", "en"], gpu=False)
        
        self.json_structurer = JSONStructurer()
        print("JSON構造化エンジンを初期化しました")
    
    def process_image_with_structure(self, image_path: str, structure_type: str = "auto", confidence: float = 0.5):
        """指定された構造タイプで画像を処理"""
        print(f"\n=== 画像処理を開始: {image_path} ===")
        print(f"構造タイプ: {structure_type}")
        print(f"信頼度閾値: {confidence}")
        
        ocr_result = self.ocr_engine.process_image(image_path, confidence)
        
        if structure_type == "construction":
            target_structure = TestSample1.get_target_structure()
            field_hints = TestSample1.get_field_hints()
        elif structure_type == "skills":
            target_structure = TestSample2.get_target_structure()
            field_hints = TestSample2.get_field_hints()
        elif structure_type == "survey":
            target_structure = TestSample3.get_target_structure()
            field_hints = TestSample3.get_field_hints()
        else:  # auto モード
            target_structure = self.json_structurer.create_auto_structure(
                ocr_result.get("detected_text", [])
            )
            field_hints = {}
        
        # OCR結果を構造化
        structured_result = self.json_structurer.structure_ocr_result(
            ocr_result=ocr_result,
            target_structure=target_structure,
            field_hints=field_hints
        )
        
        return {
            "処理情報": {
                "画像パス": image_path,
                "構造タイプ": structure_type,
                "信頼度閾値": confidence,
                "処理時刻": datetime.now().isoformat(),
                "検出テキスト数": len(ocr_result.get("detected_text", [])),
                "検出チェックボックス数": len(ocr_result.get("checkboxes", []))
            },
            "生OCR結果": ocr_result,
            "構造化データ": structured_result
        }
    
    def analyze_image_content(self, image_path: str):
        """画像内容を分析して最適な構造タイプを提案"""
        print(f"\n=== 画像内容を分析中: {image_path} ===")
        
        # 分析用の基本OCR（低い閾値）
        ocr_result = self.ocr_engine.process_image(image_path, 0.3)
        detected_texts = [item["text"] for item in ocr_result.get("detected_text", [])]
        all_text = " ".join(detected_texts)
        
        # 内容を分析して構造を提案
        suggestions = []
        
        # 建築・建設フォームのキーワードをチェック
        construction_keywords = ["建築", "申請", "工事", "着工", "完成", "建築主", "所在地", "用途", "構造"]
        construction_score = sum(1 for keyword in construction_keywords if keyword in all_text)
        if construction_score > 0:
            suggestions.append(("construction", construction_score, "建築申請書フォーム"))
        
        # スキル・経験シートのキーワードをチェック
        skills_keywords = ["スキル", "経験", "技術", "プログラミング", "データベース", "フレームワーク", "評価"]
        skills_score = sum(1 for keyword in skills_keywords if keyword in all_text)
        if skills_score > 0:
            suggestions.append(("skills", skills_score, "スキル・経験シート"))
        
        # アンケートのキーワードをチェック
        survey_keywords = ["アンケート", "調査", "満足度", "評価", "回答", "質問", "選択"]
        survey_score = sum(1 for keyword in survey_keywords if keyword in all_text)
        if survey_score > 0:
            suggestions.append(("survey", survey_score, "アンケートフォーム"))
        
        # スコアで並び替え
        suggestions.sort(key=lambda x: x[1], reverse=True)
        
        print("検出されたキーワードに基づく構造提案:")
        for struct_type, score, description in suggestions:
            print(f"  {struct_type}: {score}キーワード - {description}")
        
        best_match = suggestions[0][0] if suggestions else "auto"
        print(f"推奨構造タイプ: {best_match}")
        
        return best_match, suggestions
    
    def save_results(self, results: dict, output_path: str):
        """結果をJSONファイルに保存"""
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
        
        print(f"結果を保存しました: {output_file}")
    
    def print_summary(self, results: dict):
        """OCR結果の概要を表示"""
        print("\n=== 処理結果の概要 ===")
        info = results["処理情報"]
        print(f"画像: {info['画像パス']}")
        print(f"構造タイプ: {info['構造タイプ']}")
        print(f"検出テキスト数: {info['検出テキスト数']}")
        print(f"検出チェックボックス数: {info['検出チェックボックス数']}")
        
        # 検出されたテキストの一部を表示
        detected_texts = results["生OCR結果"].get("detected_text", [])
        if detected_texts:
            print("\n検出されたテキスト（上位5件）:")
            for i, item in enumerate(detected_texts[:5]):
                print(f"  {i+1}. '{item['text']}' (信頼度: {item['confidence']:.2f})")
        
        # 構造化データのキーを表示
        structured = results["構造化データ"]
        if isinstance(structured, dict):
            print(f"\n構造化データのキー: {list(structured.keys())}")


def main():
    """メインテスト関数"""
    print("AI-OCR テストシステム")
    print("=" * 50)
    
    # テスターを初期化
    tester = OCRTester()
    
    # 利用可能な画像ファイルを検索
    current_dir = Path(".")
    image_extensions = [".jpg", ".jpeg", ".png", ".bmp", ".tiff"]
    available_images = []
    
    for ext in image_extensions:
        available_images.extend(current_dir.glob(f"*{ext}"))
        available_images.extend(current_dir.glob(f"*{ext.upper()}"))
    
    if available_images:
        print(f"発見された画像ファイル: {len(available_images)}件")
        for img in available_images:
            print(f"  - {img}")
    else:
        print("画像ファイルが見つかりません")
        print("使用方法: python test_ocr.py [画像パス] [構造タイプ]")
        return
    
    # コマンドライン引数を処理
    if len(sys.argv) > 1:
        image_path = sys.argv[1]
        structure_type = sys.argv[2] if len(sys.argv) > 2 else "auto"
    else:
        # 最初の利用可能な画像を使用
        image_path = str(available_images[0])
        structure_type = "auto"
    
    if not Path(image_path).exists():
        print(f"エラー: 画像ファイルが見つかりません: {image_path}")
        return
    
    # まず内容を分析
    suggested_type, suggestions = tester.analyze_image_content(image_path)
    
    # autoモードの場合は提案されたタイプを使用
    if structure_type == "auto":
        structure_type = suggested_type
    
    # 画像を処理
    results = tester.process_image_with_structure(image_path, structure_type)
    
    # 概要を表示
    tester.print_summary(results)
    
    # 結果を保存
    output_name = f"ocr結果_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    tester.save_results(results, output_name)
    
    print(f"\n=== 処理完了 ===")
    print(f"構造化されたJSONファイル: {output_name}")
    print("API経由でも同様の結果を取得できます")


if __name__ == "__main__":
    main() 