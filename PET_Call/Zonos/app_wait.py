import gradio as gr
import requests
import os

def call_zonos_api(
    text,
    speaker_audio,
    seconds,
    seed,
    speaking_rate,
    language_iso_code,
    mime_type
):
    # API 엔드포인트 및 헤더 설정 (실제 값으로 교체 필요)
    API_URL = "https://api.zyphra.com/zonos/v1/synthesize"
    API_KEY = "zsk-14b3e8deb602ee7d6b78366fea4fe8ae7b47a8d4852f24551dc70403ef8bf8f4"
    
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }
    
    # 음성 파일 처리
    if speaker_audio is not None:
        audio_path = speaker_audio
    else:
        audio_path = None
    
    payload = {
        "text": text,
        "speaker_audio": audio_path,
        "seconds": seconds,
        "seed": seed,
        "speaking_rate": speaking_rate,
        "language_iso_code": language_iso_code,
        "mime_type": mime_type
    }
    
    try:
        response = requests.post(API_URL, headers=headers, json=payload)
        response.raise_for_status()
        
        # 가정: API 응답이 오디오 파일을 반환함
        output_path = "output_audio.wav"
        with open(output_path, "wb") as f:
            f.write(response.content)
            
        return output_path
    
    except Exception as e:
        return f"Error: {str(e)}"

# Gradio 인터페이스 설정
with gr.Blocks() as demo:
    gr.Markdown("## Zonos API Text-to-Speech 테스트")
    
    with gr.Row():
        text_input = gr.Textbox(label="Input Text", lines=3)
        audio_input = gr.Audio(label="Reference Speaker Audio", type="filepath")
    
    with gr.Row():
        seconds_input = gr.Slider(minimum=1, maximum=120, value=10, label="Duration (seconds)")
        seed_input = gr.Number(value=42, label="Seed")
        speaking_rate_input = gr.Slider(minimum=0.5, maximum=2.0, value=1.0, label="Speaking Rate")
    
    with gr.Row():
        language_input = gr.Dropdown(
            ["en-US", "ko-KR", "ja-JP", "es-ES"],
            value="en-US",
            label="Language Code"
        )
        mime_type_input = gr.Dropdown(
            ["audio/wav", "audio/mpeg", "audio/ogg"],
            value="audio/wav",
            label="MIME Type"
        )
    
    submit_btn = gr.Button("Generate Speech")
    output_audio = gr.Audio(label="Generated Speech", type="filepath")
    
    submit_btn.click(
        fn=call_zonos_api,
        inputs=[
            text_input,
            audio_input,
            seconds_input,
            seed_input,
            speaking_rate_input,
            language_input,
            mime_type_input
        ],
        outputs=output_audio
    )

if __name__ == "__main__":
    demo.launch()