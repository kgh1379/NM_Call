# ui/main_window.py
from PyQt5.QtWidgets import QWidget, QVBoxLayout, QTabWidget
from PyQt5.QtCore import Qt
from datetime import datetime

from .call_tab import CallTab
from .voice_tab import VoiceSettingsTab
from .template_tab import TemplateSettingsTab
from .settings_tab import SettingsTab
from ..core.audio_engine import AudioEngine
from ..core.tts_generator import TTSGenerator
from ..core.history_manager import HistoryManager
from ..models.template import TemplateManager
from ..config.constants import (
    VOICE_SETTINGS_FILE, TEMPLATES_FILE, HISTORY_FILE
)

class MainWindow(QWidget):
    """메인 애플리케이션 윈도우"""
    def __init__(self):
        super().__init__()
        
        # 윈도우 설정
        self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)
        self.setWindowTitle("PET Patient Calling System")
        self.setMinimumSize(300, 400)
        self.setMaximumSize(400, 600)

        # 핵심 컴포넌트 초기화
        self.audio_engine = AudioEngine()
        self.tts_generator = TTSGenerator(VOICE_SETTINGS_FILE)
        self.history_manager = HistoryManager(HISTORY_FILE)
        self.template_manager = TemplateManager(TEMPLATES_FILE)

        # UI 초기화
        self.init_ui()
        self.set_style()

    def init_ui(self):
        """UI 초기화"""
        layout = QVBoxLayout()

        # 탭 위젯 설정
        self.tab_widget = QTabWidget()
        
        # 각 탭 초기화
        self.call_tab = CallTab(self)
        self.voice_tab = VoiceSettingsTab(self.tts_generator, self)
        self.template_tab = TemplateSettingsTab(self.template_manager, self)
        self.settings_tab = SettingsTab(self)

        # 탭 추가
        self.tab_widget.addTab(self.call_tab, "Call")
        self.tab_widget.addTab(self.voice_tab, "Voice Settings")
        self.tab_widget.addTab(self.template_tab, "Phrases")
        self.tab_widget.addTab(self.settings_tab, "Settings")

        layout.addWidget(self.tab_widget)
        self.setLayout(layout)

    def set_style(self):
        """스타일 설정"""
        self.setStyleSheet("""
            QWidget {
                font-family: 'Google Sans', 'Roboto', 'Arial';
                font-size: 13px;
                background-color: #ffffff;
                color: #202124;
            }
            QFrame {
                background-color: #ffffff;
                border: 1px solid #dadce0;
                border-radius: 8px;
            }
            QPushButton {
                padding: 8px 16px;
                border-radius: 4px;
                border: none;
                font-weight: 500;
                background-color: #1a73e8;
                color: white;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #1557b0;
            }
            QPushButton:pressed {
                background-color: #174ea6;
            }
            QTabWidget::pane {
                border: none;
                background: white;
                padding: 16px;
            }
            QTabBar::tab {
                padding: 8px 16px;
                margin-right: 4px;
                border: none;
                background: #f1f3f4;
                color: #5f6368;
                border-radius: 4px 4px 0 0;
            }
            QTabBar::tab:selected {
                background: #1a73e8;
                color: white;
            }
        """)

    def closeEvent(self, event):
        """애플리케이션 종료 이벤트"""
        self.tts_generator.cleanup()
        super().closeEvent(event)