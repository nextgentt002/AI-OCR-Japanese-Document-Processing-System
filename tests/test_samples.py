"""
Test Samples for OCR Structure Definitions
Japanese Document Forms Testing
"""

from typing import Dict, Any, List


class TestSample1:
    """Construction/Building Application Form - Based on Japanese administrative forms"""
    
    @staticmethod
    def get_target_structure() -> Dict[str, Any]:
        return {
            "document_type": "建築申請書",
            "document_info": {
                "title": "",
                "form_number": "",
                "page_number": ""
            },
            "applicant_info": {
                "completion_date": {
                    "year": "",
                    "month": "", 
                    "day": ""
                },
                "construction_date": {
                    "year": "",
                    "month": "",
                    "day": ""
                },
                "building_owner": {
                    "type": "",  # 個人/都道府県/市町村
                    "category": "",  # 会社/会社でない団体/個人
                    "capital_range": ""
                }
            },
            "location_info": {
                "address": "",
                "city_planning": {
                    "area_type": "",  # 市街化区域/非指定都市計画区域等
                    "district": ""
                }
            },
            "construction_details": {
                "type": [],  # 新築/増築/改築等
                "purpose": "",
                "building_info": {
                    "name": "",
                    "structure": "",
                    "usage": {
                        "primary": "",
                        "secondary": "",
                        "other": ""
                    },
                    "construction_period": {
                        "start_month": "",
                        "start_day": "",
                        "end_month": "",  
                        "end_day": ""
                    },
                    "floor_area": {
                        "total": "",
                        "floors": []
                    }
                }
            },
            "checkboxes": {
                "building_owner_type": [],
                "capital_range": [],
                "area_classification": [],
                "construction_type": []
            }
        }
    
    @staticmethod
    def get_field_hints() -> Dict[str, str]:
        return {
            "completion_date": "着工予定日の年月日を抽出",
            "construction_date": "工事完了予定日の年月日を抽出", 
            "building_owner": "建築主の種別を判定",
            "address": "建築地の住所を抽出",
            "construction_type": "新築・増築・改築等の工事種別を判定",
            "purpose": "工事の内容・目的を抽出",
            "building_name": "建築物の名称を抽出",
            "structure": "建築構造（鉄筋コンクリート造等）を抽出",
            "usage": "建築物の用途を抽出",
            "floor_area": "床面積の数値を抽出",
            "checkboxes": "チェックボックスの選択状態を判定"
        }


class TestSample2:
    """Skills/Experience Sheet - Based on technical skill evaluation forms"""
    
    @staticmethod
    def get_target_structure() -> Dict[str, Any]:
        return {
            "document_type": "スキルシート",
            "header_info": {
                "title": "",
                "form_type": "",
                "evaluation_period": ""
            },
            "personal_info": {
                "name": "",
                "department": "",
                "position": "",
                "evaluation_date": ""
            },
            "skills_section": {
                "technical_skills": [],
                "experience_items": [],
                "skill_categories": {
                    "programming": [],
                    "frameworks": [],
                    "databases": [], 
                    "tools": [],
                    "languages": []
                }
            },
            "experience_details": [
                {
                    "period": "",
                    "project_name": "",
                    "role": "",
                    "technologies": [],
                    "description": "",
                    "evaluation_scores": {
                        "technical": "",
                        "communication": "",
                        "leadership": "",
                        "problem_solving": ""
                    }
                }
            ],
            "ratings_matrix": {
                "skills": [],
                "proficiency_levels": [],
                "experience_years": []
            },
            "checkboxes": {
                "skill_certifications": [],
                "experience_levels": [],
                "technology_familiarity": []
            }
        }
    
    @staticmethod
    def get_field_hints() -> Dict[str, str]:
        return {
            "name": "名前・氏名を抽出",
            "department": "所属部署を抽出", 
            "position": "役職・ポジションを抽出",
            "technical_skills": "技術スキル一覧を抽出",
            "programming_languages": "プログラミング言語のリストを抽出",
            "frameworks": "フレームワーク・ライブラリを抽出",
            "databases": "データベース関連技術を抽出",
            "experience_years": "経験年数の数値を抽出",
            "project_experience": "プロジェクト経験の詳細を抽出",
            "evaluation_scores": "評価点数・レベルを抽出",
            "certifications": "資格・認定の情報を抽出",
            "checkboxes": "スキルレベル・経験のチェック状況を判定"
        }


