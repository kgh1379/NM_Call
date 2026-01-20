# utils/file_handlers.py
import os
import json
from typing import Any, Optional
from datetime import datetime

class FileHandler:
    """파일 처리 유틸리티"""
    
    @staticmethod
    def ensure_directory_exists(file_path: str) -> None:
        """파일이 위치할 디렉토리가 존재하는지 확인하고 생성"""
        directory = os.path.dirname(file_path)
        if not os.path.exists(directory):
            os.makedirs(directory)

    @staticmethod
    def save_json(file_path: str, data: Any) -> bool:
        """JSON 파일 저장
        
        Returns:
            bool: 저장 성공 여부
        """
        try:
            FileHandler.ensure_directory_exists(file_path)
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            return True
        except Exception as e:
            print(f"Error saving JSON file: {e}")
            return False

    @staticmethod
    def load_json(file_path: str, default_value: Any = None) -> Any:
        """JSON 파일 로드
        
        Returns:
            Any: 로드된 데이터 또는 기본값
        """
        try:
            if not os.path.exists(file_path):
                return default_value
            with open(file_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except json.JSONDecodeError as e:
            print(f"Error decoding JSON file: {e}")
            return default_value
        except Exception as e:
            print(f"Error loading JSON file: {e}")
            return default_value

    @staticmethod
    def backup_file(file_path: str) -> Optional[str]:
        """파일 백업
        
        Returns:
            Optional[str]: 백업 파일 경로 또는 None
        """
        try:
            if not os.path.exists(file_path):
                return None
                
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_path = f"{file_path}.{timestamp}.backup"
            
            with open(file_path, 'rb') as source:
                with open(backup_path, 'wb') as target:
                    target.write(source.read())
            
            return backup_path
        except Exception as e:
            print(f"Error backing up file: {e}")
            return None