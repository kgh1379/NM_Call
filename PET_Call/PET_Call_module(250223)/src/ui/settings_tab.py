# ui/settings_tab.py
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QGroupBox, QLabel,
    QSpinBox, QCheckBox, QHBoxLayout
)

class SettingsTab(QWidget):
    """설정 탭 UI"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent = parent
        self.init_ui()

    def init_ui(self):
        """UI 초기화"""
        layout = QVBoxLayout()

        # 일반 설정 그룹
        general_group = QGroupBox("일반 설정")
        general_layout = QVBoxLayout()

        # 자동 초기화 설정
        reset_layout = QHBoxLayout()
        reset_layout.addWidget(QLabel("매일 자동 초기화"))
        self.auto_reset = QCheckBox()
        self.auto_reset.setChecked(True)
        reset_layout.addWidget(self.auto_reset)
        reset_layout.addStretch()

        # 초기화 시간 설정
        time_layout = QHBoxLayout()
        time_layout.addWidget(QLabel("초기화 시간"))
        self.reset_hour = QSpinBox()
        self.reset_hour.setRange(0, 23)
        self.reset_hour.setValue(17)  # 기본값 17시
        time_layout.addWidget(self.reset_hour)
        time_layout.addWidget(QLabel("시"))
        time_layout.addStretch()

        general_layout.addLayout(reset_layout)
        general_layout.addLayout(time_layout)
        general_group.setLayout(general_layout)

        layout.addWidget(general_group)
        layout.addStretch()
        self.setLayout(layout)