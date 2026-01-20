# core/tts_generator.py
import os
import tempfile
from gtts import gTTS
from typing import Optional, List
from ..config.constants import LANGUAGE_CODES, DEFAULT_LANGUAGE
from ..config.config_manager import ConfigManager

class TTSGenerator:
    """gTTS 기반 TTS 엔진"""
    def __init__(self, voice_settings_file: str):
        self.temp_files: List[str] = []
        self.config_manager = ConfigManager(voice_settings_file)
        self.settings = self.config_manager.load({'language': DEFAULT_LANGUAGE})
        self.language = self.settings['language']

    def generate(self, text: str) -> Optional[str]:
        """텍스트를 음성으로 변환"""
        lang_code = LANGUAGE_CODES.get(self.language, 'ko')

        try:
            tts = gTTS(text=text, lang=lang_code)
            temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.mp3')
            tts.save(temp_file.name)
            self.temp_files.append(temp_file.name)
            return temp_file.name
        except Exception as e:
            print(f"TTS generation error: {e}")
            return None

    def cleanup(self) -> None:
        """임시 파일 정리"""
        for f in self.temp_files:
            if os.path.exists(f):
                os.remove(f)
        self.temp_files = []