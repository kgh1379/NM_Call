# ui/__init__.py
from .main_window import MainWindow
from .call_tab import CallTab
from .voice_tab import VoiceSettingsTab
from .template_tab import TemplateSettingsTab
from .settings_tab import SettingsTab

__all__ = [
    'MainWindow',
    'CallTab',
    'VoiceSettingsTab',
    'TemplateSettingsTab',
    'SettingsTab'
]