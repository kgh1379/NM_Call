from datetime import datetime
from typing import Optional

class Patient:
    """환자 정보 관리"""
    def __init__(self, name: str):
        self.name = name
        self.status = "waiting"
        self.registration_time = datetime.now()
        self.last_call_time: Optional[datetime] = None

    def call(self) -> None:
        """환자 호출 시 상태 업데이트"""
        self.status = "called"
        self.last_call_time = datetime.now()

    def to_dict(self) -> dict:
        """환자 정보를 딕셔너리로 변환"""
        return {
            "name": self.name,
            "status": self.status,
            "registration_time": self.registration_time.strftime("%Y-%m-%d %H:%M:%S"),
            "last_call_time": self.last_call_time.strftime("%Y-%m-%d %H:%M:%S") if self.last_call_time else None
        }