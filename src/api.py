from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from typing import Dict, List, Any, Optional
import json
import os
import uuid
import logging
from datetime import datetime
import asyncio
from pathlib import Path
import re

from ocr_engine import OCREngine
from json_structurer import JSONStructurer

# Import test samples for structure definitions
try:
    import sys
    sys.path.append(str(Path(__file__).parent.parent))
    from tests.test_samples import TestSample1, TestSample2, TestSample3
except ImportError:
    TestSample1 = TestSample2 = TestSample3 = None

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="AI-OCR API",
    description="EasyOCRを利用した、JSON形式で構造化された文書処理API",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

ocr_engine: Optional[OCREngine] = None
json_structurer: Optional[JSONStructurer] = None
upload_dir = Path("uploads")
results_dir = Path("results")

# 許可されたファイル拡張子
allowed_extensions = {".jpg", ".jpeg", ".png", ".bmp", ".tiff"}

upload_dir.mkdir(exist_ok=True)
results_dir.mkdir(exist_ok=True)

if not (Path("static").exists()):
    Path("static").mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")

class OCRRequest(BaseModel):
    """OCR処理リクエスト"""
    confidence_threshold: float = Field(default=0.5, ge=0.0, le=1.0, description="信頼度閾値")
    enhance_low_confidence: bool = Field(default=True, description="低信頼度結果の改善")
    detect_checkboxes: bool = Field(default=True, description="チェックボックス検出")
    structure_type: str = Field(default="auto", description="構造タイプ (auto, construction, invoice, survey)")

class StructuredProcessRequest(BaseModel):
    """構造化処理リクエスト"""
    structure_type: str = Field(..., description="構造タイプ")
    confidence_threshold: float = Field(default=0.5, ge=0.0, le=1.0)

class ProcessingResult(BaseModel):
    """処理結果"""
    task_id: str
    status: str
    result: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None
    created_at: datetime
    completed_at: Optional[datetime] = None
    file_name: Optional[str] = None

processing_results: Dict[str, ProcessingResult] = {}


@app.on_event("startup")
async def startup_event():
    """アプリケーション起動時の初期化"""
    global ocr_engine, json_structurer
    
    logger.info("AI-OCRサービスを開始しています...")
    
    try:
        ocr_engine = OCREngine(languages=["ja", "en"], gpu=True)
        
        json_structurer = JSONStructurer()
        
        logger.info("AI-OCRサービスが正常に開始されました")
        
    except Exception as e:
        logger.error(f"OCRエンジンの初期化に失敗しました: {e}")
        try:
            ocr_engine = OCREngine(languages=["ja", "en"], gpu=False)
            json_structurer = JSONStructurer()
            logger.info("AI-OCRサービスがCPUモードで開始されました")
        except Exception as e2:
            logger.error(f"CPUモードでのOCRエンジン初期化に失敗しました: {e2}")
            raise


@app.get("/", tags=["Health"])
async def root():
    """ヘルスチェックエンドポイント"""
    return {
        "message": "AI-OCR API",
        "version": "1.0.0",
        "status": "稼働中",
        "timestamp": datetime.now().isoformat(),
        "available_structures": ["auto", "construction", "invoice", "survey"],
        "available_endpoints": [
            "/process - 構造化OCR処理",
            "/ocr/basic - 基本OCR処理",
            "/generate-structure - JSON構造自動生成（手直し前提）",
            "/structures - 利用可能な構造一覧",
            "/result/{task_id} - 処理結果取得"
        ]
    }

@app.get("/health", tags=["Health"])
async def health_check():
    """詳細ヘルスチェック"""
    gpu_available = False
    try:
        if ocr_engine and hasattr(ocr_engine, 'reader') and hasattr(ocr_engine.reader, 'device'):
            gpu_available = 'cuda' in str(ocr_engine.reader.device)
    except:
        gpu_available = False
        
    return {
        "status": "healthy",
        "ocr_engine": "ready" if ocr_engine else "not initialized",
        "json_structurer": "ready" if json_structurer else "not initialized",
        "gpu_available": gpu_available,
        "timestamp": datetime.now().isoformat()
    }

