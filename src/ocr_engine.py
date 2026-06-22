import cv2
import numpy as np
import easyocr
from PIL import Image, ImageEnhance
from typing import List, Dict, Any, Tuple, Optional, Union
import json
import logging
from dataclasses import dataclass
from skimage import filters, morphology, transform


@dataclass
class OCRResult:
    """OCR結果を格納するデータクラス"""
    bbox: List[List[int]]
    text: str 
    confidence: float 
    

@dataclass
class CheckboxResult:
    """チェックボックス検出結果を格納するデータクラス"""
    bbox: List[int]
    is_checked: bool
    confidence: float


class ImagePreprocessor:
    """画像前処理クラス"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def remove_noise(self, image: np.ndarray) -> np.ndarray:
        """ノイズ除去処理"""
        blurred = cv2.GaussianBlur(image, (3, 3), 0)
        
        kernel = np.ones((2, 2), np.uint8)
        cleaned = cv2.morphologyEx(blurred, cv2.MORPH_CLOSE, kernel)
        
        return cleaned
    
    def adjust_contrast(self, image: np.ndarray, factor: float = 1.5) -> np.ndarray:
        """コントラスト調整"""
        if len(image.shape) == 3:
            yuv = cv2.cvtColor(image, cv2.COLOR_BGR2YUV)
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
            yuv[:, :, 0] = clahe.apply(yuv[:, :, 0])
            result = cv2.cvtColor(yuv, cv2.COLOR_YUV2BGR)
        else:
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
            result = clahe.apply(image)
        
        return result
    
    def correct_skew(self, image: np.ndarray) -> np.ndarray:
        """傾き補正"""
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image.copy()
        
        edges = cv2.Canny(gray, 50, 150, apertureSize=3)
        
        lines = cv2.HoughLines(edges, 1, np.pi/180, threshold=100)
        
        if lines is not None:
            angles = []
            for rho, theta in lines[:, 0]:
                angle = theta * 180 / np.pi
                if abs(angle - 90) < 45:
                    angles.append(angle - 90)
            
            if angles:
                median_angle = np.median(angles)
                
                h, w = image.shape[:2]
                center = (w // 2, h // 2)
                rotation_matrix = cv2.getRotationMatrix2D(center, median_angle, 1.0)
                corrected = cv2.warpAffine(image, rotation_matrix, (w, h), 
                                         flags=cv2.INTER_CUBIC, 
                                         borderMode=cv2.BORDER_REPLICATE)
                return corrected
        
        return image
    
    def preprocess(self, image: np.ndarray) -> np.ndarray:
        """前処理パイプライン実行"""
        self.logger.info("画像前処理を開始")
        
        denoised = self.remove_noise(image)
        
        contrast_adjusted = self.adjust_contrast(denoised)
        
        skew_corrected = self.correct_skew(contrast_adjusted)
        
        self.logger.info("画像前処理を完了")
        return skew_corrected


class CheckboxDetector:
    """チェックボックス検出クラス"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def detect_checkboxes(self, image: np.ndarray) -> List[CheckboxResult]:
        """チェックボックスを検出"""
        self.logger.info("チェックボックス検出を開始")
        
        # グレースケール変換
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image.copy()
        
        _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        
        contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        checkbox_results = []
        
        for contour in contours:
            area = cv2.contourArea(contour)
            if 100 < area < 2000:
                
                epsilon = 0.02 * cv2.arcLength(contour, True)
                approx = cv2.approxPolyDP(contour, epsilon, True)
                
                if len(approx) >= 4:
                    x, y, w, h = cv2.boundingRect(contour)
                    aspect_ratio = w / h
                    
                    if 0.7 <= aspect_ratio <= 1.3:
                        roi = binary[y:y+h, x:x+w]
                        is_checked = self._is_checkbox_checked(roi)
                        
                        checkbox_results.append(CheckboxResult(
                            bbox=[x, y, w, h],
                            is_checked=is_checked,
                            confidence=0.8
                        ))
        
        self.logger.info(f"チェックボックス {len(checkbox_results)}個 検出完了")
        return checkbox_results
    
    def _is_checkbox_checked(self, roi: np.ndarray) -> bool:
        """チェックボックスがチェックされているか判定"""
        total_pixels = roi.size
        black_pixels = np.sum(roi == 0)
        black_ratio = black_pixels / total_pixels
        
        return black_ratio > 0.3