class TestSample3:
    """Survey/Questionnaire Form - Based on evaluation and feedback forms"""
    
    @staticmethod
    def get_target_structure() -> Dict[str, Any]:
        return {
            "document_type": "アンケート調査票",
            "survey_info": {
                "title": "",
                "survey_id": "",
                "date": "",
                "respondent_info": {
                    "id": "",
                    "category": "",
                    "department": ""
                }
            },
            "questions": [
                {
                    "question_number": "",
                    "question_text": "",
                    "question_type": "",  # single_choice/multiple_choice/text/rating
                    "response": {
                        "selected_options": [],
                        "text_response": "",
                        "rating_score": ""
                    }
                }
            ],
            "satisfaction_ratings": {
                "overall_satisfaction": "",
                "specific_aspects": [
                    {
                        "aspect": "",
                        "rating": "",
                        "comments": ""
                    }
                ]
            },
            "multiple_choice_sections": [
                {
                    "section_title": "",
                    "options": [],
                    "selected": [],
                    "other_specify": ""
                }
            ],
            "open_ended_responses": [
                {
                    "question": "",
                    "response": ""
                }
            ],
            "checkboxes": {
                "satisfaction_levels": [],
                "preference_selections": [],
                "agreement_scales": [],
                "demographic_choices": []
            }
        }
    
    @staticmethod
    def get_field_hints() -> Dict[str, str]:
        return {
            "survey_title": "アンケートのタイトルを抽出",
            "respondent_id": "回答者ID・番号を抽出",
            "question_numbers": "質問番号（1., 2., Q1等）を抽出",
            "question_text": "質問文・設問内容を抽出", 
            "multiple_choice": "選択肢の一覧を抽出",
            "selected_options": "選択された回答を判定",
            "rating_scales": "評価尺度（1-5段階等）の数値を抽出",
            "satisfaction_ratings": "満足度評価の回答を抽出",
            "text_responses": "自由記述回答を抽出",
            "demographic_info": "属性情報（年齢・性別等）を抽出",
            "agreement_scale": "同意度（強く同意・同意等）を判定",
            "frequency_scale": "頻度（よくある・時々等）を判定",
            "checkboxes": "チェックボックス・ラジオボタンの選択状態を判定"
        }


# Test utility functions
def get_all_test_samples():
    """Get all available test samples"""
    return {
        "construction": TestSample1,
        "skills": TestSample2, 
        "survey": TestSample3
    }


def validate_structure(structure: Dict[str, Any], sample_class) -> bool:
    """Validate if a structure matches the expected format"""
    try:
        expected = sample_class.get_target_structure()
        return validate_dict_structure(structure, expected)
    except Exception:
        return False


def validate_dict_structure(actual: Dict, expected: Dict) -> bool:
    """Recursively validate dictionary structure"""
    for key, expected_value in expected.items():
        if key not in actual:
            return False
        
        if isinstance(expected_value, dict) and isinstance(actual[key], dict):
            if not validate_dict_structure(actual[key], expected_value):
                return False
        elif isinstance(expected_value, list) and not isinstance(actual[key], list):
            return False
    
    return True


if __name__ == "__main__":
    # Test the sample structures
    samples = get_all_test_samples()
    
    for name, sample_class in samples.items():
        print(f"\n=== {name.upper()} SAMPLE ===")
        structure = sample_class.get_target_structure()
        hints = sample_class.get_field_hints()
        
        print(f"Structure keys: {list(structure.keys())}")
        print(f"Hints count: {len(hints)}")
        print(f"Valid structure: {validate_structure(structure, sample_class)}") 