from zyphra import ZyphraClient
import gradio as gr
import torch
import pyaudio
import wave
import os

# API 클라이언트 초기화
client = ZyphraClient(api_key="zsk-14b3e8deb602ee7d6b78366fea4fe8ae7b47a8d4852f24551dc70403ef8bf8f4")

def update_ui(model_choice):
    """모델 선택에 따른 UI 동적 업데이트"""
    is_hybrid = "hybrid" in model_choice
    return [gr.update(visible=is_hybrid) for _ in range(8)]  # 8개 슬라이더 가시성 제어

def generate_audio(
    text,
    language,
    gender,
    speaking_rate,
    pitch_std,
    dnsmos,
    happiness,
    sadness,
    disgust,
    fear,
    surprise,
    anger,
    other,
    neutral,
    vq_score,
    cfg_scale,
    seed,
    randomize_seed,
    progress=gr.Progress()
):
    """Gradio용 오디오 생성 함수"""
    try:
        # 시드 범위 제한 (32-bit 정수)
        if randomize_seed:
            seed = torch.randint(0, 2147483647, (1,)).item()
        torch.manual_seed(seed)

        # 감정 딕셔너리 변환
        emotion_dict = {
            "happiness": float(happiness),
            "sadness": float(sadness),
            "disgust": float(disgust),
            "fear": float(fear),
            "surprise": float(surprise),
            "anger": float(anger),
            "other": float(other),
            "neutral": float(neutral)
        }

        # 성별 매핑
        gender_mapping = {
            "남성": "male",
            "여성": "female"
        }

        # API 호출
        audio_data = client.audio.speech.create(
            text=text,
            language_iso_code=language,
            gender=gender_mapping[gender],
            speaking_rate=float(speaking_rate),
            pitch_std=float(pitch_std),
            dnsmos_ovrl=float(dnsmos),
            emotion=emotion_dict,
            vq_score=float(vq_score),
            cfg_scale=float(cfg_scale),
            seed=int(seed),
            mime_type="audio/wav"
        )

        # 임시 파일 저장
        temp_file = f"temp_{seed}.wav"
        with open(temp_file, "wb") as f:
            f.write(audio_data)

        return temp_file, seed

    except Exception as e:
        raise gr.Error(f"생성 실패: {str(e)}")

def play_audio(file_path):
    """웹에서 오디오 자동 재생"""
    return file_path

with gr.Blocks(title="Zonos Advanced WebUI") as demo:
    gr.Markdown("# 🎤 Zonos 고급 웹 인터페이스")
    
    with gr.Row():
        with gr.Column(scale=2):
            model_choice = gr.Dropdown(
                label="모델 아키텍처",
                choices=["Zyphra/Zonos-v0.1-transformer", "Zyphra/Zonos-v0.1-hybrid"],
                value="Zyphra/Zonos-v0.1-hybrid"
            )
            
            text_input = gr.Textbox(
                label="입력 텍스트",
                placeholder="합성할 텍스트를 입력하세요...",
                lines=4,
                max_lines=8
            )
            
            language = gr.Dropdown(
                label="언어",
                choices=["en-us", "ko", "ja", "zh-cn"],
                value="en-us"
            )
            
        with gr.Column(scale=1):
            gr.Markdown("### 음성 파라미터")
            gender = gr.Radio(
                label="성별 선택",
                choices=["남성", "여성"],
                value="남성",
                interactive=True
            )
            speaking_rate = gr.Slider(5.0, 30.0, value=15.0, label="말하기 속도")
            pitch_std = gr.Slider(0.0, 300.0, value=45.0, label="피치 변화량")
            dnsmos = gr.Slider(1.0, 5.0, value=4.0, label="음질 점수 (DNSMOS)")
            
    with gr.Accordion("고급 설정", open=False):
        with gr.Row():
            vq_score = gr.Slider(0.5, 0.8, value=0.78, label="VQ 점수")
            cfg_scale = gr.Slider(1.0, 5.0, value=2.0, label="CFG 스케일")
            
        with gr.Row():
            seed = gr.Number(
                label="시드 값", 
                value=420, 
                precision=0,
                maximum=2147483647
            )
            randomize_seed = gr.Checkbox(label="랜덤 시드 사용", value=True)
            
        with gr.Accordion("감정 제어", open=False):
            with gr.Row():
                happiness = gr.Slider(0.0, 1.0, 1.0, label="행복")
                sadness = gr.Slider(0.0, 1.0, 0.05, label="슬픔")
            with gr.Row():
                disgust = gr.Slider(0.0, 1.0, 0.05, label="혐오")
                fear = gr.Slider(0.0, 1.0, 0.05, label="공포")
            with gr.Row():
                surprise = gr.Slider(0.0, 1.0, 0.05, label="놀라움")
                anger = gr.Slider(0.0, 1.0, 0.05, label="분노")
            with gr.Row():
                other = gr.Slider(0.0, 1.0, 0.1, label="기타")
                neutral = gr.Slider(0.0, 1.0, 0.2, label="중립")

    generate_btn = gr.Button("음성 생성", variant="primary")
    
    with gr.Row():
        audio_output = gr.Audio(label="생성된 음성", autoplay=True)
        seed_output = gr.Textbox(label="사용된 시드 값")
    
    # 이벤트 처리
    model_choice.change(
        fn=update_ui,
        inputs=model_choice,
        outputs=[happiness, sadness, disgust, fear, surprise, anger, other, neutral]
    )
    
    generate_btn.click(
        fn=generate_audio,
        inputs=[
            text_input,
            language,
            gender,
            speaking_rate,
            pitch_std,
            dnsmos,
            happiness,
            sadness,
            disgust,
            fear,
            surprise,
            anger,
            other,
            neutral,
            vq_score,
            cfg_scale,
            seed,
            randomize_seed
        ],
        outputs=[audio_output, seed_output]
    )

if __name__ == "__main__":
    demo.launch(
        server_name="0.0.0.0",
        server_port=7860,
        share=True,
        show_error=True
    )