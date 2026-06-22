#!/usr/bin/env python3
"""
FastAPI OCR Server Startup Script
"""

import uvicorn
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

if __name__ == "__main__":
    print("AI-OCR FastAPI サーバーを開始しています...")
    print("API ドキュメント: http://localhost:8000/docs")
    print("テストインターフェース: http://localhost:8000/test")
    print("ヘルスチェック: http://localhost:8000/health")
    print("メイン画面: http://localhost:8000/")
    print("-" * 50)
    
    uvicorn.run(
        "src.api:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    ) 