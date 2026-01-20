import os
import sys
import json
import tempfile
import requests
from datetime import datetime, time
from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QLabel, QLineEdit,
    QPushButton, QMessageBox, QHBoxLayout, QDialog,
    QTableWidget, QTableWidgetItem, QTimeEdit, QListWidget,
    QMenu, QInputDialog, QSizePolicy, QTabWidget, QGroupBox, QFrame, QComboBox,
    QSpinBox, QCheckBox, QAbstractItemView
)
from PyQt5.QtCore import Qt, QTimer, QDateTime, QTime, QMimeData
from PyQt5.QtGui import QDrag, QFont

import sounddevice as sd
import soundfile as sf
from gtts import gTTS
import threading
from langdetect import detect
from pydub import AudioSegment
from pydub.playback import play

# Constants
CONFIG_FILE = "app_config.json"
HISTORY_FILE = "call_history.json"
VOICE_SETTINGS_FILE = "voice_settings.json"
TEMPLATES_FILE = "templates.json"
DEFAULT_LANGUAGE = '한국어'
MAX_HISTORY_LENGTH = 100

# Utility Functions
def validate_korean_name(name):
    """한글 이름 유효성 검사 (6자 이내)"""
    return len(name) <= 6 and all('가' <= c <= '힣' for c in name)

# Configuration Management
class ConfigManager:
    """설정 파일 (JSON) 관리"""
    def __init__(self, config_file):
        self.config_file = config_file

    def load(self, default_config):
        try:
            with open(self.config_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            self.save(default_config)
            return default_config

    def save(self, config):
        with open(self.config_file, 'w', encoding='utf-8') as f:
            json.dump(config, f, ensure_ascii=False, indent=2)

class AudioEngine:
    """오디오 재생 관리"""
    def __init__(self, default_device_id=None):
        self.speaker_id = default_device_id
        self.use_pydub_fallback = False
        # Try to get default output device if not specified
        if self.speaker_id is None:
            try:
                devices = sd.query_devices()
                for i, device in enumerate(devices):
                    if device['max_output_channels'] > 0:
                        self.speaker_id = i
                        break
            except Exception as e:
                print(f"Error detecting audio devices: {e}")
                self.use_pydub_fallback = True

    def play_audio(self, file_path):
        """오디오 파일 재생"""
        if self.use_pydub_fallback:
            return self._play_with_pydub(file_path)
        
        try:
            data, fs = sf.read(file_path, dtype='float32')
            if self.speaker_id is not None:
                sd.play(data, fs, device=self.speaker_id, blocking=True)
            else:
                sd.play(data, fs, blocking=True)
            return True
        except Exception as e:
            print(f"Audio playback error with sounddevice: {e}")
            # Fall back to pydub if sounddevice fails
            return self._play_with_pydub(file_path)
    
    def _play_with_pydub(self, file_path):
        """Fallback audio playback using pydub"""
        try:
            sound = AudioSegment.from_file(file_path)
            play(sound)
            return True
        except Exception as e:
            print(f"Audio playback error with pydub: {e}")
            return False

class TTSGenerator:
    """gTTS 기반 TTS 엔진"""
    def __init__(self, voice_settings_file=VOICE_SETTINGS_FILE):
        self.temp_files = []
        self.config_manager = ConfigManager(voice_settings_file)
        self.settings = self.config_manager.load({'language': DEFAULT_LANGUAGE})
        self.language = self.settings['language']

    def generate(self, text):
        """텍스트를 음성으로 변환"""
        lang_codes = {
            '한국어': 'ko',
            '영어': 'en',
            '스페인어': 'es',
            '중국어': 'zh-cn',
            '일본어': 'ja',
            '아랍어': 'ar'
        }
        lang_code = lang_codes.get(self.language, 'ko')

        try:
            tts = gTTS(text=text, lang=lang_code)
            temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.mp3')
            tts.save(temp_file.name)
            self.temp_files.append(temp_file.name)
            return temp_file.name
        except Exception as e:
            print(f"TTS generation error: {e}")
            return None

    def cleanup(self):
        """임시 파일 정리"""
        for f in self.temp_files:
            if os.path.exists(f):
                os.remove(f)
        self.temp_files = []

class IntervalAnnouncementSettings:
    """주기적 방송 설정"""
    def __init__(self):
        self.enabled = False
        self.interval = 10  # minutes
        self.message = ""
        self.last_announcement = None

class HistoryManager:
    """호출 기록 관리"""
    def __init__(self, history_file=HISTORY_FILE):
        self.history_file = history_file
        self.history = self.load()

    def load(self):
        """기록 불러오기"""
        try:
            with open(self.history_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return []

    def save(self):
        """기록 저장"""
        with open(self.history_file, 'w', encoding='utf-8') as f:
            json.dump(self.history[-MAX_HISTORY_LENGTH:], f, ensure_ascii=False, indent=2)

    def add_entry(self, name, status, call_type):
        """기록 항목 추가"""
        entry = {
            "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "name": name,
            "status": status,
            "type": call_type
        }
        self.history.append(entry)
        self.save()

class HistoryWindow(QDialog):
    """호출 기록 표시 창"""
    def __init__(self, history_manager, parent=None):
        super().__init__(parent)
        self.history_manager = history_manager
        self.setWindowTitle("Call History")
        self.setFixedSize(600, 400)
        self.init_ui()
        self.load_history()

    def init_ui(self):
        layout = QVBoxLayout()
        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["Time", "Name", "Status", "Type"])
        self.table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.table)
        self.setLayout(layout)

    def load_history(self):
        """기록을 테이블에 표시"""
        history = self.history_manager.history
        self.table.setRowCount(len(history))
        for row, item in enumerate(history):
            self.table.setItem(row, 0, QTableWidgetItem(item['time']))
            self.table.setItem(row, 1, QTableWidgetItem(item['name']))
            self.table.setItem(row, 2, QTableWidgetItem(item['status']))
            self.table.setItem(row, 3, QTableWidgetItem(item['type']))

