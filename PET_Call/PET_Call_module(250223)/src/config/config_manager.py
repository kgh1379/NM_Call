import json
import os
from typing import Dict, Any

class ConfigManager:
    """설정 파일 (JSON) 관리"""
    def __init__(self, config_file: str):
        self.config_file = config_file
        self._ensure_directory_exists()

    def _ensure_directory_exists(self):
        """설정 파일이 위치할 디렉토리가 존재하는지 확인하고 생성"""
        directory = os.path.dirname(self.config_file)
        if not os.path.exists(directory):
            os.makedirs(directory)

    def load(self, default_config: Dict[str, Any]) -> Dict[str, Any]:
        """설정 파일 로드"""
        try:
            with open(self.config_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            self.save(default_config)
            return default_config

    def save(self, config: Dict[str, Any]) -> None:
        """설정 저장"""
        with open(self.config_file, 'w', encoding='utf-8') as f:
            json.dump(config, f, ensure_ascii=False, indent=2)

    def update(self, key: str, value: Any) -> None:
        """특정 설정 업데이트"""
        config = self.load({})
        config[key] = value
        self.save(config)

    def get(self, key: str, default: Any = None) -> Any:
        """특정 설정 값 조회"""
        config = self.load({})
        return config.get(key, default)