@app.post("/process", tags=["OCR Processing"])
async def process_image(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(..., description="処理対象の画像ファイル"),
    structure_type: str = Form(default="auto", description="構造タイプ"),
    confidence_threshold: float = Form(default=0.5, description="信頼度閾値")
):
    """画像を構造化処理"""
    if not ocr_engine or not json_structurer:
        raise HTTPException(status_code=500, detail="OCRエンジンが初期化されていません")
    
    file_ext = Path(file.filename).suffix.lower()
    if file_ext not in allowed_extensions:
        raise HTTPException(
            status_code=400, 
            detail=f"サポートされていないファイル形式です。対応形式: {', '.join(allowed_extensions)}"
        )
    
    task_id = str(uuid.uuid4())
    
    processing_results[task_id] = ProcessingResult(
        task_id=task_id,
        status="processing",
        created_at=datetime.now(),
        file_name=file.filename
    )
    
    background_tasks.add_task(
        process_structured_task,
        task_id,
        file,
        structure_type,
        confidence_threshold
    )
    
    return {
        "task_id": task_id, 
        "status": "processing",
        "file_name": file.filename,
        "structure_type": structure_type
    }

@app.post("/ocr/basic", tags=["OCR Processing"])
async def process_basic_ocr(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    confidence_threshold: float = Form(default=0.5)
):
    """基本OCR処理（構造化なし）"""
    if not ocr_engine:
        raise HTTPException(status_code=500, detail="OCRエンジンが初期化されていません")
    
    task_id = str(uuid.uuid4())
    
    processing_results[task_id] = ProcessingResult(
        task_id=task_id,
        status="processing",
        created_at=datetime.now(),
        file_name=file.filename
    )
    
    background_tasks.add_task(process_basic_ocr_task, task_id, file, confidence_threshold)
    
    return {"task_id": task_id, "status": "processing"}

@app.post("/generate-structure", tags=["Structure Generation"])
async def generate_structure_from_image(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(..., description="JSON構造を生成する対象の画像ファイル"),
    confidence_threshold: float = Form(default=0.3, description="OCR信頼度閾値（低めに設定）"),
    analysis_mode: str = Form(default="comprehensive", description="分析モード (basic, comprehensive, detailed)")
):
    """
    画像からJSON構造テンプレートを自動生成（手直し前提）
    
    このAPIは以下の処理を行います：
    1. 画像の基本OCR処理
    2. 検出されたテキストパターンの分析
    3. 適切なJSON構造の自動生成
    4. フィールドヒントの生成
    5. 編集用の情報提供
    """
    if not ocr_engine or not json_structurer:
        raise HTTPException(status_code=500, detail="OCRエンジンが初期化されていません")
    
    file_ext = Path(file.filename).suffix.lower()
    if file_ext not in allowed_extensions:
        raise HTTPException(
            status_code=400, 
            detail=f"サポートされていないファイル形式です。対応形式: {', '.join(allowed_extensions)}"
        )
    
    task_id = str(uuid.uuid4())
    
    processing_results[task_id] = ProcessingResult(
        task_id=task_id,
        status="processing",
        created_at=datetime.now(),
        file_name=file.filename
    )
    
    background_tasks.add_task(
        generate_structure_task,
        task_id,
        file,
        confidence_threshold,
        analysis_mode
    )
    
    return {
        "task_id": task_id, 
        "status": "processing",
        "file_name": file.filename,
        "analysis_mode": analysis_mode,
        "message": "JSON構造を自動生成中です。結果は手直し前提で生成されます。"
    }

@app.get("/result/{task_id}", tags=["Results"])
async def get_processing_result(task_id: str):
    """処理結果取得"""
    if task_id not in processing_results:
        raise HTTPException(status_code=404, detail="タスクが見つかりません")
    
    return processing_results[task_id]

@app.get("/results", tags=["Results"])
async def list_all_results():
    """すべての処理結果一覧"""
    return {
        "total_tasks": len(processing_results),
        "results": list(processing_results.values())
    }

@app.delete("/result/{task_id}", tags=["Results"])
async def delete_result(task_id: str):
    """処理結果削除"""
    if task_id not in processing_results:
        raise HTTPException(status_code=404, detail="タスクが見つかりません")
    
    result = processing_results.pop(task_id)
    
    if result.file_name:
        file_path = upload_dir / f"{task_id}_{result.file_name}"
        if file_path.exists():
            file_path.unlink()
    
    return {"message": "結果を削除しました", "task_id": task_id}

@app.get("/structures", tags=["Templates"])
async def get_available_structures():
    """利用可能な構造テンプレート一覧"""
    structures = {
        "auto": {
            "name": "自動生成",
            "description": "画像から自動的に構造を生成"
        },
        "construction": {
            "name": "建築申請書",
            "description": "建築申請書フォームの構造",
            "available": TestSample1 is not None
        },
        "invoice": {
            "name": "請求書",
            "description": "請求書フォームの構造", 
            "available": TestSample2 is not None
        },
        "survey": {
            "name": "アンケート",
            "description": "アンケートフォームの構造",
            "available": TestSample3 is not None
        }
    }
    
    return structures

