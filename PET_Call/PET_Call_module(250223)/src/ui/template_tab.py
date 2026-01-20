# ui/template_tab.py
from typing import Optional
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, 
    QPushButton, QListWidget, QCheckBox, QComboBox,
    QInputDialog
)
from ..config.constants import ANNOUNCEMENT_INTERVALS

class TemplateSettingsTab(QWidget):
    """템플릿 설정 탭 UI"""
    def __init__(self, template_manager, parent=None):
        super().__init__(parent)
        self.template_manager = template_manager
        self.parent = parent
        
        # UI 컴포넌트
        self.template_list: Optional[QListWidget] = None
        self.btn_add_template: Optional[QPushButton] = None
        self.btn_edit_template: Optional[QPushButton] = None
        self.btn_delete_template: Optional[QPushButton] = None
        self.enable_interval: Optional[QCheckBox] = None
        self.interval_combo: Optional[QComboBox] = None
        self.phrase_combo: Optional[QComboBox] = None

        self.init_ui()
        self.connect_signals()

    def init_ui(self):
        """UI 초기화"""
        layout = QVBoxLayout()
        
        # 템플릿 그룹
        template_group = QGroupBox("메시지 설정")
        template_layout = QVBoxLayout()
        self.template_list = QListWidget()
        
        # 템플릿 버튼
        template_buttons = QHBoxLayout()
        self.btn_add_template = QPushButton("추가")
        self.btn_edit_template = QPushButton("수정")
        self.btn_delete_template = QPushButton("삭제")
        
        template_buttons.addWidget(self.btn_add_template)
        template_buttons.addWidget(self.btn_edit_template)
        template_buttons.addWidget(self.btn_delete_template)
        
        template_layout.addWidget(self.template_list)
        template_layout.addLayout(template_buttons)
        template_group.setLayout(template_layout)

        # 주기적 방송 그룹
        interval_group = QGroupBox("주기적 방송")
        interval_layout = QVBoxLayout()
        
        # 활성화 체크박스와 간격 선택
        enable_layout = QHBoxLayout()
        self.enable_interval = QCheckBox("주기적 방송 활성화")
        self.interval_combo = QComboBox()
        self.interval_combo.addItems(ANNOUNCEMENT_INTERVALS)
        
        enable_layout.addWidget(self.enable_interval)
        enable_layout.addWidget(self.interval_combo)
        enable_layout.addStretch()
        
        # 메시지 선택 콤보박스
        self.phrase_combo = QComboBox()
        self.update_phrase_combo()
        
        interval_layout.addLayout(enable_layout)
        interval_layout.addWidget(self.phrase_combo)
        interval_group.setLayout(interval_layout)

        # 레이아웃 구성
        layout.addWidget(template_group)
        layout.addWidget(interval_group)
        layout.addStretch()
        self.setLayout(layout)
        
        self.update_template_list()

    def connect_signals(self):
        """시그널-슬롯 연결"""
        self.btn_add_template.clicked.connect(self.add_template)
        self.btn_edit_template.clicked.connect(self.edit_template)
        self.btn_delete_template.clicked.connect(self.delete_template)
        self.template_list.itemDoubleClicked.connect(self.edit_template)
        self.enable_interval.stateChanged.connect(self.toggle_interval_announcement)
        self.interval_combo.currentTextChanged.connect(self.update_interval_settings)
        self.phrase_combo.currentTextChanged.connect(self.update_interval_message)

    def update_template_list(self):
        """템플릿 목록 업데이트"""
        self.template_list.clear()
        for template in self.template_manager.templates:
            self.template_list.addItem(template.name)
        self.update_phrase_combo()

    def update_phrase_combo(self):
        """구문 콤보박스 업데이트"""
        self.phrase_combo.clear()
        self.phrase_combo.addItem("기본 메시지")
        self.phrase_combo.addItems([t.name for t in self.template_manager.templates])

    def add_template(self):
        """템플릿 추가"""
        name, ok = QInputDialog.getText(self, "메시지 추가", "이름:")
        if ok and name:
            text, ok = QInputDialog.getMultiLineText(self, "메시지 추가", "내용:")
            if ok and text:
                self.template_manager.add_template(name, text)
                self.update_template_list()

    def edit_template(self):
        """템플릿 수정"""
        current_item = self.template_list.currentItem()
        if current_item:
            index = self.template_list.row(current_item)
            template = self.template_manager.get_template(index)
            if template:
                new_name, ok = QInputDialog.getText(
                    self, "메시지 수정", "이름:", text=template.name)
                if ok and new_name:
                    new_text, ok = QInputDialog.getMultiLineText(
                        self, "메시지 수정", "내용:", text=template.text)
                    if ok:
                        self.template_manager.update_template(index, new_name, new_text)
                        self.update_template_list()

    def delete_template(self):
        """템플릿 삭제"""
        current_item = self.template_list.currentItem()
        if current_item:
            index = self.template_list.row(current_item)
            self.template_manager.delete_template(index)
            self.update_template_list()

    def toggle_interval_announcement(self, state: int):
        """주기적 방송 활성화/비활성화"""
        if hasattr(self.parent, 'toggle_interval_announcement'):
            self.parent.toggle_interval_announcement(bool(state))

    def update_interval_settings(self):
        """주기적 방송 설정 업데이트"""
        if hasattr(self.parent, 'update_interval_settings'):
            interval_text = self.interval_combo.currentText()
            self.parent.update_interval_settings(interval_text)

    def update_interval_message(self):
        """주기적 방송 메시지 업데이트"""
        if hasattr(self.parent, 'update_interval_message'):
            selected_index = self.phrase_combo.currentIndex()
            self.parent.update_interval_message(selected_index)