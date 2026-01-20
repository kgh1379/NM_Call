import os
import sys
import json
import tempfile
import requests
from datetime import datetime, time
from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QLabel, QLineEdit,
    QPushButton, QMessageBox, QHBoxLayout, QDialog,
    QTableWidget, QTableWidgetItem, QTimeEdit, QListWidget, QAbstractItemView,
    QMenu, QScrollArea, QFrame, QComboBox, QInputDialog, QSizePolicy, QTabWidget, QGroupBox, QSlider, QGridLayout, QCheckBox
)
from PyQt5.QtCore import Qt, QTimer, QDateTime, QTime, QMimeData
from PyQt5.QtGui import QDrag, QFont

import sounddevice as sd
import soundfile as sf
from google.cloud import texttospeech
import threading

# Google Cloud TTS 인증 파일 경로 설정
os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = os.path.expanduser("~/Documents/GitHub/2025_BRMH_Projects/PET_Call/PET_Call_Python_gtts.py/service-account-key.json")

# 설정 파일 경로
CONFIG_FILE = "app_config.json"
HISTORY_FILE = "call_history.json"

class AudioEngine:
    """오디오 재생을 관리하는 클래스"""
    def __init__(self):
        try:
            # Get list of available output devices
            devices = sd.query_devices()
            default_device = sd.query_devices(kind='output')
            self.speaker_id = default_device['index']
            print(f"Using audio device: {default_device['name']}")
        except Exception as e:
            print(f"Warning: Could not get default audio device: {e}")
            self.speaker_id = None

    def play_audio(self, file_path):
        try:
            data, fs = sf.read(file_path, dtype='float32')
            if self.speaker_id is not None:
                try:
                    sd.default.device = self.speaker_id
                except Exception as e:
                    print(f"Warning: Could not set device {self.speaker_id}: {e}")
                    # Fall back to system default
                    self.speaker_id = None
            
            # If no specific device set, use system default
            sd.play(data, fs, blocking=True)
            return True
        except Exception as e:
            print(f"오디오 재생 오류: {str(e)}")
            return False