@app.get("/structure/{structure_type}", tags=["Templates"])
async def get_structure_template(structure_type: str):
    """特定の構造テンプレート取得"""
    if structure_type == "construction" and TestSample1:
        return {
            "structure": TestSample1.get_target_structure(),
            "hints": TestSample1.get_field_hints()
        }
    elif structure_type == "invoice" and TestSample2:
        return {
            "structure": TestSample2.get_target_structure(),
            "hints": TestSample2.get_field_hints()
        }
    elif structure_type == "survey" and TestSample3:
        return {
            "structure": TestSample3.get_target_structure(),
            "hints": TestSample3.get_field_hints()
        }
    elif structure_type == "auto":
        return {
            "structure": "Auto-generated based on detected content",
            "hints": {}
        }
    else:
        raise HTTPException(status_code=404, detail="構造が見つかりません")

@app.get("/test", tags=["Web Interface"])
async def serve_test_interface():
    """テストインターフェースを表示"""
    return FileResponse("static/index.html")

async def process_structured_task(
    task_id: str, 
    file: UploadFile, 
    structure_type: str, 
    confidence_threshold: float
):
    """構造化処理バックグラウンドタスク"""
    try:
        logger.info(f"タスク {task_id} の処理を開始しています...")
        
        file_content = await file.read()
        file_path = upload_dir / f"{task_id}_{file.filename}"
        
        with open(file_path, "wb") as f:
            f.write(file_content)
        
        logger.info(f"ファイルを保存しました: {file_path}")
        
        ocr_result = ocr_engine.process_image(str(file_path), confidence_threshold)
        
        if structure_type == "construction" and TestSample1:
            target_structure = TestSample1.get_target_structure()
            field_hints = TestSample1.get_field_hints()
        elif structure_type == "invoice" and TestSample2:
            target_structure = TestSample2.get_target_structure()
            field_hints = TestSample2.get_field_hints()
        elif structure_type == "survey" and TestSample3:
            target_structure = TestSample3.get_target_structure()
            field_hints = TestSample3.get_field_hints()
        else:
            # auto mode: generate structure from detected text
            target_structure = json_structurer.create_auto_structure(ocr_result.get("detected_text", []))
            field_hints = {}
        
        structured_result = json_structurer.structure_ocr_result(
            ocr_result=ocr_result,
            target_structure=target_structure,
            field_hints=field_hints
        )
        
        final_result = {
            "processing_info": {
                "task_id": task_id,
                "file_name": file.filename,
                "structure_type": structure_type,
                "confidence_threshold": confidence_threshold,
                "processing_time": (datetime.now() - processing_results[task_id].created_at).total_seconds()
            },
            "raw_ocr": ocr_result,
            "structured_data": structured_result
        }
        
        processing_results[task_id].status = "completed"
        processing_results[task_id].result = final_result
        processing_results[task_id].completed_at = datetime.now()
        
        logger.info(f"タスク {task_id} が正常に完了しました")
        
    except Exception as e:
        logger.error(f"タスク {task_id} でエラーが発生しました: {e}")
        processing_results[task_id].status = "failed"
        processing_results[task_id].error_message = str(e)
        processing_results[task_id].completed_at = datetime.now()


async def process_basic_ocr_task(task_id: str, file: UploadFile, confidence_threshold: float):
    """基本OCR処理バックグラウンドタスク"""
    try:
        file_content = await file.read()
        file_path = upload_dir / f"{task_id}_{file.filename}"
        
        with open(file_path, "wb") as f:
            f.write(file_content)
        
        result = ocr_engine.process_image(str(file_path), confidence_threshold)
        
        processing_results[task_id].status = "completed"
        processing_results[task_id].result = result
        processing_results[task_id].completed_at = datetime.now()
        
    except Exception as e:
        processing_results[task_id].status = "failed"
        processing_results[task_id].error_message = str(e)
        processing_results[task_id].completed_at = datetime.now()

