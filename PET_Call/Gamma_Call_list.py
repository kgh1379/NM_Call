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
    QMenu, QScrollArea, QFrame
)
from PyQt5.QtCore import Qt, QTimer, QDateTime, QTime, QMimeData
from PyQt5.QtGui import QDrag, QPalette, QPixmap, QBrush
import sounddevice as sd
import soundfile as sf
from google.cloud import texttospeech
os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = "C:/Users/BRMH/Desktop/Call/call-447707-2d04cec450d0.json"

CONFIG_FILE = "app_config.json"
HISTORY_FILE = "call_history.json"
CHIME_PATH = "C:/Users/BRMH/Desktop/Call/chime.wav"  # 차임벨 파일 경로

class DisplayWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.initUI()
        self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)

    def initUI(self):
        self.setWindowTitle('Called Patients')
        self.layout = QVBoxLayout(self)
        self.oImage = QPixmap("C:/Users/BRMH/Desktop/call/inj.png")
        self.updateBackground()

        self.patient_label = QLabel(self)
        self.patient_label.setStyleSheet("color: white; font-size: 250px; font-weight: bold;")
        self.patient_label.setAlignment(Qt.AlignCenter)

        self.additional_label = QLabel(self)
        self.additional_label.setStyleSheet("color: white; font-size: 100px;")
        self.additional_label.setAlignment(Qt.AlignCenter)

        self.layout.addWidget(self.patient_label)
        self.layout.addWidget(self.additional_label)
        self.showMaximized()

    def updateBackground(self):
        if not self.oImage.isNull():
            sImage = self.oImage.scaled(self.width(), self.height())
            palette = QPalette()
            palette.setBrush(QPalette.Window, QBrush(sImage))
            self.setPalette(palette)

    def resizeEvent(self, event):
        self.updateBackground()
        super().resizeEvent(event)

    def add_patient(self, name):
        self.patient_label.setText(name)
        QTimer.singleShot(40000, self.reset_display)

    def reset_display(self):
        self.patient_label.setText("준비중")
        self.additional_label.setText("")

