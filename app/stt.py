# ===== KHAI BÁO THƯ VIỆN =====
import io
import wave
from groq import AsyncGroq
from app import config
from app.protocol import ErrorCode

# ===== STT ERROR CODE =====
class SttError(Exception):
    """"""
    def __init__(self, code: ErrorCode, message: str):
     super().__init__(message)
     self.code = code
     self.message = message

# ===== BIẾN TOÀN CỤC =====
_client: AsyncGroq | None = None

# ===== HÀM KHỞI TẠO GROQ CLIENT =====  
def _get_client() -> AsyncGroq:
	global _client
	if not config.GROQ_API_KEY:
		raise SttError(ErrorCode.STT_FAILED, "Thieu GROQ_API_KEY")

	if _client is None:
		_client = AsyncGroq(api_key=config.GROQ_API_KEY, timeout=config.STT_TIMEOUT_S)

	return _client

# ===== TẠO FILE WAV TRÊN RAM 	=====
def _pcm_to_wav_buffer(pcm_bytes: bytes) -> io.BytesIO:
	buf = io.BytesIO()
	with wave.open(buf, "wb") as f:
		f.setnchannels(config.CHANNELS)
		f.setsampwidth(config.SAMPLE_WIDTH)
		f.setframerate(config.SAMPLE_RATE)
		f.writeframes(pcm_bytes)

	buf.seek(0)
	buf.name = "audio.wav"
	return buf

# ===== GOI API NHAN TEXT =====
async def transcribe_pcm(pcm_bytes: bytes) -> str:
	# Kiem tra do dai am thanh
	if len(pcm_bytes) < config.MIN_STT_AUDIO_BYTES:
		raise SttError(ErrorCode.AUDIO_TOO_SHORT, "Am thanh qua ngan")

	# Dong goi file wav
	wav_buf = _pcm_to_wav_buffer(pcm_bytes)
	client = _get_client()

	# Goi API Whisper
	try:
		result = await client.audio.transcriptions.create(
			file=wav_buf,
			model=config.STT_MODEL,
			language=config.STT_LANGUAGE,
			response_format="text",
			temperature=0.2

		)
	except Exception as e:
		raise SttError(ErrorCode.STT_FAILED, f"Loi STT: {e}")

	# Lam sach ket qua
	text = str(result).strip()
	if not text:
		raise SttError(ErrorCode.STT_EMPTY, "Khong nhan ra loi noi")

	return text