async def generate_structure_task(
    task_id: str, 
    file: UploadFile, 
    confidence_threshold: float,
    analysis_mode: str
):
    """JSON構造自動生成バックグラウンドタスク"""
    try:
        logger.info(f"タスク {task_id} のJSON構造生成を開始しています...")
        
        file_content = await file.read()
        file_path = upload_dir / f"{task_id}_{file.filename}"
        
        with open(file_path, "wb") as f:
            f.write(file_content)
        
        logger.info(f"ファイルを保存しました: {file_path}")
        
        # 基本OCR処理（構造化なし）
        ocr_result = ocr_engine.process_image(str(file_path), confidence_threshold)
        detected_texts = ocr_result.get("detected_text", [])
        
        # 検出されたテキストからパターンを分析
        text_list = [item["text"] if isinstance(item, dict) else str(item) for item in detected_texts]
        
        # 自動構造生成
        generated_structure = json_structurer.create_auto_structure(detected_texts)
        field_hints = json_structurer.generate_field_hints(text_list)
        
        # 分析モードに応じて詳細度を調整
        if analysis_mode == "detailed":
            # より詳細な分析
            content_analysis = analyze_document_content(text_list)
            structure_suggestions = suggest_structure_improvements(generated_structure, content_analysis)
        elif analysis_mode == "comprehensive":
            # 標準的な分析
            content_analysis = analyze_document_content(text_list)
            structure_suggestions = []
        else:  # basic
            content_analysis = {"document_type": "unknown", "confidence": 0.5}
            structure_suggestions = []
        
        # 検出されたパターンの詳細情報
        pattern_details = extract_pattern_details(text_list)
        
        # 編集用の情報を追加
        edit_instructions = generate_edit_instructions(generated_structure, pattern_details)
        
        final_result = {
            "generation_info": {
                "task_id": task_id,
                "file_name": file.filename,
                "analysis_mode": analysis_mode,
                "confidence_threshold": confidence_threshold,
                "processing_time": (datetime.now() - processing_results[task_id].created_at).total_seconds(),
                "detected_text_count": len(detected_texts),
                "detected_field_count": count_detected_fields(generated_structure)
            },
            "generated_structure": generated_structure,
            "field_hints": field_hints,
            "detected_patterns": pattern_details,
            "content_analysis": content_analysis,
            "structure_suggestions": structure_suggestions,
            "edit_instructions": edit_instructions,
            "raw_ocr_data": {
                "detected_text": detected_texts,
                "checkboxes": ocr_result.get("checkboxes", []),
                "image_info": ocr_result.get("image_info", {})
            },
            "usage_note": "この構造は手直し前提で生成されています。フィールド名、データ型、構造を用途に応じて編集してください。"
        }
        
        processing_results[task_id].status = "completed"
        processing_results[task_id].result = final_result
        processing_results[task_id].completed_at = datetime.now()
        
        logger.info(f"タスク {task_id} のJSON構造生成が正常に完了しました")
        
    except Exception as e:
        logger.error(f"タスク {task_id} でエラーが発生しました: {e}")
        processing_results[task_id].status = "failed"
        processing_results[task_id].error_message = str(e)
        processing_results[task_id].completed_at = datetime.now()

