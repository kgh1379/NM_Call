import os

# Base directory for all file paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# File paths
CONFIG_FILE = os.path.join(BASE_DIR, "resources", "config", "app_config.json")
HISTORY_FILE = os.path.join(BASE_DIR, "resources", "data", "call_history.json")
VOICE_SETTINGS_FILE = os.path.join(BASE_DIR, "resources", "config", "voice_settings.json")
TEMPLATES_FILE = os.path.join(BASE_DIR, "resources", "templates", "default_messages.json")

# Application settings
DEFAULT_LANGUAGE = '한국어'
MAX_HISTORY_LENGTH = 100
SUPPORTED_LANGUAGES = ['한국어', '영어', '일본어', '중국어', '스페인어', '아랍어']
DEFAULT_AUDIO_DEVICE = 0

# Language codes for TTS
LANGUAGE_CODES = {
    '한국어': 'ko',
    '영어': 'en',
    '스페인어': 'es',
    '중국어': 'zh-cn',
    '일본어': 'ja',
    '아랍어': 'ar'
}

# UI Constants
WINDOW_MIN_WIDTH = 300
WINDOW_MIN_HEIGHT = 400
WINDOW_MAX_WIDTH = 400
WINDOW_MAX_HEIGHT = 600

# Timer Constants
RESET_TIMER_INTERVAL = 60000  # 1 minute in milliseconds
ANNOUNCEMENT_INTERVALS = ["10 minutes", "30 minutes", "1 hour"]