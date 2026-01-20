# ui/call_tab.py
from typing import Optional, Callable
from datetime import datetime, timedelta
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QTimeEdit, QComboBox, QFrame, QSizePolicy
)
from PyQt5.QtCore import Qt, QTimer, QTime
from ..utils.validators import validate_korean_name

class CallTab(QWidget):
    """호출 탭 UI"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent = parent
        
        # UI 컴포넌트
        self.name_label: Optional[QLabel] = None
        self.name_entry: Optional[QLineEdit] = None
        self.call_now_btn: Optional[QPushButton] = None
        self.call_5min_btn: Optional[QPushButton] = None
        self.call_10min_btn: Optional[QPushButton] = None
        self.time_edit: Optional[QTimeEdit] = None
        self.btn_custom: Optional[QPushButton] = None
        self.btn_cancel: Optional[QPushButton] = None
        self.timer_label: Optional[QLabel] = None
        self.status_label: Optional[QLabel] = None
        self.template_combo: Optional[QComboBox] = None
        self.broadcast_btn: Optional[QPushButton] = None
        
        self.init_ui()
        self.connect_signals()

    def init_ui(self):
        """UI 초기화"""
        layout = QVBoxLayout()

        # 입력 프레임 설정
        input_frame = QFrame()
        input_layout = QVBoxLayout(input_frame)
        input_layout.setSpacing(10)
        input_layout.setContentsMargins(15, 15, 15, 15)

        # 이름 입력 레이아웃
        name_layout = QHBoxLayout()
        self.name_label = QLabel("환자 이름")
        self.name_entry = QLineEdit()
        self.name_entry.setPlaceholderText("한글 6자 이내 입력")
        self.name_entry.setFixedHeight(30)
        name_layout.addWidget(self.name_label)
        name_layout.addWidget(self.name_entry)

        # 버튼 그룹
        button_group = QHBoxLayout()
        button_group.setSpacing(8)
        self.call_now_btn = QPushButton("즉시 호출")
        self.call_5min_btn = QPushButton("5분 후")
        self.call_10min_btn = QPushButton("10분 후")

        # 시간 설정 그룹
        time_group = QHBoxLayout()
        time_group.setSpacing(8)
        self.time_edit = QTimeEdit()
        self.time_edit.setDisplayFormat("HH:mm")
        self.time_edit.setTime(QTime.currentTime().addSecs(300))
        self.time_edit.setFixedHeight(30)
        self.btn_custom = QPushButton("예약")
        self.btn_cancel = QPushButton("취소")
        self.btn_cancel.setEnabled(False)

        # 상태 레이블
        self.timer_label = QLabel("현재 예약: 없음")
        self.timer_label.setFixedHeight(20)
        self.status_label = QLabel()
        self.status_label.setMinimumHeight(35)
        self.status_label.setAlignment(Qt.AlignCenter)

        # 템플릿 콤보박스와 방송 버튼
        template_layout = QHBoxLayout()
        self.template_combo = QComboBox()
        self.template_combo.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.broadcast_btn = QPushButton("방송")
        self.broadcast_btn.setFixedWidth(60)
        
        # 버튼 스타일 및 크기 설정
        for btn in [self.call_now_btn, self.call_5min_btn, self.call_10min_btn,
                   self.btn_custom, self.btn_cancel, self.broadcast_btn]:
            btn.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            btn.setMinimumHeight(35)
            btn.setMinimumWidth(80)

        # 레이아웃에 위젯 추가
        button_group.addWidget(self.call_now_btn)
        button_group.addWidget(self.call_5min_btn)
        button_group.addWidget(self.call_10min_btn)

        time_group.addWidget(self.time_edit)
        time_group.addWidget(self.btn_custom)
        time_group.addWidget(self.btn_cancel)

        template_layout.addWidget(self.template_combo)
        template_layout.addWidget(self.broadcast_btn)

        input_layout.addLayout(name_layout)
        input_layout.addLayout(template_layout)
        input_layout.addLayout(button_group)
        input_layout.addLayout(time_group)
        input_layout.addWidget(self.timer_label)
        input_layout.addWidget(self.status_label)

        layout.addWidget(input_frame)
        layout.addStretch()
        self.setLayout(layout)

    def connect_signals(self):
        """시그널-슬롯 연결"""
        if self.parent:
            self.call_now_btn.clicked.connect(self.parent.call_now)
            self.call_5min_btn.clicked.connect(lambda: self.parent.schedule_call(5))
            self.call_10min_btn.clicked.connect(lambda: self.parent.schedule_call(10))
            self.btn_custom.clicked.connect(self.parent.schedule_custom)
            self.btn_cancel.clicked.connect(self.parent.cancel_schedule)
            self.name_entry.returnPressed.connect(self.parent.call_now)
            self.broadcast_btn.clicked.connect(self.parent.broadcast_selected_message)

    def show_status(self, message: str, color: str) -> None:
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