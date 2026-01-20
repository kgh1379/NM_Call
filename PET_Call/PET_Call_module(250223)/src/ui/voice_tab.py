# ui/voice_tab.py
from typing import Optional
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
    QLineEdit, QPushButton, QComboBox, QGroupBox
)
from ..config.constants import SUPPORTED_LANGUAGES

class VoiceSettingsTab(QWidget):
    """음성 설정 탭 UI"""
    def __init__(self, tts_generator, parent=None):
        super().__init__(parent)
        self.tts_generator = tts_generator
        self.parent = parent
        
        # UI 컴포넌트
        self.language_combo: Optional[QComboBox] = None
        self.test_text_input: Optional[QLineEdit] = None
        self.test_button: Optional[QPushButton] = None
        
        self.init_ui()
        self.connect_signals()

    def init_ui(self):
        """UI 초기화"""
        layout = QVBoxLayout()
        
        # 음성 설정 그룹
        voice_settings_group = QGroupBox("음성 설정")
        voice_settings_layout = QVBoxLayout()

        # 언어 선택
        language_layout = QHBoxLayout()
        language_label = QLabel("음성")
        self.language_combo = QComboBox()
        self.language_combo.addItems(SUPPORTED_LANGUAGES)
        self.language_combo.setCurrentText(self.tts_generator.settings['language'])
        language_layout.addWidget(language_label)
        language_layout.addWidget(self.language_combo)

        # 테스트 음성
        test_text_layout = QVBoxLayout()
        test_text_label = QLabel("테스트 문구")
        test_text_label.setStyleSheet("font-weight: bold;")

        self.test_text_input = QLineEdit()
        self.test_text_input.setPlaceholderText("테스트할 문구를 입력하세요")

        self.test_button = QPushButton("음성 테스트")

        # 레이아웃 구성
        test_text_layout.addWidget(test_text_label)
        test_text_layout.addWidget(self.test_text_input)
        test_text_layout.addWidget(self.test_button)

        voice_settings_layout.addLayout(language_layout)
        voice_settings_layout.addSpacing(20)
        voice_settings_layout.addLayout(test_text_layout)
        voice_settings_group.setLayout(voice_settings_layout)

        layout.addWidget(voice_settings_group)
        layout.addStretch()
        self.setLayout(layout)

    def connect_signals(self):
        """시그널-슬롯 연결"""
        self.test_button.clicked.connect(self.test_voice)
        self.language_combo.currentTextChanged.connect(self.update_language)

    def test_voice(self):
        """음성 테스트"""
        test_text = self.test_text_input.text().strip()
        if not test_text:
            test_text = "음성 테스트입니다."

        self.tts_generator.language = self.language_combo.currentText()
        audio_file = self.tts_generator.generate(test_text)
        if audio_file and self.parent and hasattr(self.parent, 'audio_engine'):
            self.parent.audio_engine.play_audio(audio_file)

    def update_language(self, language: str):
        """언어 설정 업데이트"""
        self.tts_generator.language = language
        self.tts_generator.settings['language'] = language
        self.tts_generator.config_manager.save(self.tts_generator.settings)