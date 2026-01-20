import json
from datetime import datetime
from typing import List, Dict, Any
from ..config.constants import MAX_HISTORY_LENGTH

class HistoryManager:
    """호출 기록 관리"""
    def __init__(self, history_file: str):
        self.history_file = history_file
        self.history: List[Dict[str, Any]] = self.load()

    def load(self) -> List[Dict[str, Any]]:
        """기록 불러오기"""
        try:
            with open(self.history_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return []

    def save(self) -> None:
        """기록 저장"""
        with open(self.history_file, 'w', encoding='utf-8') as f:
            json.dump(self.history[-MAX_HISTORY_LENGTH:], f, ensure_ascii=False, indent=2)

    def add_entry(self, name: str, status: str, call_type: str) -> None:
        """기록 항목 추가"""
        entry = {
            "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "name": name,
            "status": status,
            "type": call_type
        }
        self.history.append(entry)
        self.save()

    def get_recent_entries(self, limit: int = 10) -> List[Dict[str, Any]]:
        """최근 기록 조회"""
        return self.history[-limit:]