class OCREngine:
    """メインOCRエンジンクラス"""
    
    def __init__(self, languages: List[str] = ['ja', 'en'], gpu: bool = True):
        """
        Args:
            languages: 認識対象言語リスト
            gpu: GPU使用フラグ
        """
        self.logger = logging.getLogger(__name__)
        
        self.reader = easyocr.Reader(languages, gpu=gpu)
        self.preprocessor = ImagePreprocessor()
        self.checkbox_detector = CheckboxDetector()
        
        self.logger.info(f"OCRエンジン初期化完了: 言語={languages}, GPU={gpu}")
    
    def process_image(self, image_path: str, confidence_threshold: float = 0.5) -> Dict[str, Any]:
        """
        画像を処理してOCR結果を返す
        
        Args:
            image_path: 画像ファイルパス
            confidence_threshold: 信頼度閾値
            
        Returns:
            Dict containing OCR results, checkbox results, and metadata
        """
        self.logger.info(f"画像処理開始: {image_path}")
        
        image = cv2.imread(image_path)
        if image is None:
            raise ValueError(f"画像を読み込めませんでした: {image_path}")
        
        preprocessed_image = self.preprocessor.preprocess(image)
        
        ocr_results = self._perform_ocr(preprocessed_image, confidence_threshold)
        
        checkbox_results = self.checkbox_detector.detect_checkboxes(preprocessed_image)
        
        result = {
            "image_path": image_path,
            "ocr_results": [
                {
                    "bbox": result.bbox,
                    "text": result.text,
                    "confidence": result.confidence
                } for result in ocr_results
            ],
            "checkbox_results": [
                {
                    "bbox": result.bbox,
                    "is_checked": result.is_checked,
                    "confidence": result.confidence
                } for result in checkbox_results
            ],
            "total_text_detected": len(ocr_results),
            "total_checkboxes_detected": len(checkbox_results),
            "high_confidence_count": len([r for r in ocr_results if r.confidence >= 0.8])
        }
        
        self.logger.info(f"画像処理完了: テキスト{len(ocr_results)}個, チェックボックス{len(checkbox_results)}個")
        return result
    
    def _perform_ocr(self, image: np.ndarray, confidence_threshold: float) -> List[OCRResult]:
        """EasyOCRでOCR実行"""
        self.logger.info("OCR実行中...")
        
        if len(image.shape) == 3:
            image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        else:
            image_rgb = image
        
        raw_results = self.reader.readtext(image_rgb)
        
        ocr_results = []
        for bbox, text, confidence in raw_results:
            if confidence >= confidence_threshold:
                bbox_int = [[int(x), int(y)] for x, y in bbox]
                
                ocr_results.append(OCRResult(
                    bbox=bbox_int,
                    text=text.strip(),
                    confidence=confidence
                ))
        
        self.logger.info(f"OCR完了: {len(ocr_results)}個のテキスト検出")
        return ocr_results
    
    def enhance_low_confidence_results(self, image_path: str, 
                                     low_confidence_results: List[OCRResult],
                                     enhancement_threshold: float = 0.7) -> List[OCRResult]:
        """
        低信頼度結果に対する処理改善
        
        Args:
            image_path: 原画像パス
            low_confidence_results: 低信頼度結果リスト
            enhancement_threshold: 改善処理を行う信頼度閾値
            
        Returns:
            改善されたOCR結果リスト
        """
        self.logger.info("低信頼度結果の改善処理を開始")
        
        image = cv2.imread(image_path)
        enhanced_results = []
        
        for result in low_confidence_results:
            if result.confidence < enhancement_threshold:
                bbox = result.bbox
                x_coords = [point[0] for point in bbox]
                y_coords = [point[1] for point in bbox]
                
                x_min, x_max = min(x_coords), max(x_coords)
                y_min, y_max = min(y_coords), max(y_coords)
                
                margin = 5
                x_min = max(0, x_min - margin)
                y_min = max(0, y_min - margin)
                x_max = min(image.shape[1], x_max + margin)
                y_max = min(image.shape[0], y_max + margin)
                
                cropped = image[y_min:y_max, x_min:x_max]
                
                enhanced_crop = self._enhance_crop(cropped)
                
                raw_results = self.reader.readtext(enhanced_crop)
                
                if raw_results:
                    best_result = max(raw_results, key=lambda x: x[2])
                    _, text, confidence = best_result
                    
                    enhanced_results.append(OCRResult(
                        bbox=result.bbox,  
                        text=text.strip(),
                        confidence=confidence
                    ))
                else:
                    enhanced_results.append(result)  
            else:
                enhanced_results.append(result)
        
        self.logger.info("低信頼度結果の改善処理完了")
        return enhanced_results
    
    def _enhance_crop(self, crop: np.ndarray) -> np.ndarray:
        """切り出し画像の品質向上処理"""
        h, w = crop.shape[:2]
        resized = cv2.resize(crop, (w * 2, h * 2), interpolation=cv2.INTER_CUBIC)
        
        gamma = 1.2
        gamma_corrected = np.power(resized / 255.0, 1/gamma) * 255
        gamma_corrected = gamma_corrected.astype(np.uint8)
        
        kernel = np.array([[-1,-1,-1], [-1,9,-1], [-1,-1,-1]])
        sharpened = cv2.filter2D(gamma_corrected, -1, kernel)
        
        return sharpened 