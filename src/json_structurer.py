import json
import re
from typing import Dict, List, Any, Optional, Tuple
import logging
from dataclasses import dataclass
from datetime import datetime
import difflib


@dataclass
class StructuringRule:
    """構造化ルール定義"""
    field_name: str
    expected_patterns: List[str] 
    validation_rules: Dict[str, Any]
    natural_language_hint: str 
    

class TextMatcher:
    """テキストマッチング・抽出クラス"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def find_best_match(self, target_text: str, candidates: List[str], 
                       similarity_threshold: float = 0.6) -> Optional[Tuple[str, float]]:
        """
        最も類似したテキストを見つける
        
        Args:
            target_text: 検索対象テキスト
            candidates: 候補テキストリスト
            similarity_threshold: 類似度閾値
            
        Returns:
            (最適マッチテキスト, 類似度) または None
        """
        if not candidates:
            return None
        
        similarities = []
        for candidate in candidates:
            similarity = difflib.SequenceMatcher(None, target_text.lower(), 
                                               candidate.lower()).ratio()
            similarities.append((candidate, similarity))
        
        best_match, best_score = max(similarities, key=lambda x: x[1])
        
        if best_score >= similarity_threshold:
            return best_match, best_score
        
        return None
    
    def extract_by_pattern(self, text: str, pattern: str) -> Optional[str]:
        """正規表現パターンによるテキスト抽出"""
        match = re.search(pattern, text)
        if match:
            return match.group(1) if match.groups() else match.group(0)
        return None
    
    def extract_numeric_value(self, text: str) -> Optional[str]:
        """数値の抽出"""
        pattern = r'[\d,]+\.?\d*'
        match = re.search(pattern, text)
        return match.group(0) if match else None
    
    def extract_date(self, text: str) -> Optional[str]:
        """日付の抽出"""
        date_patterns = [
            r'(\d{4})[/\-年](\d{1,2})[/\-月](\d{1,2})[日]?', 
            r'(\d{1,2})[/\-](\d{1,2})[/\-](\d{4})', 
            r'(\d{4})\.(\d{1,2})\.(\d{1,2})', 
        ]
        
        for pattern in date_patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(0)
        
        return None


class JSONStructurer:
    """JSON構造化メインクラス"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.text_matcher = TextMatcher()
    
    def structure_results(self, ocr_results: List[Dict], checkbox_results: List[Dict],
                         target_structure: Dict[str, Any], 
                         field_hints: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
        """
        OCR結果を指定されたJSON構造に変換
        
        Args:
            ocr_results: OCR検出結果
            checkbox_results: チェックボックス検出結果
            target_structure: 目標JSON構造
            field_hints: フィールドごとの自然言語ヒント
            
        Returns:
            構造化されたJSON
        """
        self.logger.info("JSON構造化を開始")
        
        all_texts = [result["text"] for result in ocr_results]
        all_checkboxes = {i: cb["is_checked"] for i, cb in enumerate(checkbox_results)}
        
        structured_data = self._recursive_structure(
            target_structure, all_texts, all_checkboxes, field_hints or {}
        )
        
        structured_data["_metadata"] = {
            "processing_timestamp": datetime.now().isoformat(),
            "total_texts_processed": len(all_texts),
            "total_checkboxes_processed": len(checkbox_results),
            "structure_completeness": self._calculate_completeness(structured_data)
        }
        
        self.logger.info("JSON構造化完了")
        return structured_data
    
    def _recursive_structure(self, structure: Any, texts: List[str], 
                           checkboxes: Dict[int, bool], 
                           hints: Dict[str, str]) -> Any:
        """再帰的に構造を処理"""
        
        if isinstance(structure, dict):
            result = {}
            for key, value in structure.items():
                if isinstance(value, dict):
                    result[key] = self._recursive_structure(value, texts, checkboxes, hints)
                elif isinstance(value, list):
                    result[key] = self._process_list_structure(key, value, texts, checkboxes, hints)
                else:
                    result[key] = self._extract_field_value(key, value, texts, checkboxes, hints)
            return result
        
        elif isinstance(structure, list):
            return self._process_list_structure("", structure, texts, checkboxes, hints)
        
        else:
            return structure
    
    def _extract_field_value(self, field_name: str, default_value: Any, 
                           texts: List[str], checkboxes: Dict[int, bool],
                           hints: Dict[str, str]) -> Any:
        """フィールド値の抽出"""
        
        if isinstance(default_value, bool):
            return self._extract_checkbox_value(field_name, checkboxes)
        
        hint = hints.get(field_name, "")
        extracted_value = self._extract_text_value(field_name, texts, hint)
        
        return extracted_value if extracted_value is not None else default_value
    
    def _extract_checkbox_value(self, field_name: str, 
                              checkboxes: Dict[int, bool]) -> bool:
        """チェックボックス値の抽出"""
        field_keywords = {
            "国": ["国"],
            "都道府県": ["都道府県", "県"],
            "市町村": ["市町村", "市", "町", "村"],
            "会社": ["会社"],
            "個人": ["個人"],
            "新築": ["新築"],
            "増築": ["増築"],
            "市街化区域": ["市街化区域"],
            "市街化調整区域": ["市街化調整", "調整区域"]
        }
        
        for keyword_list in field_keywords.get(field_name, []):
            pass
        
        return list(checkboxes.values())[0] if checkboxes else False
    
    def _extract_text_value(self, field_name: str, texts: List[str], 
                          hint: str) -> Optional[str]:
        """テキスト値の抽出"""
        
        extraction_rules = {
            "郵便番号": r'\d{3}-\d{4}',
            "電話番号": r'\d{2,4}-\d{2,4}-\d{4}',
            "金額": r'[\d,]+円?',
            "日付": r'\d{4}[/\-年]\d{1,2}[/\-月]\d{1,2}[日]?',
            "番号": r'[A-Z]?\d+',
        }
        
        for text in texts:
            for rule_name, pattern in extraction_rules.items():
                if rule_name in field_name:
                    extracted = self.text_matcher.extract_by_pattern(text, pattern)
                    if extracted:
                        return extracted
        
        field_keywords = self._generate_field_keywords(field_name)
        for keyword in field_keywords:
            match_result = self.text_matcher.find_best_match(keyword, texts, 0.7)
            if match_result:
                return match_result[0]
        
        if hint:
            return self._enhance_with_natural_language(field_name, texts, hint)
        
        return None
    
    def _generate_field_keywords(self, field_name: str) -> List[str]:
        """フィールド名からキーワードを生成"""
        # 基本的なキーワード生成ロジック
        keywords = [field_name]
        
        # 一般的な変換パターン
        keyword_mappings = {
            "会社名": ["会社", "株式会社", "有限会社", "合同会社"],
            "住所": ["住所", "所在地", "番地"],
            "代表者": ["代表", "代表者", "社長", "取締役"],
            "登録番号": ["番号", "登録", "登録番号", "T番号"],
            "金額": ["金額", "料金", "価格", "円"],
            "期日": ["期日", "期限", "締切", "まで"]
        }
        
        for key, values in keyword_mappings.items():
            if key in field_name:
                keywords.extend(values)
        
        return keywords
    
    def _enhance_with_natural_language(self, field_name: str, texts: List[str], 
                                     hint: str) -> Optional[str]:
        """自然言語ヒントによる補完"""
        
        # ヒントから抽出ルールを生成
        if "数字" in hint or "数値" in hint:
            for text in texts:
                numeric = self.text_matcher.extract_numeric_value(text)
                if numeric:
                    return numeric
        
        if "日付" in hint:
            for text in texts:
                date = self.text_matcher.extract_date(text)
                if date:
                    return date
        
        if "形式" in hint:
            format_pattern = self._extract_format_pattern(hint)
            if format_pattern:
                for text in texts:
                    match = self.text_matcher.extract_by_pattern(text, format_pattern)
                    if match:
                        return match
        
        return None
    
    def _extract_format_pattern(self, hint: str) -> Optional[str]:
        """ヒントから正規表現パターンを抽出"""
        if "123-4567" in hint:
            return r'\d{3}-\d{4}'
        elif "T123456789012" in hint:
            return r'T\d{12}'
        
        return None
    
    def _process_list_structure(self, field_name: str, structure: List[Any],
                              texts: List[str], checkboxes: Dict[int, bool],
                              hints: Dict[str, str]) -> List[Any]:
        """リスト構造の処理"""
        
        if not structure:
            return []
        
        template = structure[0] if structure else {}
        
        result = []
        
        if "商品" in field_name or "品目" in field_name:
            for i, text in enumerate(texts):
                if self._is_product_line(text):
                    item = self._recursive_structure(template, [text], {}, hints)
                    result.append(item)
        
        return result if result else [template]  
    
    def _is_product_line(self, text: str) -> bool:
        """テキストが商品行かどうか判定"""
        product_indicators = ["個", "台", "本", "円", "￥"]
        return any(indicator in text for indicator in product_indicators)
    
    def _calculate_completeness(self, data: Dict[str, Any]) -> float:
        """構造化データの完成度を計算"""
        total_fields = 0
        filled_fields = 0
        
        def count_fields(obj):
            nonlocal total_fields, filled_fields
            
            if isinstance(obj, dict):
                for key, value in obj.items():
                    if key.startswith("_"):  
                        continue
                    
                    total_fields += 1
                    
                    if isinstance(value, (dict, list)):
                        count_fields(value)
                    elif value not in [None, "", "○○○○", "000-0000", "△△△△△△△△"]:
                        filled_fields += 1
            
            elif isinstance(obj, list):
                for item in obj:
                    count_fields(item)
        
        count_fields(data)
        
        return filled_fields / total_fields if total_fields > 0 else 0.0
    
    def generate_structure_template(self, sample_texts: List[str]) -> Dict[str, Any]:
        """
        サンプルテキストからJSON構造テンプレートを自動生成
        
        Args:
            sample_texts: サンプルテキストリスト
            
        Returns:
            生成されたJSONテンプレート
        """
        self.logger.info("JSON構造テンプレート自動生成を開始")
        
        detected_fields = {}
        
        for text in sample_texts:
            if re.search(r'\d{3}-\d{4}', text):
                detected_fields["郵便番号"] = "000-0000"
            
            if re.search(r'\d{2,4}-\d{2,4}-\d{4}', text):
                detected_fields["電話番号"] = "000-0000-0000"
            
            if re.search(r'[\d,]+円', text):
                detected_fields["金額"] = "0"
            
            if re.search(r'\d{4}[/\-年]\d{1,2}[/\-月]\d{1,2}', text):
                detected_fields["日付"] = "2023/1/1"
            
            if re.search(r'株式会社|有限会社|合同会社', text):
                detected_fields["会社名"] = "○○○○"
        
        template = {
            "基本情報": detected_fields,
            "処理日時": datetime.now().isoformat()
        }
        
        self.logger.info("JSON構造テンプレート自動生成完了")
        return template 

    def create_auto_structure(self, detected_texts: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        検出されたテキストから自動的にJSON構造を生成
        
        Args:
            detected_texts: OCRで検出されたテキストリスト（辞書形式）
            
        Returns:
            自動生成されたJSON構造
        """
        self.logger.info("自動JSON構造生成を開始")
        
        # テキストのみを抽出
        texts = []
        if isinstance(detected_texts, list):
            for item in detected_texts:
                if isinstance(item, dict) and "text" in item:
                    texts.append(item["text"])
                elif isinstance(item, str):
                    texts.append(item)
        
        # パターン検出
        structure = {"基本情報": {}, "詳細情報": {}}
        field_count = 0
        
        for text in texts:
            if re.search(r'\d{3}-\d{4}', text):
                structure["基本情報"]["郵便番号"] = "000-0000"
                field_count += 1
            
            if re.search(r'\d{2,4}-\d{2,4}-\d{4}', text):
                structure["基本情報"]["電話番号"] = "000-0000-0000"
                field_count += 1
            
            if re.search(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', text):
                structure["基本情報"]["メールアドレス"] = "example@example.com"
                field_count += 1
            
            if re.search(r'株式会社|有限会社|合同会社|Corporation|Inc\.|Ltd\.', text):
                structure["基本情報"]["会社名"] = "○○○○"
                field_count += 1
            
            if re.search(r'[都道府県市区町村]|[0-9]+-[0-9]+-[0-9]+', text):
                structure["基本情報"]["住所"] = "○○県○○市○○"
                field_count += 1
            
            if re.search(r'[\d,]+円|￥[\d,]+|\$[\d,]+', text):
                structure["詳細情報"]["金額"] = "0"
                field_count += 1
            
            if re.search(r'\d{4}[/\-年]\d{1,2}[/\-月]\d{1,2}[日]?', text):
                structure["詳細情報"]["日付"] = "2023/1/1"
                field_count += 1
            
            if re.search(r'[T][0-9]{12}|[A-Z]{2}[0-9]+|ID[:\s]*[A-Za-z0-9]+', text):
                structure["詳細情報"]["登録番号"] = "T000000000000"
                field_count += 1
        
        if field_count < 3:
            structure["基本情報"]["名前"] = "○○○○"
            structure["詳細情報"]["備考"] = "○○○○○○"
        
        structure["選択項目"] = {
            "項目1": False,
            "項目2": False,
            "項目3": False
        }
        
        self.logger.info(f"自動JSON構造生成完了 - {field_count}個のフィールドを検出")
        return structure
    
    def structure_ocr_result(self, ocr_result: Dict[str, Any], 
                           target_structure: Dict[str, Any], 
                           field_hints: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
        """
        OCR結果を指定された構造に基づいて構造化
        
        Args:
            ocr_result: OCR処理結果
            target_structure: 目標構造
            field_hints: フィールドヒント
            
        Returns:
            構造化されたデータ
        """
        self.logger.info("OCR結果の構造化を開始")
        
        detected_texts = ocr_result.get("detected_text", [])
        checkboxes = ocr_result.get("checkboxes", [])
        
        # 従来のstructure_resultsメソッドを呼び出し
        structured_data = self.structure_results(
            detected_texts, checkboxes, target_structure, field_hints
        )
        
        self.logger.info("OCR結果の構造化完了")
        return structured_data
    
    def generate_field_hints(self, sample_texts: List[str]) -> Dict[str, str]:
        """
        サンプルテキストからフィールドヒントを生成
        
        Args:
            sample_texts: サンプルテキストリスト
            
        Returns:
            フィールドヒント辞書
        """
        hints = {}
        
        for text in sample_texts:
            if re.search(r'\d{3}-\d{4}', text):
                hints["郵便番号"] = "3桁-4桁の数字形式（例：123-4567）"
            
            if re.search(r'\d{2,4}-\d{2,4}-\d{4}', text):
                hints["電話番号"] = "市外局番-市内局番-加入者番号形式"
            
            if re.search(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', text):
                hints["メールアドレス"] = "example@domain.com形式"
            
            if re.search(r'[\d,]+円', text):
                hints["金額"] = "数値のみ、円表記可（例：10,000円）"
            
            if re.search(r'\d{4}[/\-年]\d{1,2}[/\-月]\d{1,2}', text):
                hints["日付"] = "YYYY/MM/DD形式または和暦表記"
            
            if re.search(r'株式会社|有限会社|合同会社', text):
                hints["会社名"] = "法人格を含む正式な会社名"
            
            if re.search(r'[T][0-9]{12}', text):
                hints["登録番号"] = "T+12桁の数字形式（インボイス番号等）"
        
        return hints 