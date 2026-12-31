import wave
from pathlib import Path
from piper_tts.voice import PiperVoice, SynthesisConfig

# Đổi tên file .onnx cho khớp với file bạn đã tải trong thư mục models/
MODEL_PATH = Path("models/vi_VN-vais1000-medium.onnx")
OUTPUT_WAV = Path("test_minny.wav")
text = "Hệ thống Mi ni đang chạy ở chế độ óp lai và đã sẵn sàng nhận lệnh."

def main() -> None:
    if not MODEL_PATH.exists():
        raise FileNotFoundError(f"Không tìm thấy model tại: {MODEL_PATH.resolve()}")

    print(f"Đang nạp model: {MODEL_PATH.name}...")
    voice = PiperVoice.load(str(MODEL_PATH))
    voice.config.length_scale = 1.0
    

    print("Đang tổng hợp giọng nói...")
    with wave.open(str(OUTPUT_WAV), "wb") as wav_file:
        # Piper tự động cấu hình sample_rate, channels (mono), sample_width (16-bit) vào wav_file
        voice.synthesize_wav(text, wav_file)

    print(f"Thành công! Đã lưu file âm thanh tại: {OUTPUT_WAV.resolve()}")

if __name__ == "__main__":
    main()