class TemplateManager:
    """상용구 관리"""
    def __init__(self, template_file=TEMPLATES_FILE):
        self.template_file = template_file
        self.templates = self.load()

    def load(self):
        try:
            with open(self.template_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return []

    def save(self):
        with open(self.template_file, 'w', encoding='utf-8') as f:
            json.dump(self.templates, f, ensure_ascii=False, indent=2)

    def add_template(self, name, text):
        self.templates.append({'name': name, 'text': text})
        self.save()

    def update_template(self, index, new_name, new_text):
        if 0 <= index < len(self.templates):
            self.templates[index] = {'name': new_name, 'text': new_text}
            self.save()

    def delete_template(self, index):
        if 0 <= index < len(self.templates):
            del self.templates[index]
            self.save()

class TemplateSettingsTab(QWidget):
    def __init__(self, template_manager, parent=None):
        super().__init__(parent)  # QWidget 초기화
        self.template_manager = template_manager
        self.parent = parent
        self.interval_settings = IntervalAnnouncementSettings()
        self.template_list = None  # 리스트 위젯 초기화를 위한 변수 추가
        self.enable_interval = None
        self.interval_combo = None
        self.phrase_combo = None
        self.btn_add_template = None
        self.btn_edit_template = None
        self.btn_delete_template = None
        self.init_ui()
        self.connect_signals()

    def init_ui(self):
        layout = QVBoxLayout()
        
        # Template Group
        template_group = QGroupBox("Phrase Settings")
        template_layout = QVBoxLayout()
        self.template_list = QListWidget()
        
        template_buttons = QHBoxLayout()
        self.btn_add_template = QPushButton("Add")
        self.btn_edit_template = QPushButton("Edit")
        self.btn_delete_template = QPushButton("Delete")
        template_buttons.addWidget(self.btn_add_template)
        template_buttons.addWidget(self.btn_edit_template)
        template_buttons.addWidget(self.btn_delete_template)
        
        template_layout.addWidget(self.template_list)
        template_layout.addLayout(template_buttons)
        template_group.setLayout(template_layout)

        # Interval Announcement Group
        interval_group = QGroupBox("Interval Announcement")
        interval_layout = QVBoxLayout()
        interval_layout.setSpacing(10)  # 간격 조정
        interval_layout.setContentsMargins(10, 15, 10, 15)  # 여백 추가
        
        # Enable checkbox with interval selection in same row
        enable_layout = QHBoxLayout()
        self.enable_interval = QCheckBox("Enable Interval Announcement")
        self.interval_combo = QComboBox()
        self.interval_combo.addItems(["10 minutes", "30 minutes", "1 hour"])
        
        # 위젯 크기 및 정렬 조정
        self.enable_interval.setMinimumHeight(35)
        self.interval_combo.setMinimumHeight(35)
        self.interval_combo.setFixedWidth(120)  # 콤보박스 너비 고정
        
        enable_layout.addWidget(self.enable_interval)
        enable_layout.addWidget(self.interval_combo)
        enable_layout.addStretch()  # 오른쪽 여백 추가
        
        # Phrase selection combo box
        self.phrase_combo = QComboBox()
        self.phrase_combo.setMinimumHeight(35)
        self.update_phrase_combo()
        
        # 레이아웃에 위젯 추가
        interval_layout.addLayout(enable_layout)
        interval_layout.addWidget(self.phrase_combo)
        interval_layout.addStretch()  # 아래 여백 추가
        
        interval_group.setLayout(interval_layout)

        # Add all groups to main layout with spacing
        layout.addWidget(template_group)
        layout.addSpacing(15)
        layout.addWidget(interval_group)
        layout.addStretch()
        
        self.setLayout(layout)
        self.update_template_list()

    def connect_signals(self):
        self.btn_add_template.clicked.connect(self.add_template)
        self.btn_edit_template.clicked.connect(self.edit_template)
        self.btn_delete_template.clicked.connect(self.delete_template)
        self.template_list.itemDoubleClicked.connect(self.edit_template)
        self.enable_interval.stateChanged.connect(self.toggle_interval_announcement)
        self.interval_combo.currentTextChanged.connect(self.update_interval_settings)
        self.phrase_combo.currentTextChanged.connect(self.update_interval_message)

    def connect_signals(self):
        self.btn_add_template.clicked.connect(self.add_template)
        self.btn_edit_template.clicked.connect(self.edit_template)
        self.btn_delete_template.clicked.connect(self.delete_template)
        self.template_list.itemDoubleClicked.connect(self.edit_template)
        self.enable_interval.stateChanged.connect(self.toggle_interval_announcement)
        self.interval_combo.currentTextChanged.connect(self.update_interval_settings)
        self.phrase_combo.currentTextChanged.connect(self.update_interval_message)

    def update_phrase_combo(self):
        """Phrase 콤보박스 업데이트"""
        self.phrase_combo.clear()
        self.phrase_combo.addItem("Default Message")
        self.phrase_combo.addItems([t['name'] for t in self.template_manager.templates])

    def update_template_list(self):
        """템플릿 목록 업데이트"""
        self.template_list.clear()
        for template in self.template_manager.templates:
            self.template_list.addItem(template['name'])
        self.update_phrase_combo()  # Phrase 콤보박스도 함께 업데이트

    def add_template(self):
        """상용구 추가"""
        name, ok = QInputDialog.getText(self, "Add Phrase", "Name:")
        if ok and name:
            text, ok = QInputDialog.getMultiLineText(self, "Add Phrase", "Content:")
            if ok and text:
                self.template_manager.add_template(name, text)
                self.update_template_list()
                if hasattr(self.parent, 'update_template_combo'):
                    self.parent.update_template_combo()

    def edit_template(self):
        """상용구 수정"""
        current_item = self.template_list.currentItem()
        if current_item:
            index = self.template_list.row(current_item)
            template = self.template_manager.templates[index]
            new_name, ok = QInputDialog.getText(self, "Edit Phrase", "Name:", text=template['name'])
            if ok and new_name:
                new_text, ok = QInputDialog.getMultiLineText(self, "Edit Phrase", "Content:", text=template['text'])
                if ok:
                    self.template_manager.update_template(index, new_name, new_text)
                    self.update_template_list()
                    if hasattr(self.parent, 'update_template_combo'):
                        self.parent.update_template_combo()

    def delete_template(self):
        """상용구 삭제"""
        current_item = self.template_list.currentItem()
        if current_item:
            index = self.template_list.row(current_item)
            self.template_manager.delete_template(index)
            self.update_template_list()
            if hasattr(self.parent, 'update_template_combo'):
                self.parent.update_template_combo()

    def update_interval_message(self):
        """주기적 방송 메시지 업데이트"""
        # 선택된 phrase로 메시지 설정
        if self.phrase_combo.currentIndex() > 0:
            template_index = self.phrase_combo.currentIndex() - 1
            self.interval_settings.message = self.template_manager.templates[template_index]['text']
        else:
            # 기본 메시지 (실제 방송 시에는 {name} 부분이 대체됨)
            self.interval_settings.message = "소변 보시고 화장실 앞 의자에 앉아계세요."

    def toggle_interval_announcement(self, state):
        """주기적 방송 활성화/비활성화"""
        self.interval_settings.enabled = bool(state)
        if state:
            self.update_interval_settings()
        else:
            self.parent.stop_interval_announcement()

    def update_interval_settings(self):
        """주기적 방송 설정 업데이트"""
        interval_text = self.interval_combo.currentText()
        if "hour" in interval_text:
            minutes = 60
        else:
            minutes = int(interval_text.split()[0])
        
        self.interval_settings.interval = minutes
        if self.interval_settings.enabled:
            self.parent.start_interval_announcement(minutes)

class CallTab(QWidget):
    """호출 탭 UI"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent = parent
        self.init_ui()
        self.connect_signals()

    def init_ui(self):
        layout = QVBoxLayout()

        input_frame = QFrame()
        input_layout = QVBoxLayout(input_frame)
        input_layout.setSpacing(10)
        input_layout.setContentsMargins(15, 15, 15, 15)

        name_layout = QHBoxLayout()
        self.name_label = QLabel("환자 이름")
        self.name_entry = QLineEdit()
        self.name_entry.setPlaceholderText("한글 6자 이내 입력")
        self.name_entry.setFixedHeight(30)
        name_layout.addWidget(self.name_label)
        name_layout.addWidget(self.name_entry)

        button_group = QHBoxLayout()
        button_group.setSpacing(8)
        self.call_now_btn = QPushButton("즉시 호출")
        self.call_5min_btn = QPushButton("5분 후")
        self.call_10min_btn = QPushButton("10분 후")

        time_group = QHBoxLayout()
        time_group.setSpacing(8)
        self.time_edit = QTimeEdit()
        self.time_edit.setDisplayFormat("HH:mm")
        self.time_edit.setTime(QTime.currentTime().addSecs(300))
        self.time_edit.setFixedHeight(30)
        self.btn_custom = QPushButton("예약")
        self.btn_cancel = QPushButton("취소")
        self.btn_cancel.setEnabled(False)

        self.timer_label = QLabel("현재 예약: 없음")
        self.timer_label.setFixedHeight(20)
        self.status_label = QLabel()
        self.status_label.setMinimumHeight(35)
        self.status_label.setAlignment(Qt.AlignCenter)

        for btn in [self.call_now_btn, self.call_5min_btn, self.call_10min_btn,
                   self.btn_custom, self.btn_cancel]:
            btn.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            btn.setMinimumHeight(35)
            btn.setMinimumWidth(80)
            btn.setStyleSheet("""
                QPushButton {
                    padding: 5px;
                    text-align: center;
                    min-width: 60px;
                }
            """)
        button_group.addWidget(self.call_now_btn)
        button_group.addWidget(self.call_5min_btn)
        button_group.addWidget(self.call_10min_btn)

        time_group.addWidget(self.time_edit)
        time_group.addWidget(self.btn_custom)
        time_group.addWidget(self.btn_cancel)

        input_layout.addLayout(name_layout)
        input_layout.addLayout(button_group)
        input_layout.addLayout(time_group)
        input_layout.addWidget(self.timer_label)
        input_layout.addWidget(self.status_label)

        layout.addWidget(input_frame)
        layout.addStretch()
        self.setLayout(layout)

    def connect_signals(self):
        """시그널-슬롯 연결"""
        self.call_now_btn.clicked.connect(self.parent.call_now)
        self.call_5min_btn.clicked.connect(lambda: self.parent.schedule_call(5))
        self.call_10min_btn.clicked.connect(lambda: self.parent.schedule_call(10))
        self.btn_custom.clicked.connect(self.parent.schedule_custom)
        self.btn_cancel.clicked.connect(self.parent.cancel_schedule)
        self.name_entry.returnPressed.connect(self.parent.call_now)

    def show_status(self, message, color):
        """상태 메시지 표시"""
        self.status_label.setText(message)
        background_color = f"rgba({int(color[1:3], 16)}, {int(color[3:5], 16)}, {int(color[5:7], 16)}, 0.1)"
        self.status_label.setStyleSheet(f"""
            QLabel {{
                color: {color};
                font-weight: bold;
                padding: 8px 16px;
                border-radius: 4px;
                background-color: {background_color};
                margin: 4px;
            }}
        """)
        QTimer.singleShot(3000, lambda: self.status_label.setText(""))

class PatientListWidget(QListWidget):
    """환자 목록 위젯 (드래그 앤 드롭, 컨텍스트 메뉴, 더블클릭 지원)"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent = parent
        
        # 드래그 앤 드롭 설정
        self.setAcceptDrops(True)
        self.setDragEnabled(True)
        
        # 다중 선택 설정
        self.setSelectionMode(QAbstractItemView.ExtendedSelection)
        
        # 컨텍스트 메뉴 설정
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(self.show_context_menu)
        
        # 더블클릭 시그널 연결
        self.itemDoubleClicked.connect(self.on_item_double_clicked)

    def on_item_double_clicked(self, item):
        """환자 목록 항목 더블클릭 처리"""
        if self.parent and hasattr(self.parent, 'call_tab'):
            self.parent.call_tab.name_entry.setText(item.text())
            self.parent.call_tab.name_entry.setFocus()

    def show_context_menu(self, position):
        """컨텍스트 메뉴 표시"""
        menu = QMenu(self)
        delete_action = menu.addAction("Delete")
        selected_items = self.selectedItems()

        if selected_items:
            action = menu.exec_(self.mapToGlobal(position))
            if action == delete_action:
                self.delete_selected_items()

    def delete_selected_items(self):
        """선택된 항목 삭제"""
        for item in self.selectedItems():
            self.parent.patient_list.remove(item.text())
            self.takeItem(self.row(item))
        self.update_list()

    def dragEnterEvent(self, event):
        """드래그 진입 이벤트 처리"""
        if event.mimeData().hasText():
            event.acceptProposedAction()

    def dropEvent(self, event):
        """드롭 이벤트 처리"""
        text = event.mimeData().text()
        self.parent.add_patient_from_text(text)

    def keyPressEvent(self, event):
        """키보드 이벤트 처리"""
        if event.key() == Qt.Key_V and event.modifiers() & Qt.ControlModifier:
            # Ctrl+V: 클립보드에서 환자 추가
            clipboard = QApplication.clipboard()
            text = clipboard.text()
            names = text.strip().split()
            for name in names:
                if validate_korean_name(name):
                    self.parent.patient_list.append(name)
            self.update_list()
        elif event.key() in (Qt.Key_Return, Qt.Key_Enter):
            # Enter: 현재 선택된 항목 더블클릭 처리
            current_item = self.currentItem()
            if current_item:
                self.on_item_double_clicked(current_item)
        else:
            super().keyPressEvent(event)

    def update_list(self):
        """환자 목록 업데이트"""
        self.clear()
        for name in self.parent.patient_list:
            self.addItem(name)

class VoiceSettingsTab(QWidget):
    """음성 설정 탭 UI"""
    def __init__(self, tts_generator, parent=None):
        super().__init__(parent)
        self.tts_generator = tts_generator
        self.parent = parent
        self.init_ui()
        self.test_button.clicked.connect(self.test_voice)

    def init_ui(self):
        layout = QVBoxLayout()
        voice_settings_group = QGroupBox("Voice Settings")
        voice_settings_layout = QVBoxLayout()

        language_layout = QHBoxLayout()
        language_label = QLabel("Voice")
        self.language_combo = QComboBox()
        self.language_combo.addItems(['한국어', '영어', '일본어', '중국어', '스페인어', '아랍어'])
        self.language_combo.setCurrentText(self.tts_generator.settings['language'])
        language_layout.addWidget(language_label)
        language_layout.addWidget(self.language_combo)

        test_text_layout = QVBoxLayout()
        test_text_label = QLabel("Test Phrase")
        test_text_label.setStyleSheet("font-weight: bold;")

        self.test_text_input = QLineEdit()
        self.test_text_input.setPlaceholderText("Enter text to test")

        self.test_button = QPushButton("Test Voice")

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

    def test_voice(self):
        """음성 테스트"""
        test_text = self.test_text_input.text().strip()
        if not test_text:
            test_text = "This is a voice test."

        self.tts_generator.language = self.language_combo.currentText()
        audio_file = self.tts_generator.generate(test_text)
        if audio_file:
            self.parent.audio_engine.play_audio(audio_file)

class SettingsTab(QWidget):
    """환경설정 탭"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout()
        settings_group = QGroupBox("Settings")
        settings_layout = QVBoxLayout()
        settings_group.setLayout(settings_layout)
        layout.addWidget(settings_group)
        layout.addStretch()
        self.setLayout(layout)

class CallPatientApp(QWidget):
    def __init__(self):
        super().__init__()
        
        # 기본 윈도우 설정
        self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)
        self.setWindowTitle("주사실 Patient Calling System")

        # 핵심 컴포넌트 초기화 - 순서 중요
        self.audio_engine = AudioEngine()  # AudioEngine 먼저 초기화
        self.tts_generator = TTSGenerator(VOICE_SETTINGS_FILE)  # TTSGenerator 초기화
        self.history_manager = HistoryManager()  # HistoryManager 초기화
        self.template_manager = TemplateManager()  # TemplateManager 초기화

        # 타이머 초기화
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.execute_scheduled_call)
        self.scheduled_time = None

        # 주기적 방송 타이머
        self.interval_timer = QTimer(self)
        self.interval_timer.timeout.connect(self.execute_interval_announcement)

        # 리스트 초기화
        self.patient_list = []
        self.waiting_list = []
        
        # UI 초기화는 모든 컴포넌트가 준비된 후에 실행
        self.init_ui()
        self.set_style()

        # Reset timer 설정
        self.reset_timer = QTimer(self)
        self.reset_timer.timeout.connect(self.reset_patient_list)
        self.reset_timer.start(60000)
        self.last_reset_time = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)

    def init_ui(self):
        """UI 초기화"""
        self.setMinimumSize(300, 400)
        self.setMaximumSize(400, 600)
        layout = QVBoxLayout()

        # 탭 위젯 설정
        self.tab_widget = QTabWidget()
        self.call_tab = CallTab(self)
        self.voice_tab = VoiceSettingsTab(self.tts_generator, self)
        self.template_tab = TemplateSettingsTab(self.template_manager, self)
        self.settings_tab = SettingsTab(self)

        self.tab_widget.addTab(self.call_tab, "Call")
        self.tab_widget.addTab(self.voice_tab, "Voice Settings")
        self.tab_widget.addTab(self.template_tab, "Phrases")
        self.tab_widget.addTab(self.settings_tab, "Settings")

        # 템플릿 레이아웃 생성
        template_layout = QHBoxLayout()

        # 상용구 콤보박스 추가 (너비 조절)
        self.template_combo = QComboBox()
        self.template_combo.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.update_template_combo()

        # 방송 버튼 추가
        self.broadcast_btn = QPushButton("방송")
        self.broadcast_btn.setFixedWidth(60)
        self.broadcast_btn.clicked.connect(self.broadcast_selected_message)
        self.broadcast_btn.setStyleSheet("""
            QPushButton {
                background-color: #1a73e8;
                color: white;
                padding: 5px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #1557b0;
            }
        """)

        # 레이아웃에 위젯 추가
        template_layout.addWidget(self.template_combo, 70)  # 콤보박스가 70% 차지
        template_layout.addWidget(self.broadcast_btn, 30)   # 버튼이 30% 차지
        
        # 메인 레이아웃에 추가
        self.call_tab.layout().insertLayout(1, template_layout)

        # 환자 목록과 대기 목록
        list_layout = QVBoxLayout()
        
        # 환자 목록
        patient_list_label = QLabel("환자 목록")
        self.patient_list_widget = PatientListWidget(self)
        list_layout.addWidget(patient_list_label)
        list_layout.addWidget(self.patient_list_widget)
        
        # 대기 목록
        waiting_list_label = QLabel("대기 목록")
        self.waiting_list_widget = QListWidget()
        self.waiting_list_widget.itemDoubleClicked.connect(self.on_waiting_list_double_clicked)
        list_layout.addWidget(waiting_list_label)
        list_layout.addWidget(self.waiting_list_widget)

        layout.addWidget(self.tab_widget)
        layout.addLayout(list_layout)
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
            QPushButton#btn_now {
                background-color: #1a73e8;
            }
            QPushButton#btn_5min {
                background-color: #188038;
            }
            QPushButton#btn_10min {
                background-color: #c5221f;
            }
            QPushButton#btn_custom {
                background-color: #f29900;
            }
            QPushButton#btn_cancel {
                background-color: #80868b;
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
            QComboBox, QLineEdit {
                padding: 8px 12px;
                border: 1px solid #dadce0;
                border-radius: 4px;
                background-color: white;
            }
            QComboBox:focus, QLineEdit:focus {
                border-color: #1a73e8;
                outline: none;
            }
            QGroupBox {
                font-weight: 500;
                padding: 16px;
                margin-top: 2ex;
                border: 1px solid #dadce0;
                border-radius: 8px;
            }
            QLabel {
                color: #202124;
                font-weight: 400;
            }
        """)

    def validate_input(self):
        """입력값 검증"""
        name = self.call_tab.name_entry.text().strip()
        if not name:
            QMessageBox.warning(self, "Input Error", "Please enter a patient name.")
            return False
        if not validate_korean_name(name):
            QMessageBox.warning(self, "Input Error", "Please enter a Korean name within 6 characters.")
            return False
        return True

    def schedule_call(self, minutes):
        """호출 예약"""
        if not self.validate_input():
            return
        delay_ms = minutes * 60 * 1000
        self.start_schedule(delay_ms, f"{minutes} minutes later")

    def schedule_custom(self):
        """사용자 지정 시간 호출 예약"""
        if not self.validate_input():
            return
        selected_time = self.call_tab.time_edit.time()
        now = QDateTime.currentDateTime()
        scheduled = QDateTime(now.date(), selected_time)
        if scheduled < now:
            scheduled = scheduled.addDays(1)
        delay_ms = now.msecsTo(scheduled)
        self.start_schedule(delay_ms, scheduled.toString("hh:mm Scheduled"))

    def start_schedule(self, delay_ms, message):
        """예약 시작"""
        if delay_ms <= 0:
            QMessageBox.warning(self, "Time Error", "Invalid time setting.")
            return
        self.timer.start(delay_ms)
        self.scheduled_time = QDateTime.currentDateTime().addMSecs(delay_ms)
        self.call_tab.btn_cancel.setEnabled(True)
        self.call_tab.timer_label.setText(f"Current Reservation: {message}")
        self.call_tab.show_status("Reservation set", "#4CAF50")

    def call_now(self):
        """즉시 호출"""
        if not self.validate_input():
            return
        self.execute_call("Immediate Call")

    def execute_scheduled_call(self):
        """예약된 호출 실행"""
        self.execute_call("Scheduled Call")
        self.cancel_schedule()

    def execute_call(self, call_type):
        """호출 실행"""
        name = self.call_tab.name_entry.text().strip()

        # 선택된 템플릿으로 메시지 생성
        if self.template_combo.currentIndex() > 0:
            template_index = self.template_combo.currentIndex() - 1
            template = self.template_manager.templates[template_index]
            message = template['text'].replace('{name}', name)
        else:
            # 기본 메시지
            message = f"{name}님, 주사실로 들어오세요. {name}님, 주사실로 들어오세요."

        success = self.play_announcement(message)
        status = "Success" if success else "Fail"
        self.history_manager.add_entry(name, status, call_type)

        status_msg = "✓ Call Success!" if success else "✗ Call Failed!"
        color = "#4CAF50" if success else "#f44336"
        self.call_tab.show_status(status_msg, color)
        self.call_tab.name_entry.clear()
        
        if name in self.patient_list:
            self.patient_list.remove(name)
            self.patient_list_widget.update_list()
            self.add_to_waiting_list(name)

    def start_interval_announcement(self, minutes):
        """주기적 방송 시작"""
        self.interval_timer.stop()
        interval_ms = minutes * 60 * 1000
        self.interval_timer.start(interval_ms)
        self.template_tab.interval_settings.last_announcement = datetime.now()

    def stop_interval_announcement(self):
        """주기적 방송 중지"""
        self.interval_timer.stop()
        self.template_tab.interval_settings.last_announcement = None

    def execute_interval_announcement(self):
        """주기적 방송 실행"""
        settings = self.template_tab.interval_settings
        if settings.enabled and settings.message:
            self.play_announcement(settings.message)
            settings.last_announcement = datetime.now()

    def play_announcement(self, message):
        """안내 방송 재생"""
        try:
            audio_file = self.tts_generator.generate(message)
            if not audio_file:
                return False
            return self.audio_engine.play_audio(audio_file)
        except Exception as e:
            print(f"Announcement error: {e}")
            return False
        finally:
            self.tts_generator.cleanup()

    def cancel_schedule(self):
        """예약 취소"""
        self.timer.stop()
        self.scheduled_time = None
        self.call_tab.btn_cancel.setEnabled(False)
        self.call_tab.timer_label.setText("Current Reservation: None")
        self.call_tab.show_status("Reservation cancelled", "#FF9800")

    def show_history_window(self):
        """호출 기록 창 표시"""
        history_window = HistoryWindow(self.history_manager, self)
        history_window.exec_()

    def add_patient_from_text(self, text):
        """텍스트로부터 환자 추가"""
        names = text.strip().split()
        for name in names:
            if name and name not in self.patient_list and validate_korean_name(name):
                self.patient_list.append(name)
        self.patient_list_widget.update_list()

    def reset_patient_list(self):
        """오후 5시 이후 환자 목록 초기화"""
        now = datetime.now()
        if now.time() >= time(17, 0) and now.date() > self.last_reset_time.date():
            self.patient_list = []
            self.waiting_list = []
            self.patient_list_widget.update_list()
            self.waiting_list_widget.clear()
            self.last_reset_time = now

    def add_to_waiting_list(self, name):
        """대기 목록에 환자 추가"""
        if name in self.waiting_list:
            return
        self.waiting_list.insert(0, name)
        if len(self.waiting_list) > 3:
            self.waiting_list.pop()
        self.update_waiting_list_widget()

    def update_waiting_list_widget(self):
        """대기 목록 위젯 업데이트"""
        self.waiting_list_widget.clear()
        for name in self.waiting_list:
            self.waiting_list_widget.addItem(name)

    def update_template_combo(self):
        """상용구 콤보박스 업데이트"""
        self.template_combo.clear()
        self.template_combo.addItem("Default Message")
        self.template_combo.addItems([t['name'] for t in self.template_manager.templates])

    def closeEvent(self, event):
        """애플리케이션 종료 이벤트"""
        self.tts_generator.cleanup()
        super().closeEvent(event)

    def keyPressEvent(self, event):
        """키보드 이벤트 처리"""
        if event.key() == Qt.Key_V and event.modifiers() & Qt.ControlModifier:
            clipboard = QApplication.clipboard()
            text = clipboard.text()
            self.add_patient_from_text(text)

    def on_waiting_list_double_clicked(self, item):
        """대기 목록 항목 더블클릭 처리"""
        name = item.text()
        self.call_tab.name_entry.setText(name)
        self.call_tab.name_entry.setFocus()
        self.waiting_list_widget.takeItem(self.waiting_list_widget.row(item))
        self.waiting_list.remove(name)
        
    def broadcast_selected_message(self):
        """선택된 메시지로 방송 실행"""
        if not self.validate_input():
            return
            
        name = self.call_tab.name_entry.text().strip()
        if self.template_combo.currentIndex() > 0:
            template_index = self.template_combo.currentIndex() - 1
            template = self.template_manager.templates[template_index]
            message = template['text'].replace('{name}', name)
        else:
            message = f"{name}님, {name}님, 소변 보시고 화장실 앞 의자에 앉아계세요. {name}님만 움직이세요."

        success = self.play_announcement(message)
        status = "Success" if success else "Fail"
        self.history_manager.add_entry(name, status, "Direct Broadcast")

        status_msg = "✓ Broadcast Success!" if success else "✗ Broadcast Failed!"
        color = "#4CAF50" if success else "#f44336"
        self.call_tab.show_status(status_msg, color)
        
        if name in self.patient_list:
            self.patient_list.remove(name)
            self.patient_list_widget.update_list()
            self.add_to_waiting_list(name)
            
        self.call_tab.name_entry.clear()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = CallPatientApp()
    window.show()
    sys.exit(app.exec_())