class TTSGenerator:
    """Google Cloud TTS 기반 TTS 생성기"""
    def __init__(self):
        self.temp_files = []
        self.client = None
        self.settings = self.load_settings()
        self.current_language = '한국어'
        
        # Google Cloud TTS 클라이언트 초기화 시도
        try:
            print("Google Cloud TTS 클라이언트 초기화 중...")
            self.client = texttospeech.TextToSpeechClient()
            print("Google Cloud TTS 클라이언트 초기화 성공")
        except Exception as e:
            print(f"Google Cloud TTS 초기화 오류: {str(e)}")
            print("인증 오류가 발생했습니다. 서비스 계정 키 파일을 확인해주세요.")
            QMessageBox.warning(None, "TTS 초기화 오류", 
                               f"Google Cloud TTS 인증에 실패했습니다.\n오류: {str(e)}\n\n"
                               "서비스 계정 키 파일의 경로와 내용을 확인해주세요.")

    def load_settings(self):
        try:
            with open('voice_settings.json', 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            default_settings = {
                'language': '한국어'
            }
            self.save_settings(default_settings)
            return default_settings

    def save_settings(self, settings):
        with open('voice_settings.json', 'w', encoding='utf-8') as f:
            json.dump(settings, f, ensure_ascii=False, indent=2)

    def apply_settings(self, settings):
        self.settings.update(settings)
        self.current_language = settings.get('language', '한국어')
        self.save_settings(self.settings)

    def generate(self, text):
        try:
            # 클라이언트가 초기화되지 않은 경우 처리
            if self.client is None:
                print("TTS 클라이언트가 초기화되지 않았습니다.")
                QMessageBox.warning(None, "TTS 오류", 
                                   "Google Cloud TTS 서비스가 초기화되지 않았습니다.\n"
                                   "서비스 계정 키 파일을 확인해주세요.")
                return None
                
            # 언어 코드 매핑
            lang_voice_map = {
                '한국어': {"code": "ko-KR", "name": "ko-KR-Wavenet-A"},
                '영어': {"code": "en-US", "name": "en-US-Wavenet-D"},
                '일본어': {"code": "ja-JP", "name": "ja-JP-Wavenet-B"},
                '중국어': {"code": "cmn-CN", "name": "cmn-CN-Wavenet-A"},
                '스페인어': {"code": "es-ES", "name": "es-ES-Wavenet-B"},
                '아랍어': {"code": "ar-XA", "name": "ar-XA-Wavenet-A"}
            }
            
            # 현재 선택된 언어 설정
            lang_setting = lang_voice_map.get(self.current_language, lang_voice_map['한국어'])
            
            # SSML 생성 - 생성할 때 적절한 휴지 시간 추가 (처음 이름 부르고 잠시 멈춤)
            ssml_text = f"<speak>{text.replace(',', '<break time=\"500ms\"/>')}</speak>"
            
            # 음성 설정
            voice = texttospeech.VoiceSelectionParams(
                language_code=lang_setting["code"],
                name=lang_setting["name"]
            )
            
            # 오디오 설정 - 음질 개선을 위해 샘플레이트 높임
            audio_config = texttospeech.AudioConfig(
                audio_encoding=texttospeech.AudioEncoding.LINEAR16,
                sample_rate_hertz=24000,
                effects_profile_id=["headphone-class-device"]  # 음질 향상을 위한 효과 프로필 추가
            )
            
            # TTS 요청
            synthesis_input = texttospeech.SynthesisInput(ssml=ssml_text)
            response = self.client.synthesize_speech(
                input=synthesis_input, voice=voice, audio_config=audio_config
            )

            # 임시 파일에 저장
            temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.wav')
            temp_file.write(response.audio_content)
            temp_file.close()
            self.temp_files.append(temp_file.name)
            return temp_file.name

        except Exception as e:
            print(f"TTS 생성 오류: {str(e)}")
            return None

    def cleanup(self):
        for f in self.temp_files:
            if os.path.exists(f):
                os.remove(f)
        self.temp_files = []

class HistoryWindow(QDialog):
    """호출 기록 창"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("호출 기록")
        self.setFixedSize(600, 400)
        self.init_ui()
        self.load_history()

    def init_ui(self):
        layout = QVBoxLayout()
        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["시간", "이름", "상태", "유형"])
        self.table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.table)
        self.setLayout(layout)

    def load_history(self):
        try:
            with open(HISTORY_FILE, 'r') as f:
                history = json.load(f)
                self.table.setRowCount(len(history))
                for row, item in enumerate(history):
                    self.table.setItem(row, 0, QTableWidgetItem(item['time']))
                    self.table.setItem(row, 1, QTableWidgetItem(item['name']))
                    self.table.setItem(row, 2, QTableWidgetItem(item['status']))
                    self.table.setItem(row, 3, QTableWidgetItem(item['type']))
        except FileNotFoundError:
            pass

class CallTab(QWidget):
    """호출 탭"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent = parent
        self.init_ui()
        self.connect_signals()

    def init_ui(self):
        layout = QVBoxLayout()
        
        # 환자 정보 입력 영역
        input_frame = QFrame()
        input_layout = QVBoxLayout(input_frame)
        input_layout.setSpacing(10)  # 위젯 간 간격 조정
        input_layout.setContentsMargins(15, 15, 15, 15)  # 프레임 내부 여백 조정
        
        # 이름 입력 영역
        name_layout = QHBoxLayout()
        self.name_label = QLabel("환자 이름")
        self.name_entry = QLineEdit()
        self.name_entry.setFixedHeight(30)  # 입력창 높이 조정
        self.name_entry.setPlaceholderText("한글 6자 이내 입력")
        name_layout.addWidget(self.name_label)
        name_layout.addWidget(self.name_entry)
        
        # 호출 버튼 그룹
        button_group = QHBoxLayout()
        button_group.setSpacing(8)  # 버튼 간 간격 조정
        self.call_now_btn = QPushButton("즉시 호출")
        self.call_5min_btn = QPushButton("5분 후")
        self.call_10min_btn = QPushButton("10분 후")
        
        # 시간 설정 그룹
        time_group = QHBoxLayout()
        time_group.setSpacing(8)  # 버튼 간 간격 조정
        self.time_edit = QTimeEdit()
        self.time_edit.setFixedHeight(30)  # 시간 선택 높이 조정
        self.time_edit.setDisplayFormat("HH:mm")
        self.time_edit.setTime(QTime.currentTime().addSecs(300))
        self.btn_custom = QPushButton("예약")
        self.btn_cancel = QPushButton("취소")
        self.btn_cancel.setEnabled(False)
        
        # 상태 표시
        self.timer_label = QLabel("현재 예약: 없음")
        self.timer_label.setFixedHeight(20)  # 레이블 높이 조정
        self.status_label = QLabel()
        self.status_label.setMinimumHeight(35)  # 상태 레이블 높이 증가
        self.status_label.setAlignment(Qt.AlignCenter)  # 중앙 정렬
        
        # 버튼 객체 이름 설정 및 크기 조정
        for btn in [self.call_now_btn, self.call_5min_btn, self.call_10min_btn, 
                   self.btn_custom, self.btn_cancel]:
            btn.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            btn.setMinimumHeight(35)  # 높이 증가
            btn.setMinimumWidth(80)   # 최소 너비 설정
            btn.setStyleSheet("""
                QPushButton {
                    padding: 5px;
                    text-align: center;
                    min-width: 60px;
                }
            """)
        
        # 레이아웃에 위젯 추가
        button_group.addWidget(self.call_now_btn)
        button_group.addWidget(self.call_5min_btn)
        button_group.addWidget(self.call_10min_btn)
        
        time_group.addWidget(self.time_edit)
        time_group.addWidget(self.btn_custom)
        time_group.addWidget(self.btn_cancel)
        
        # 최종 레이아웃 구성
        input_layout.addLayout(name_layout)
        input_layout.addLayout(button_group)
        input_layout.addLayout(time_group)
        input_layout.addWidget(self.timer_label)
        input_layout.addWidget(self.status_label)
        
        layout.addWidget(input_frame)
        layout.addStretch()  # 남은 공간을 위쪽으로 밀어줌
        self.setLayout(layout)

    def connect_signals(self):
        self.call_now_btn.clicked.connect(self.parent.call_now)
        self.call_5min_btn.clicked.connect(lambda: self.parent.schedule_call(5))
        self.call_10min_btn.clicked.connect(lambda: self.parent.schedule_call(10))
        self.btn_custom.clicked.connect(self.parent.schedule_custom)
        self.btn_cancel.clicked.connect(self.parent.cancel_schedule)
        self.name_entry.returnPressed.connect(self.parent.call_now)

    def show_status(self, message, color):
        self.status_label.setText(message)
        # 색상의 투명도를 rgba() 형식으로 변경
        background_color = color.replace('#', 'rgba(')
        if len(color) == 7:  # #RRGGBB 형식일 경우
            r = int(color[1:3], 16)
            g = int(color[3:5], 16)
            b = int(color[5:7], 16)
            background_color = f"rgba({r}, {g}, {b}, 0.1)"
        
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

class VoiceSettingsTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent = parent
        self.init_ui()
        self.test_button.clicked.connect(self.test_voice)

    def init_ui(self):
        layout = QVBoxLayout()
        
        # 음성 설정 그룹
        voice_settings_group = QGroupBox("음성 설정")
        voice_settings_layout = QVBoxLayout()
        
        # 언어 선택
        language_layout = QHBoxLayout()
        language_label = QLabel("Voice")
        self.language_combo = QComboBox()
        self.language_combo.addItems(['한국어', '영어', '일본어', '중국어', '스페인어', '아랍어'])
        
        language_layout.addWidget(language_label)
        language_layout.addWidget(self.language_combo)
        
        # 테스트 텍스트 입력
        test_text_layout = QVBoxLayout()
        test_text_label = QLabel("테스트 문구")
        test_text_label.setStyleSheet("font-weight: bold;")
        self.test_text_input = QLineEdit()
        self.test_text_input.setPlaceholderText("테스트할 문구를 입력하세요")
        
        # 테스트 버튼
        self.test_button = QPushButton("음성 테스트")
        
        test_text_layout.addWidget(test_text_label)
        test_text_layout.addWidget(self.test_text_input)
        test_text_layout.addWidget(self.test_button)
        
        # 레이아웃 구성
        voice_settings_layout.addLayout(language_layout)
        voice_settings_layout.addSpacing(20)
        voice_settings_layout.addLayout(test_text_layout)
        
        voice_settings_group.setLayout(voice_settings_layout)
        layout.addWidget(voice_settings_group)
        layout.addStretch()
        
        self.setLayout(layout)

    def test_voice(self):
        test_text = self.test_text_input.text().strip()
        if not test_text:
            test_text = "음성 테스트입니다."
        
        settings = self.get_current_settings()
        self.parent.tts_generator.apply_settings(settings)
        self.parent.play_announcement(test_text)

    def get_current_settings(self):
        return {
            'language': self.language_combo.currentText()
        }

class TemplateSettingsTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent = parent
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout()
        
        # 상용구 설정
        template_group = QGroupBox("상용구 설정")
        template_layout = QVBoxLayout()
        
        self.template_list = QListWidget()
        self.template_combo = QComboBox()
        self.template_combo.addItem("상용구 선택")
        
        template_buttons = QHBoxLayout()
        self.btn_add_template = QPushButton("상용구 추가")
        self.btn_edit_template = QPushButton("상용구 수정")
        self.btn_delete_template = QPushButton("상용구 삭제")
        
        template_buttons.addWidget(self.btn_add_template)
        template_buttons.addWidget(self.btn_edit_template)
        template_buttons.addWidget(self.btn_delete_template)
        
        template_layout.addWidget(self.template_combo)
        template_layout.addWidget(self.template_list)
        template_layout.addLayout(template_buttons)
        
        template_group.setLayout(template_layout)
        layout.addWidget(template_group)
        layout.addStretch()
        
        self.setLayout(layout)

class SettingsTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout()
        
        # 빈 환경설정 그룹
        settings_group = QGroupBox("환경설정")
        settings_layout = QVBoxLayout()
        settings_group.setLayout(settings_layout)
        
        layout.addWidget(settings_group)
        layout.addStretch()
        
        self.setLayout(layout)

class CallPatientApp(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)
        self.setWindowTitle("PET 환자호출 시스템")  # 창 제목 설정
        
        self.audio_engine = AudioEngine()
        self.tts_generator = TTSGenerator()
        self.history = self.load_history()
        self.templates = self.load_templates()
        
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.execute_scheduled_call)
        self.scheduled_time = None
        
        self.patient_list = []
        self.waiting_list = []
        self.init_ui()
        self.set_style()
        
        self.check_reset_timer = QTimer(self)
        self.check_reset_timer.timeout.connect(self.reset_patient_list_if_needed)
        self.check_reset_timer.start(60000)

        self.init_patient_list_widget()  # 환자 리스트 위젯 초기화 추가

    def init_ui(self):
        self.setMinimumSize(300, 400)  # 크기 축소
        self.setMaximumSize(400, 600)  # 최대 크기도 축소
        layout = QVBoxLayout()
        
        # 탭 위젯 생성
        self.tab_widget = QTabWidget()
        self.call_tab = CallTab(self)
        self.voice_tab = VoiceSettingsTab(self)  # 새로운 음성설정 탭
        self.template_tab = TemplateSettingsTab(self)  # 새로운 상용구설정 탭
        self.settings_tab = SettingsTab(self)
        
        self.tab_widget.addTab(self.call_tab, "호출")
        self.tab_widget.addTab(self.voice_tab, "음성설정")
        self.tab_widget.addTab(self.template_tab, "상용구설정")
        self.tab_widget.addTab(self.settings_tab, "환경설정")
        
        layout.addWidget(self.tab_widget)
        self.setLayout(layout)

    def set_style(self):
        self.setStyleSheet("""
            QWidget {
                font-family: system-ui, -apple-system, '.AppleSystemUIFont', 'Segoe UI', 'Roboto', sans-serif;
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
            
            /* 각 버튼별 색상 */
            QPushButton#btn_now {
                background-color: #1a73e8;  /* Google Blue */
            }
            
            QPushButton#btn_5min {
                background-color: #188038;  /* Google Green */
            }
            
            QPushButton#btn_10min {
                background-color: #c5221f;  /* Google Red */
            }
            
            QPushButton#btn_custom {
                background-color: #f29900;  /* Google Yellow */
            }
            
            QPushButton#btn_cancel {
                background-color: #80868b;  /* Google Grey */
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

    def load_history(self):
        try:
            with open(HISTORY_FILE, 'r') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return []

    def save_history(self):
        with open(HISTORY_FILE, 'w') as f:
            json.dump(self.history[-100:], f)

    def validate_input(self):
        name = self.call_tab.name_entry.text().strip()
        if not name:
            QMessageBox.warning(self, "입력 오류", "환자 이름을 입력해주세요.")
            return False
        if len(name) > 6 or not all('가' <= c <= '힣' for c in name):
            QMessageBox.warning(self, "입력 오류", "한글 6자 이내로 입력해주세요.")
            return False
        return True

    def schedule_call(self, minutes):
        if not self.validate_input():
            return
        delay_ms = minutes * 60 * 1000
        self._start_schedule(delay_ms, f"{minutes}분 후 예약")

    def schedule_custom(self):
        if not self.validate_input():
            return
        selected_time = self.call_tab.time_edit.time()
        now = QDateTime.currentDateTime()
        scheduled = QDateTime(now.date(), selected_time)
        
        if scheduled < now:
            scheduled = scheduled.addDays(1)
        
        delay_ms = now.msecsTo(scheduled)
        self._start_schedule(delay_ms, scheduled.toString("hh:mm 예약"))

    def _start_schedule(self, delay_ms, message):
        if delay_ms <= 0:
            QMessageBox.warning(self, "시간 오류", "유효하지 않은 시간 설정입니다.")
            return

        self.timer.start(delay_ms)
        self.scheduled_time = QDateTime.currentDateTime().addMSecs(delay_ms)
        self.call_tab.btn_cancel.setEnabled(True)
        self.call_tab.timer_label.setText(f"현재 예약: {message}")
        self.show_status("예약이 설정되었습니다", "#4CAF50")

    def call_now(self):
        if not self.validate_input():
            return
        self.execute_call("즉시 호출")

    def execute_scheduled_call(self):
        self.execute_call("예약 호출")
        self.cancel_schedule()

    def execute_call(self, call_type):
        name = self.call_tab.name_entry.text().strip()
        
        # 상용구 참조를 template_tab으로 수정
        if self.template_tab.template_combo.currentIndex() > 0:
            template = self.templates[self.template_tab.template_combo.currentIndex() - 1]
            message = template['text'].replace('{name}', name)
        else:
            message = f"{name}님,{name}님, 화장실 가서 소변 보시고 화장실 앞 의자에 앉아계세요. {name}님만 움직이세요."
        
        success = self.play_announcement(message)
        self.history.append({
            "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "name": name,
            "status": "성공" if success else "실패",
            "type": call_type
        })
        self.save_history()
        
        status_msg = "✓ 호출 성공!" if success else "✗ 호출 실패!"
        color = "#4CAF50" if success else "#f44336"
        self.show_status(status_msg, color)
        self.call_tab.name_entry.clear()
        if name in self.patient_list:
            self.patient_list.remove(name)
            self.update_patient_list_widget()
            self.add_to_waiting_list(name)

    def play_announcement(self, message):
        try:
            # 현재 선택된 언어 설정 (voice_tab으로 수정)
            self.tts_generator.current_language = self.voice_tab.language_combo.currentText()
            
            # TTS 생성 및 재생
            audio_file = self.tts_generator.generate(message)
            if not audio_file:
                print("TTS 생성 실패")
                return False
                
            print(f"생성된 오디오 파일: {audio_file}")
            success = self.audio_engine.play_audio(audio_file)
            if not success:
                print("오디오 재생 실패")
            return success
        except Exception as e:
            print(f"방송 오류: {str(e)}")
            return False
        finally:
            self.tts_generator.cleanup()

    def cancel_schedule(self):
        self.timer.stop()
        self.scheduled_time = None
        self.call_tab.btn_cancel.setEnabled(False)
        self.call_tab.timer_label.setText("현재 예약: 없음")
        self.show_status("예약이 취소되었습니다", "#FF9800")

    def show_status(self, message, color):
        self.call_tab.show_status(message, color)

    def show_history(self):
        HistoryWindow(self).exec_()
    
    def show_list_context_menu(self, position):
        menu = QMenu(self)
        delete_action = menu.addAction("삭제")
        selected_items = self.patient_list_widget.selectedItems()
        
        if selected_items:
            action = menu.exec_(self.patient_list_widget.mapToGlobal(position))
            if action == delete_action:
                self.delete_selected_items()

    def delete_selected_items(self):
        selected_items = self.patient_list_widget.selectedItems()
        if not selected_items:
            return

        for item in selected_items:
            self.patient_list.remove(item.text())
            self.patient_list_widget.takeItem(self.patient_list_widget.row(item))

        self.update_patient_list_widget()

    def add_name_to_entry(self, item):
        self.call_tab.name_entry.setText(item.text())
        
    def dragEnterEvent(self, event):
        if event.mimeData().hasText():
            event.acceptProposedAction()
            
    def dropEvent(self, event):
        text = event.mimeData().text()
        self.call_tab.name_entry.setText(text)

    def closeEvent(self, event):
        self.tts_generator.cleanup()
        super().closeEvent(event)
    
    def keyPressEvent(self, event):
        if event.key() == Qt.Key_V and event.modifiers() & Qt.ControlModifier:
            clipboard = QApplication.clipboard()
            text = clipboard.text()
            names = text.strip().split()
            for name in names:
                if name and name not in self.patient_list:
                    self.patient_list.append(name)
            self.update_patient_list_widget()

    def update_patient_list_widget(self):
        self.patient_list_widget.clear()
        for name in self.patient_list:
            self.patient_list_widget.addItem(name)

    def reset_patient_list_if_needed(self):
        now = datetime.now().time()
        if now >= time(17, 0) and not hasattr(self, 'reset_today'):
            self.patient_list = []
            self.update_patient_list_widget()
            self.reset_today = True
        elif now < time(17, 0):
            self.reset_today = False

    def add_to_waiting_list(self, name):
        if name in self.waiting_list:
            return
        self.waiting_list.insert(0, name)
        if len(self.waiting_list) > 3:
            self.waiting_list.pop()
        self.update_waiting_list_widget()
            
    def update_waiting_list_widget(self):
        self.waiting_list_widget.clear()
        for name in self.waiting_list:
            self.waiting_list_widget.addItem(name)

    def load_templates(self):
        try:
            with open('templates.json', 'r', encoding='utf-8') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            print("Templates file not found or invalid, creating empty template list")
            # 기본 템플릿 생성
            default_templates = [
                {
                    "name": "기본 호출",
                    "text": "{name}님, {name}님, 화장실 가서 소변 보시고 화장실 앞 의자에 앉아계세요. {name}님만 움직이세요."
                }
            ]
            self.save_templates(default_templates)
            return default_templates
            
    def save_templates(self, templates=None):
        if templates is None:
            templates = self.templates
            
        with open('templates.json', 'w', encoding='utf-8') as f:
            json.dump(templates, f, ensure_ascii=False, indent=2)
            
    def update_template_combo(self):
        if not hasattr(self, 'template_tab') or not hasattr(self.template_tab, 'template_combo'):
            print("Error: template_tab or template_combo not initialized")
            return
            
        self.template_tab.template_combo.clear()
        self.template_tab.template_combo.addItem("상용구 선택")
        self.template_tab.template_combo.addItems([t['name'] for t in self.templates])

    def add_template(self):
        name, ok = QInputDialog.getText(self, "상용구 추가", "상용구 이름:")
        if ok and name:
            text, ok = QInputDialog.getMultiLineText(self, "상용구 추가", "상용구 내용:")
            if ok and text:
                self.templates.append({
                    'name': name,
                    'text': text
                })
                self.save_templates()
                self.update_template_combo()

    def init_patient_list_widget(self):
        self.patient_list_widget = QListWidget()
        self.waiting_list_widget = QListWidget()
        # ... 리스트 위젯 설정 ...

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = CallPatientApp()
    window.show()
    sys.exit(app.exec_())
