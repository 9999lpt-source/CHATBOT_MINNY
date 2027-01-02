# ========== IMPORT CÁC THƯ VIỆN ========== #
import os
from dotenv import load_dotenv

# Tải các biến môi trường trong .env
load_dotenv()

# ===== MẠNG =====
PORT = int(os.environ.get("PORT", "8000"))
HOST = "0.0.0.0"

#===== KHÓA API =====
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")

# ===== ÂM THANH =====
SAMPLE_RATE = 16000
SAMPLE_WIDTH = 2
CHANNELS = 1
BYTES_PER_SECOND = SAMPLE_RATE * SAMPLE_WIDTH * CHANNELS #32000

MAX_AUDIO_BYTES = BYTES_PER_SECOND * 20 # tối đa 20s (firmware 15s)
NO_FRAME_TIMEOUT_S = 6.0                # phải LỚN HƠN thời gian khựng firmware (5s)
TURN_TIMEOUT_S = 25.0                   # từ audio_start đến audio_end
WATCHDOG_TICK_S = 0.5

SAVE_WAV = True
WAV_DIR = "recordings"

# ===== STT =====
STT_MODELS = [
    "whisper-large-v3-turbo",
    "whisper-large-v3",
]
STT_LANGUAGE = "vi"
STT_TIMEOUT_S = 15.0
MIN_STT_AUDIO_BYTES = int(BYTES_PER_SECOND * 0.3)
STT_PROMPT = "Trợ lý ảo Minny, bật tắt đèn LED, hỏi đáp tiếng Việt."
STT_NO_SPEECH_PROB_MAX = 0.6
STT_HALLUCINATIONS = (
    "đăng ký kênh",
    "ủng hộ kênh",
    "subscribe",
    "hẹn gặp lại các bạn trong những video",
    "Cảm ơn các bạn đã theo dõi",
)

# ===== LLM =====
LLM_MODELS = [
    "openai/gpt-oss-20b",
    "openai/gpt-oss-20b"
]
LLM_TIMEOUT_S = 15.0
LLM_MAX_TOKENS = 2048
LLM_TEMPERATURE = 0.6
LLM_REASONING_EFFORT = "low"
LLM_ENABLE_SEARCH = True
MAX_HISTORY_TURNS = 6

LED_SPECIAL_MODES = {"on", "off", "rainbow"}
HEX_CHARS = set("0123456789abcdef")

# ===== TTS =====
TTS_MODEL_PATH = os.environ.get("TTS_MODEL_PATH", "models/Minny.onnx")
TTS_LENGTH_SCALE = 1.2             # > 1.0 đọc chậm rãi, tròn chữ hơn (mặc định 1.0)
TTS_NOISE_SCALE = 0.2
TTS_FRAME_SAMPLES = 320             # 20 ms ở 16000 Hz -> 640 byte
TTS_BURST_FRAMES = 15               # Bơm 15 khung đầu (300 ms) lấp đầy buffer loa
TTS_PRONUNCIATION_MAP = {
    "minny": "mi ni",
    "offline": "óp lai",
    "online": "on lai",
    "wifi": "wai phai",
    "server": "sơ vơ",
    "led": "lét",
    "esp32": "e ét pê ba hai",
    "ai": "ây ai",
    "ok": "ô kê",
}