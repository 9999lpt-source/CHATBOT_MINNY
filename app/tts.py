import asyncio
import os
import re
from collections.abc import AsyncIterator, Iterator
import av
from piper_tts.voice import PiperVoice
from app import config
from app.protocol import ErrorCode

# ===== TTS ERROR CODE =====
class TtsError(Exception):
	""""""
	def __init__(self, code: ErrorCode, message: str):
		super().__init__(message)
		self.code = code
		self.message = message

_voice: PiperVoice | None = None

# ===== LẤY MODEL TTS =====
def _get_voice() -> PiperVoice:
	global _voice
	if _voice is None:
		if not os.path.exists(config.TTS_MODEL_PATH):
			raise TtsError(ErrorCode.TTS_FAILED, f"Khong tim thay model TTS: {config.TTS_MODEL_PATH}")

		_voice = PiperVoice.load(config.TTS_MODEL_PATH)
		# _voice.config.length_scale = config.TTS_LENGTH_SCALE
		# _voice.config.noise_scale = config.TTS_NOISE_SCALE

	return _voice

# ===== TIỀN XỬ LÝ VĂN BẢN =====
def _normalize_tts_text(text: str) -> str:
	result = text.strip()
	for eng_word, vi_phonetic in config.TTS_PRONUNCIATION_MAP.items():
		pattern = rf"\b{re.escape(eng_word)}\b" # Thay thế từ tiếng Anh bằng tiếng Việt
		result = re.sub(pattern, vi_phonetic, result, flags=re.IGNORECASE)
	return result

# ===== LẶP QUA CÁC KHUNG =====
def _iter_pcm_frames(text: str) -> Iterator[bytes]:
	voice = _get_voice()
	src_rate = voice.config.sample_rate
	chunk_bytes = config.TTS_FRAME_SAMPLES * config.SAMPLE_WIDTH # 640 bytes
	pcm_buffer = bytearray()

	resampler = av.AudioResampler(
        format="s16",
        layout="mono",
        rate=config.SAMPLE_RATE,
    )

	for audio_chunk in voice.synthesize(text):
		raw_pcm = audio_chunk.audio_int16_bytes
		if not raw_pcm:
			continue

		# PCM 22050 Hz -> PCM 16000 Hz
		in_frame = av.AudioFrame(format="s16", layout="mono", samples=len(raw_pcm) // 2)
		in_frame.sample_rate = src_rate
		in_frame.planes[0].update(raw_pcm)

		for out_frame in resampler.resample(in_frame):
			pcm_buffer.extend(bytes(out_frame.planes[0]))
			while len(pcm_buffer) >= chunk_bytes:
				yield bytes(pcm_buffer[:chunk_bytes])
				del pcm_buffer[:chunk_bytes]

	# XẢ CÁC MẪU CÒN ĐỘNG TRONG resampler
	for out_frame in resampler.resample(None):
		pcm_buffer.extend(bytes(out_frame.planes[0]))
		while len(pcm_buffer) >= chunk_bytes:
			yield bytes(pcm_buffer[:chunk_bytes])
			del pcm_buffer[:chunk_bytes]

	# Khung cuối chưa đủ 640 byte -> đệm byte 0
	if len(pcm_buffer) > 0:
		pcm_buffer.extend(b"\x00" * (chunk_bytes - len(pcm_buffer)))
		yield bytes(pcm_buffer)

# ===== HÀM CHÍNH TTS =====
async def stream_tts_pcm(text: str) -> AsyncIterator[bytes]:
	clean_text = _normalize_tts_text(text)
	if not clean_text:
		raise TtsError(ErrorCode.TTS_FAILED, "Noi dung TTS rong")

	try:
		gen = _iter_pcm_frames(clean_text)
		while True:
			frame = await asyncio.to_thread(next, gen, None)
			if frame is None:
				break
			yield frame

	except asyncio.CancelledError:
		raise
	except TtsError:
		raise
	except Exception as e:
		raise TtsError(ErrorCode.TTS_FAILED, f"Loi TTS: {e}")
