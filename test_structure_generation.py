#!/usr/bin/env python3
"""
JSON構造自動生成APIテストスクリプト
新しく実装された /generate-structure エンドポイントをテストします
"""

import requests
import json
import time
import sys
from pathlib import Path

API_BASE_URL = "http://localhost:8000"

def test_structure_generation(image_path: str, analysis_mode: str = "comprehensive"):
    """
    構造生成APIをテストする
    
    Args:
        image_path: テスト画像のパス
        analysis_mode: 分析モード (basic, comprehensive, detailed)
    """
    print(f"=== JSON構造自動生成APIテスト ===")
    print(f"画像: {image_path}")
    print(f"分析モード: {analysis_mode}")
    
    # 1. 構造生成リクエストを送信
    print("\n1. 構造生成リクエストを送信中...")
    
    with open(image_path, 'rb') as f:
        files = {'file': f}
        data = {
            'confidence_threshold': 0.3,
            'analysis_mode': analysis_mode
        }
        
        response = requests.post(f"{API_BASE_URL}/generate-structure", files=files, data=data)
    
    if response.status_code != 200:
        print(f"エラー: {response.status_code} - {response.text}")
        return None
    
    task_info = response.json()
    task_id = task_info['task_id']
    print(f"タスクID: {task_id}")
    print(f"ステータス: {task_info['status']}")
    
    # 2. 処理完了まで待機
    print("\n2. 処理完了を待機中...")
    max_wait = 60  # 最大60秒待機
    wait_time = 0
    
    while wait_time < max_wait:
        result_response = requests.get(f"{API_BASE_URL}/result/{task_id}")
        
        if result_response.status_code != 200:
            print(f"結果取得エラー: {result_response.status_code}")
            return None
        
        result = result_response.json()
        
        if result['status'] == 'completed':
            print("✅ 処理完了!")
            return result
        elif result['status'] == 'failed':
            print(f"❌ 処理失敗: {result.get('error_message', '不明なエラー')}")
            return None
        
        print(f"⏳ 処理中... ({wait_time}秒経過)")
        time.sleep(2)
        wait_time += 2
    
    print("⚠️ タイムアウト: 処理に時間がかかりすぎています")
    return None

def display_generation_results(result: dict):
    """生成結果を表示する"""
    if not result or 'result' not in result:
        print("結果データがありません")
        return
    
    data = result['result']
    
    print("\n=== 生成結果 ===")
    
    # 基本情報
    gen_info = data.get('generation_info', {})
    print(f"ファイル名: {gen_info.get('file_name')}")
    print(f"分析モード: {gen_info.get('analysis_mode')}")
    print(f"検出テキスト数: {gen_info.get('detected_text_count')}")
    print(f"検出フィールド数: {gen_info.get('detected_field_count')}")
    print(f"処理時間: {gen_info.get('processing_time', 0):.2f}秒")
    
    # 生成された構造
    print(f"\n=== 生成されたJSON構造 ===")
    generated_structure = data.get('generated_structure', {})
    print(json.dumps(generated_structure, ensure_ascii=False, indent=2))
    
    # フィールドヒント
    print(f"\n=== フィールドヒント ===")
    field_hints = data.get('field_hints', {})
    for field, hint in field_hints.items():
        print(f"• {field}: {hint}")
    
    # 検出されたパターン
    print(f"\n=== 検出されたパターン ===")
    detected_patterns = data.get('detected_patterns', {})
    for pattern_name, examples in detected_patterns.items():
        print(f"• {pattern_name}: {', '.join(examples)}")
    
    # 内容分析
    print(f"\n=== 文書内容分析 ===")
    content_analysis = data.get('content_analysis', {})
    print(f"文書タイプ: {content_analysis.get('document_type', 'unknown')}")
    print(f"信頼度: {content_analysis.get('confidence', 0):.2f}")
    
    # 構造改善提案
    suggestions = data.get('structure_suggestions', [])
    if suggestions:
        print(f"\n=== 構造改善提案 ===")
        for i, suggestion in enumerate(suggestions, 1):
            print(f"{i}. {suggestion.get('suggestion')}")
            print(f"   詳細: {suggestion.get('details')}")
    
    # 編集指示
    print(f"\n=== 編集指示 ===")
    edit_instructions = data.get('edit_instructions', [])
    for instruction in edit_instructions:
        print(f"• {instruction}")
    
    print(f"\n{data.get('usage_note', '')}")

def save_structure_template(result: dict, output_path: str):
    """生成された構造をテンプレートファイルとして保存"""
    if not result or 'result' not in result:
        return
    
    data = result['result']
    generated_structure = data.get('generated_structure', {})
    field_hints = data.get('field_hints', {})
    
    template_data = {
        "structure": generated_structure,
        "field_hints": field_hints,
        "generation_info": data.get('generation_info', {}),
        "edit_instructions": data.get('edit_instructions', []),
        "detected_patterns": data.get('detected_patterns', {}),
        "usage_note": "このテンプレートは手直し前提で生成されています。実際の用途に合わせて編集してください。"
    }
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(template_data, f, ensure_ascii=False, indent=2)
    
    print(f"\n📁 構造テンプレートを保存しました: {output_path}")

def main():
    """メイン関数"""
    print("JSON構造自動生成APIテストツール")
    print("=" * 50)
    
    # 利用可能な画像ファイルを検索
    current_dir = Path(".")
    image_extensions = [".jpg", ".jpeg", ".png", ".bmp", ".tiff"]
    available_images = []
    
    for ext in image_extensions:
        available_images.extend(current_dir.glob(f"*{ext}"))
        available_images.extend(current_dir.glob(f"*{ext.upper()}"))
    
    if not available_images:
        print("❌ 画像ファイルが見つかりません")
        print("使用方法: python test_structure_generation.py [画像パス] [分析モード]")
        return
    
    # コマンドライン引数を処理
    if len(sys.argv) > 1:
        image_path = sys.argv[1]
        analysis_mode = sys.argv[2] if len(sys.argv) > 2 else "comprehensive"
    else:
        # 最初の利用可能な画像を使用
        image_path = str(available_images[0])
        analysis_mode = "comprehensive"
        print(f"🔍 発見された画像: {image_path}")
    
    if not Path(image_path).exists():
        print(f"❌ 画像ファイルが見つかりません: {image_path}")
        return
    
    # API呼び出し
    print(f"\n🚀 APIサーバー {API_BASE_URL} に接続中...")
    
    try:
        # ヘルスチェック
        health_response = requests.get(f"{API_BASE_URL}/health")
        if health_response.status_code != 200:
            print("❌ APIサーバーに接続できません")
            return
        
        print("✅ APIサーバー接続成功")
        
        # 構造生成テスト
        result = test_structure_generation(image_path, analysis_mode)
        
        if result:
            display_generation_results(result)
            
            # テンプレートファイルを保存
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            template_filename = f"generated_structure_{timestamp}.json"
            save_structure_template(result, template_filename)
            
            print(f"\n✅ テスト完了")
            print(f"📝 このテンプレートを手直しして、実際のOCR処理で使用できます")
        else:
            print("❌ 構造生成に失敗しました")
    
    except requests.exceptions.ConnectionError:
        print(f"❌ APIサーバー {API_BASE_URL} に接続できません")
        print("APIサーバーが起動していることを確認してください: python src/api.py")
    except Exception as e:
        print(f"❌ エラーが発生しました: {e}")

if __name__ == "__main__":
    main() 