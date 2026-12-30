import asyncio
import edge_tts

# Hai giọng tiếng Việt chuẩn của Microsoft Edge:
# - Nữ: "vi-VN-HoaiMyNeural"
# - Nam: "vi-VN-NamMinhNeural"
VOICE = "vi-VN-HoaiMyNeural"
TEXT = "Xin chào LPT! Đây là giọng đọc thử nghiệm từ thư viện edge-tts."
OUTPUT_FILE = "demo_voice.mp3"

async def main() -> None:
    communicate = edge_tts.Communicate(
        text=TEXT,
        voice=VOICE,
        rate="+50%",    # Tốc độ nói: "+10%" (nhanh hơn), "-10%" (chậm hơn)
        pitch="+20Hz",  # Cao độ: "+5Hz" (thanh hơn), "-5Hz" (trầm hơn)
    )
    await communicate.save(OUTPUT_FILE)
    print(f"Đã tạo xong file âm thanh: {OUTPUT_FILE}")

if __name__ == "__main__":
    asyncio.run(main())