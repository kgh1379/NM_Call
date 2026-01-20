# core/audio_engine.py
import sounddevice as sd
import soundfile as sf
from typing import Optional
from ..config.constants import DEFAULT_AUDIO_DEVICE

class AudioEngine:
    """오디오 재생 관리"""
    def __init__(self, default_device_id: int = DEFAULT_AUDIO_DEVICE):
        self.speaker_id = self._get_default_device_id(default_device_id)

    def _get_default_device_id(self, default_id: int) -> int:
        """기본 오디오 장치 ID 얻기"""
        try:
            return sd.default.device[1]  # 기본 출력 장치
        except Exception:
            return default_id

    def play_audio(self, file_path: str) -> bool:
        """오디오 파일 재생"""
        try:
            data, fs = sf.read(file_path, dtype='float32')
            sd.play(data, fs, device=self.speaker_id, blocking=True)
            return True
        except sf.SoundFileError as e:
            print(f"Sound file error: {e}")
            return False
        except sd.PortAudioError as e:
            print(f"Audio device error: {e}")
            return False
        except Exception as e:
            print(f"Unexpected error: {e}")
            return False