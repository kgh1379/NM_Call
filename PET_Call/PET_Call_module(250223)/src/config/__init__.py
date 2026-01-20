# config/__init__.py
from .constants import *
from .config_manager import ConfigManager

__all__ = ['ConfigManager', 'LANGUAGE_CODES', 'DEFAULT_LANGUAGE', 'MAX_HISTORY_LENGTH',
           'CONFIG_FILE', 'HISTORY_FILE', 'VOICE_SETTINGS_FILE', 'TEMPLATES_FILE']