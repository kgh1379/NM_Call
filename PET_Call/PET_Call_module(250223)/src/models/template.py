import json
from typing import List, Dict, Optional
from ..config.config_manager import ConfigManager

class Template:
    """메시지 템플릿"""
    def __init__(self, name: str, text: str):
        self.name = name
        self.text = text

    def format_message(self, **kwargs) -> str:
        """템플릿 메시지 포맷팅"""
        return self.text.format(**kwargs)

    def to_dict(self) -> dict:
        """템플릿을 딕셔너리로 변환"""
        return {
            "name": self.name,
            "text": self.text
        }

class TemplateManager:
    """템플릿 관리"""
    def __init__(self, template_file: str):
        self.template_file = template_file
        self.config_manager = ConfigManager(template_file)
        self.templates: List[Template] = []
        self.load_templates()

    def load_templates(self) -> None:
        """템플릿 로드"""
        templates_data = self.config_manager.load([])
        self.templates = [
            Template(t["name"], t["text"]) 
            for t in templates_data
        ]

    def save_templates(self) -> None:
        """템플릿 저장"""
        templates_data = [t.to_dict() for t in self.templates]
        self.config_manager.save(templates_data)

    def add_template(self, name: str, text: str) -> None:
        """템플릿 추가"""
        template = Template(name, text)
        self.templates.append(template)
        self.save_templates()

    def update_template(self, index: int, new_name: str, new_text: str) -> bool:
        """템플릿 수정"""
        if 0 <= index < len(self.templates):
            self.templates[index] = Template(new_name, new_text)
            self.save_templates()
            return True
        return False

    def delete_template(self, index: int) -> bool:
        """템플릿 삭제"""
        if 0 <= index < len(self.templates):
            del self.templates[index]
            self.save_templates()
            return True
        return False

    def get_template(self, index: int) -> Optional[Template]:
        """템플릿 조회"""
        if 0 <= index < len(self.templates):
            return self.templates[index]
        return None