#설치된 컴퓨터의 speaker id 확인

import sounddevice as sd

def list_audio_devices():
    """시스템의 모든 오디오 장치를 나열하고 정보를 출력합니다."""
    print("\n=== 오디오 장치 목록 ===")
    print("\n[출력 장치 (스피커)]")
    
    devices = sd.query_devices()
    
    # 출력 장치 (스피커) 나열
    for i, device in enumerate(devices):
        if device['max_output_channels'] > 0:  # 출력 채널이 있는 장치만
            print(f"\nDevice ID: {i}")
            print(f"이름: {device['name']}")
            print(f"채널 수: {device['max_output_channels']}")
            print(f"기본 샘플레이트: {device['default_samplerate']}")
            try:
                # 현재 기본 출력 장치 확인
                if i == sd.default.device[1]:
                    print("*** 현재 기본 출력 장치 ***")
            except:
                pass
            print("-" * 50)

    print("\n[입력 장치 (마이크)]")
    # 입력 장치 (마이크) 나열
    for i, device in enumerate(devices):
        if device['max_input_channels'] > 0:  # 입력 채널이 있는 장치만
            print(f"\nDevice ID: {i}")
            print(f"이름: {device['name']}")
            print(f"채널 수: {device['max_input_channels']}")
            print(f"기본 샘플레이트: {device['default_samplerate']}")
            try:
                # 현재 기본 입력 장치 확인
                if i == sd.default.device[0]:
                    print("*** 현재 기본 입력 장치 ***")
            except:
                pass
            print("-" * 50)

if __name__ == "__main__":
    try:
        list_audio_devices()
        
        # 현재 기본 장치 표시
        print("\n=== 현재 기본 장치 ===")
        print(f"기본 입력 장치 ID: {sd.default.device[0]}")
        print(f"기본 출력 장치 ID: {sd.default.device[1]}")
        
    except Exception as e:
        print(f"오류 발생: {str(e)}")

    input("\n아무 키나 누르면 종료됩니다...")