class TTSUsageCounter:
    """Google TTS 사용량을 추적하는 클래스"""
    def __init__(self):
        self.counter_file = "tts_usage.json"
        self.current_month = datetime.now().strftime("%Y-%m")
        self.monthly_limit = 1000000  # 100만 자 제한
        self.usage_data = self.load_usage()

    def load_usage(self):
        try:
            with open(self.counter_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                # 새로운 달이 시작되면 카운터 리셋
                if self.current_month not in data:
                    data[self.current_month] = 0
                return data
        except (FileNotFoundError, json.JSONDecodeError):
            return {self.current_month: 0}

    def save_usage(self):
        with open(self.counter_file, 'w', encoding='utf-8') as f:
            json.dump(self.usage_data, f, ensure_ascii=False, indent=2)

    def add_usage(self, char_count):
        """사용량 추가 및 한도 체크"""
        if self.current_month not in self.usage_data:
            self.usage_data[self.current_month] = 0
        
        self.usage_data[self.current_month] += char_count
        self.save_usage()
        
        remaining = self.monthly_limit - self.usage_data[self.current_month]
        return remaining

    def get_current_usage(self):
        """현재 월의 사용량 반환"""
        return self.usage_data.get(self.current_month, 0)

    def get_remaining(self):
        """남은 사용 가능 글자 수 반환"""
        current_usage = self.get_current_usage()
        return self.monthly_limit - current_usage

class AudioEngine:
    """오디오 재생을 관리하는 클래스"""
    def __init__(self):
        self.speaker_id = 4 # 기본 출력 장치 ID

    def play_audio(self, file_path):
        try:
            if not os.path.exists(file_path):
                print(f"오디오 파일 없음: {file_path}")
                return False
            data, fs = sf.read(file_path, dtype='float32')
            sd.default.device = self.speaker_id
            sd.play(data, fs, blocking=True)
            return True
        except Exception as e:
            print(f"오디오 재생 오류: {str(e)}")
            return False

class TTSGenerator:
    """Google TTS 생성기"""
    def __init__(self):
        self.temp_files = []
        self.client = texttospeech.TextToSpeechClient()
        self.voice = texttospeech.VoiceSelectionParams(
            language_code="ko-KR",
            name="ko-KR-Wavenet-A"
        )
        self.audio_config = texttospeech.AudioConfig(
            audio_encoding=texttospeech.AudioEncoding.LINEAR16,
            sample_rate_hertz=24000
        )

    def generate(self, ssml_text):
        try:
            synthesis_input = texttospeech.SynthesisInput(ssml=ssml_text)
            response = self.client.synthesize_speech(
                input=synthesis_input, voice=self.voice, audio_config=self.audio_config
            )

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

class CallPatientApp(QWidget):
    def __init__(self, display_window):
        super().__init__()
        self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)
        self.display_window = display_window
        self.audio_engine = AudioEngine()
        self.tts_generator = TTSGenerator()
        self.history = self.load_history()
        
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
        self.entry.returnPressed.connect(self.call_now)

    def init_ui(self):
        self.setWindowTitle("BRMH Gamma 환자호출 시스템")
        self.setFixedSize(600, 350)

        main_layout = QHBoxLayout()
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(10)

        # 왼쪽 영역 (호출 설정)
        left_layout = QVBoxLayout()
        left_layout.setSpacing(10)

        # 입력 영역
        input_frame = QFrame()
        input_frame.setStyleSheet("""
            QFrame {
                background-color: white;
                border: 1px solid #e0e0e0;
                border-radius: 8px;
                padding: 10px;
            }
        """)
        input_layout = QVBoxLayout(input_frame)
        input_layout.setContentsMargins(10, 10, 10, 10)

        self.label = QLabel("환자 이름")
        self.label.setStyleSheet("font-weight: bold;")
        self.label.setFixedHeight(35)
        self.entry = QLineEdit()
        self.entry.setPlaceholderText("한글 6자 이내 입력")
        self.entry.setFixedHeight(35)

        input_layout.addWidget(self.label)
        input_layout.addWidget(self.entry)

        # 버튼 그룹
        button_frame = QFrame()
        button_frame.setStyleSheet("""
            QFrame {
                background-color: white;
                border: 1px solid #e0e0e0;
                border-radius: 8px;
                padding: 10px;
            }
        """)
        button_layout = QVBoxLayout(button_frame)
        button_layout.setSpacing(8)

        # 즉시 호출 버튼 그룹
        btn_group1 = QHBoxLayout()
        self.btn_now = QPushButton("즉시 호출")
        self.btn_5min = QPushButton("5분 예약")
        self.btn_10min = QPushButton("10분 예약")
        self.btn_now.clicked.connect(self.call_now)
        self.btn_5min.clicked.connect(lambda: self.schedule_call(5))
        self.btn_10min.clicked.connect(lambda: self.schedule_call(10))
        btn_group1.addWidget(self.btn_now)
        btn_group1.addWidget(self.btn_5min)
        btn_group1.addWidget(self.btn_10min)

        # 시간 설정 그룹
        time_group = QHBoxLayout()
        self.time_edit = QTimeEdit()
        self.time_edit.setDisplayFormat("HH:mm")
        self.time_edit.setTime(QTime.currentTime().addSecs(300))
        self.btn_custom = QPushButton("예약")
        self.btn_cancel = QPushButton("취소")
        self.btn_cancel.setEnabled(False)
        self.btn_custom.clicked.connect(self.schedule_custom)
        self.btn_cancel.clicked.connect(self.cancel_schedule)
        time_group.addWidget(self.time_edit)
        time_group.addWidget(self.btn_custom)
        time_group.addWidget(self.btn_cancel)

        button_layout.addLayout(btn_group1)
        button_layout.addLayout(time_group)

        # 상태 표시 영역
        status_frame = QFrame()
        status_frame.setStyleSheet("""
            QFrame {
                background-color: white;
                border: 1px solid #e0e0e0;
                border-radius: 8px;
                padding: 10px;
            }
        """)
        status_layout = QVBoxLayout(status_frame)
        self.timer_label = QLabel("현재 예약: 없음")
        self.timer_label.setFixedHeight(35)
        self.status_label = QLabel()
        status_layout.addWidget(self.timer_label)
        status_layout.addWidget(self.status_label)

        left_layout.addWidget(input_frame)
        left_layout.addWidget(button_frame)
        left_layout.addWidget(status_frame)
        left_layout.addStretch()

        # 오른쪽 영역 (환자 리스트)
        right_frame = QFrame()
        right_frame.setFixedWidth(200)
        right_frame.setStyleSheet("""
            QFrame {
                background-color: white;
                border: 1px solid #e0e0e0;
                border-radius: 8px;
                padding: 10px;
            }
        """)
        right_layout = QVBoxLayout(right_frame)
        right_layout.setSpacing(10)

        # 환자 리스트
        list_header = QHBoxLayout()
        self.patient_list_label = QLabel("환자 대기")
        self.patient_list_label.setStyleSheet("font-weight: bold;")
        self.patient_list_label.setFixedWidth(80)
        self.btn_history = QPushButton("기록")
        self.btn_history.setStyleSheet("""
            QPushButton {
                padding: 5px 10px;
                min-width: 50px;
            }
        """)
        self.btn_history.clicked.connect(self.show_history)
        list_header.addWidget(self.patient_list_label)
        list_header.addWidget(self.btn_history)

        self.patient_list_widget = QListWidget()
        self.patient_list_widget.setStyleSheet("""
            QListWidget {
                border: 1px solid #e0e0e0;
                border-radius: 4px;
                padding: 5px;
            }
            QListWidget::item {
                padding: 5px;
                border-bottom: 1px solid #f0f0f0;
            }
            QListWidget::item:last {
                border-bottom: none;
            }
        """)
        self.patient_list_widget.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.patient_list_widget.setContextMenuPolicy(Qt.CustomContextMenu)
        self.patient_list_widget.customContextMenuRequested.connect(self.show_list_context_menu)
        self.patient_list_widget.itemDoubleClicked.connect(self.add_name_to_entry)
        self.patient_list_widget.setDragEnabled(True)
        self.patient_list_widget.itemClicked.connect(self.on_patient_list_item_clicked)

        # 삭제 대기 영역
        waiting_header = QHBoxLayout()
        self.waiting_list_label = QLabel("삭제 대기")
        self.waiting_list_label.setStyleSheet("font-weight: bold; color: #666;")
        waiting_header.addWidget(self.waiting_list_label)

        self.waiting_list_widget = QListWidget()
        self.waiting_list_widget.setFixedHeight(40)
        self.waiting_list_widget.setStyleSheet("""
            QListWidget {
                border: 1px solid #e0e0e0;
                border-radius: 3px;
                padding: 5px;
                background-color: #f8f8f8;
            }
            QListWidget::item {
                padding: 3px;
                border-bottom: 1px solid #f0f0f0;
                color: #666;
            }
        """)
        self.waiting_list_widget.itemDoubleClicked.connect(self.add_name_to_entry)
        self.waiting_list_widget.setDragEnabled(True)

        right_layout.addLayout(list_header)
        right_layout.addWidget(self.patient_list_widget)
        right_layout.addLayout(waiting_header)
        right_layout.addWidget(self.waiting_list_widget)

        main_layout.addLayout(left_layout)
        main_layout.addWidget(right_frame)
        self.setLayout(main_layout)

    def set_style(self):
        self.setStyleSheet("""
            QWidget {
                font-family: 'Malgun Gothic';
                font-size: 13px;
                background-color: #f5f6f7;
            }
            QPushButton {
                padding: 5px;
                border-radius: 2px;
                border: none;
                min-width: 70px;
                font-weight: bold;
                background-color: #f0f0f0;
                color: #333;
            }
            QPushButton:hover {
                background-color: #e0e0e0;
            }
            QPushButton:disabled {
                background-color: #f0f0f0;
                color: #999;
            }
            #btn_now {
                background-color: #4CAF50;
                color: white;
            }
            #btn_now:hover {
                background-color: #45a049;
            }
            #btn_5min, #btn_10min {
                background-color: #2196F3;
                color: white;
            }
            #btn_5min:hover, #btn_10min:hover {
                background-color: #1e87db;
            }
            #btn_custom {
                background-color: #FF9800;
                color: white;
            }
            #btn_custom:hover {
                background-color: #f39000;
            }
            #btn_cancel {
                background-color: #f44336;
                color: white;
            }
            #btn_cancel:hover {
                background-color: #da190b;
            }
            QLineQLineEdit {
                padding: 8px;
                border: 1px solid #ddd;
                border-radius: 4px;
                font-size: 14px;
            }
            QLineEdit:focus {
                border-color: #2196F3;
            }
            QTimeEdit {
                padding: 6px;
                border: 1px solid #ddd;
                border-radius: 4px;
            }
            QLabel {
                color: #333;
                padding: 1px;
                border-radius: 2px;
            }
        """)
        self.btn_now.setObjectName("btn_now")
        self.btn_5min.setObjectName("btn_5min")
        self.btn_10min.setObjectName("btn_10min")
        self.btn_custom.setObjectName("btn_custom")
        self.btn_cancel.setObjectName("btn_cancel")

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
        name = self.entry.text().strip()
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

        selected_time = self.time_edit.time()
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
        self.btn_cancel.setEnabled(True)
        self.timer_label.setText(f"현재 예약: {message}")
        self.show_status("예약이 설정되었습니다", "#4CAF50")

    def call_now(self):
        if not self.validate_input():
            return
        self.execute_call("즉시 호출")

    def execute_scheduled_call(self):
        self.execute_call("예약 호출")
        self.cancel_schedule()

    def execute_call(self, call_type):
        name = self.entry.text().strip()
        message = f"{name}님, 주사실로 들어오세요. {name}님,주사실로 들어오세요."
        
        self.display_window.add_patient(name)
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
        self.entry.clear()
        if name in self.patient_list:
            self.patient_list.remove(name)
            self.update_patient_list_widget()
            self.add_to_waiting_list(name)

    def play_announcement(self, message):
        try:
            audio_file = self.tts_generator.generate(message)
            if not audio_file:
                return False
            return self.audio_engine.play_audio(audio_file)
        except Exception as e:
            print(f"방송 오류: {str(e)}")
            return False
        finally:
            self.tts_generator.cleanup()

    def cancel_schedule(self):
        self.timer.stop()
        self.scheduled_time = None
        self.btn_cancel.setEnabled(False)
        self.timer_label.setText("현재 예약: 없음")
        self.show_status("예약이 취소되었습니다", "#FF9800")

    def show_status(self, message, color):
        self.status_label.setText(message)
        self.status_label.setStyleSheet(f"""
            color: {color};
            font-weight: bold;
            padding: 8px;
            border-radius: 4px;
            background-color: {color}20;
        """)
        QTimer.singleShot(3000, lambda: self.status_label.setText(""))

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
        self.entry.setText(item.text())
        
    def dragEnterEvent(self, event):
        if event.mimeData().hasText():
            event.acceptProposedAction()
            
    def dropEvent(self, event):
        text = event.mimeData().text()
        self.entry.setText(text)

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
    
    def on_patient_list_item_clicked(self, item):
        """환자 리스트 항목 클릭 시 호출되는 함수 (더블클릭이 아님)"""
        # 클릭 시 선택 상태를 유지시키기 위한 코드
        self.patient_list_widget.setCurrentItem(item)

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

if __name__ == "__main__":
    app = QApplication(sys.argv)
    display_window = DisplayWindow()
    window = CallPatientApp(display_window)
    window.show()
    display_window.showMaximized()
    sys.exit(app.exec_())