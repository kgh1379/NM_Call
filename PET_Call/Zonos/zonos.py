from zyphra import ZyphraClient
import pyaudio
import wave
import tempfile
import os
import requests

# Synchronous
try:
    with ZyphraClient(api_key="zsk-14b3e8deb602ee7d6b78366fea4fe8ae7b47a8d4852f24551dc70403ef8bf8f4") as client:        # Save to file
        # Get bytes
        audio_data = client.audio.speech.create(
            text="안녕하세요",
            language_iso_code="ko",
            mime_type="audio/wav",
            speaking_rate=15
    )
    with open("output.wav", "wb") as f:
            f.write(audio_data)
    print("Audio saved to: output.wav")  # 파일명 수정

except Exception as e:
    print(f"An error occurred: {e}")
    print("API 키를 올바르게 설정했는지, 그리고 네트워크 연결이 정상인지 확인하십시오.")


# WAV 파일 재생 (위 코드에 이어서)
try:
    wf = wave.open("output.wav", 'rb')
    p = pyaudio.PyAudio()
    stream = p.open(format=p.get_format_from_width(wf.getsampwidth()),
                    channels=wf.getnchannels(),
                    rate=wf.getframerate(),
                    output=True)
    data = wf.readframes(1024)
    while data:
        stream.write(data)
        data = wf.readframes(1024)
    stream.stop_stream()
    stream.close()
    p.terminate()
    wf.close()
except Exception as e:
    print(f"재생 중 오류 발생: {e}")