def analyze_document_content(texts: List[str]) -> Dict[str, Any]:
    """文書内容を分析してタイプを判定"""
    all_text = " ".join(texts).lower()
    
    # 文書タイプのキーワード定義
    document_types = {
        "construction": {
            "keywords": ["建築", "申請", "工事", "着工", "完成", "建築主", "所在地", "用途", "構造"],
            "weight": 1.0
        },
        "invoice": {
            "keywords": ["請求", "金額", "消費税", "合計", "振込", "支払", "税込", "税抜"],
            "weight": 1.2
        },
        "survey": {
            "keywords": ["アンケート", "調査", "満足度", "評価", "回答", "質問", "選択"],
            "weight": 1.0
        },
        "contract": {
            "keywords": ["契約", "署名", "印鑑", "条項", "条件", "当事者", "責任"],
            "weight": 1.1
        },
        "form": {
            "keywords": ["申込", "登録", "記入", "記載", "氏名", "住所", "電話"],
            "weight": 0.8
        }
    }
    
    scores = {}
    for doc_type, config in document_types.items():
        score = sum(1 for keyword in config["keywords"] if keyword in all_text)
        weighted_score = score * config["weight"]
        scores[doc_type] = {
            "score": score,
            "weighted_score": weighted_score,
            "confidence": min(weighted_score / len(config["keywords"]), 1.0)
        }
    
    best_type = max(scores, key=lambda x: scores[x]["weighted_score"])
    best_confidence = scores[best_type]["confidence"]
    
    return {
        "document_type": best_type if best_confidence > 0.3 else "unknown",
        "confidence": best_confidence,
        "all_scores": scores,
        "text_analysis": {
            "total_text_length": len(all_text),
            "detected_numbers": len(re.findall(r'\d+', all_text)),
            "detected_dates": len(re.findall(r'\d{4}[/\-年]\d{1,2}[/\-月]\d{1,2}', all_text)),
            "detected_emails": len(re.findall(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', all_text))
        }
    }

def extract_pattern_details(texts: List[str]) -> Dict[str, List[str]]:
    """テキストからパターンの詳細を抽出"""
    patterns = {
        "郵便番号": r'\d{3}-\d{4}',
        "電話番号": r'\d{2,4}-\d{2,4}-\d{4}',
        "メールアドレス": r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}',
        "金額": r'[\d,]+円|￥[\d,]+|\$[\d,]+',
        "日付": r'\d{4}[/\-年]\d{1,2}[/\-月]\d{1,2}[日]?',
        "登録番号": r'[T][0-9]{12}|[A-Z]{2}[0-9]+',
        "会社名": r'株式会社[^、。\s]+|有限会社[^、。\s]+|合同会社[^、。\s]+',
        "URL": r'https?://[^\s]+',
        "ファックス": r'FAX[:\s]*\d{2,4}-\d{2,4}-\d{4}',
        "時刻": r'\d{1,2}:\d{2}'
    }
    
    results = {}
    all_text = " ".join(texts)
    
    for pattern_name, pattern in patterns.items():
        matches = re.findall(pattern, all_text)
        if matches:
            results[pattern_name] = list(set(matches))  # 重複を除去
    
    return results

def suggest_structure_improvements(structure: Dict[str, Any], content_analysis: Dict[str, Any]) -> List[Dict[str, str]]:
    """構造改善の提案を生成"""
    suggestions = []
    
    doc_type = content_analysis.get("document_type", "unknown")
    
    if doc_type == "invoice":
        suggestions.append({
            "type": "add_section",
            "suggestion": "請求書用のセクション追加",
            "details": "発行者情報、請求先情報、明細項目、金額計算のセクションを追加することを推奨します"
        })
    elif doc_type == "construction":
        suggestions.append({
            "type": "add_section", 
            "suggestion": "建築申請用のセクション追加",
            "details": "申請者情報、建築物情報、用途・構造、面積情報のセクションを追加することを推奨します"
        })
    elif doc_type == "survey":
        suggestions.append({
            "type": "add_section",
            "suggestion": "アンケート用のセクション追加", 
            "details": "回答者情報、質問項目、評価スケール、自由記述のセクションを追加することを推奨します"
        })
    
    # 汎用的な提案
    if content_analysis.get("text_analysis", {}).get("detected_dates", 0) > 0:
        suggestions.append({
            "type": "field_type",
            "suggestion": "日付フィールドの型指定",
            "details": "日付が検出されました。適切な日付形式での入力検証を追加することを推奨します"
        })
    
    if content_analysis.get("text_analysis", {}).get("detected_emails", 0) > 0:
        suggestions.append({
            "type": "field_validation",
            "suggestion": "メールアドレス検証",
            "details": "メールアドレスが検出されました。メール形式の入力検証を追加することを推奨します"
        })
    
    return suggestions

def generate_edit_instructions(structure: Dict[str, Any], pattern_details: Dict[str, List[str]]) -> List[str]:
    """編集用の指示を生成"""
    instructions = [
        "この構造は自動生成されており、手直しが前提です。",
        "フィールド名を実際の用途に合わせて変更してください。",
        "不要なフィールドは削除し、必要なフィールドは追加してください。"
    ]
    
    if pattern_details:
        instructions.append("以下のパターンが検出されました：")
        for pattern_name, examples in pattern_details.items():
            instructions.append(f"  • {pattern_name}: {', '.join(examples[:3])}{'...' if len(examples) > 3 else ''}")
    
    instructions.extend([
        "チェックボックスフィールドは実際の選択項目に変更してください。",
        "セクション構造は文書の論理的な構成に合わせて調整してください。",
        "デフォルト値（○○○○等）は実際のデータに置き換えてください。"
    ])
    
    return instructions

def count_detected_fields(structure: Dict[str, Any]) -> int:
    """検出されたフィールド数をカウント"""
    count = 0
    for key, value in structure.items():
        if isinstance(value, dict):
            count += count_detected_fields(value)
        elif not key.startswith("_"):
            count += 1
    return count

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True) 