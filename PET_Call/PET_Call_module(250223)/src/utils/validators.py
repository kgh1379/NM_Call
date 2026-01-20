# utils/validators.py
from typing import Tuple, Optional

def validate_korean_name(name: str) -> Tuple[bool, Optional[str]]:
    """한글 이름 유효성 검사 (6자 이내)
    
    Returns:
        Tuple[bool, Optional[str]]: (유효성 여부, 오류 메시지)
    """
    if not name:
        return False, "이름을 입력해주세요."
    
    if len(name) > 6:
        return False, "이름은 6자를 초과할 수 없습니다."
    
    if not all('가' <= c <= '힣' for c in name):
        return False, "한글 이름만 입력 가능합니다."
    
    return True, None

def validate_template_name(name: str) -> Tuple[bool, Optional[str]]:
    """템플릿 이름 유효성 검사
    
    Returns:
        Tuple[bool, Optional[str]]: (유효성 여부, 오류 메시지)
    """
    if not name:
        return False, "템플릿 이름을 입력해주세요."
    
    if len(name) > 30:
        return False, "템플릿 이름은 30자를 초과할 수 없습니다."
    
    return True, None