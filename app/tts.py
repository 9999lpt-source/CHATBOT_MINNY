# ===== IMPORT CÁC THƯ VIỆN =====
import asyncio
import time
from collections.abc import AsyncIterator
import av
import edge_tts
from app import config
from app.protocol import ErrorCode

# ===== TTS ERROR CODE =====
class TtsError(Exception):
	""""""
	def __init__(self, code: ErrorCode, message: str):
		super().__init__(message)
		self.code = code
		self.message = message

async def stream_tts_pcm(text: str) -> AsyncIterator[bytes]:

	# Kiểm tra đầu vào
	clean_text = text.strip()
	if not clean_text:
		raise TtsError(ErrorCode.TTS_FAILED, "Noi dung TTS rong")

	# Chuẩn bị thông số
	chunk_bytes = config.TTS_FRAME_SAMPLES * config.SAMPLE_WIDTH #640 byte
	deadline = time.monotonic() + config.TTS_TIMEOUT_S
	pcm_buffer = bytearray()

	try:
		# Khởi tạo luồng edge
		communicate = edge_tts.Communicate(
			text=clean_text,
			voice=config.TTS_VOICE,
			rate=config.TTS_RATE,
			pitch=config.TTS_PITCH,
		)

		#Bộ giải mã mp3 - PCM
		codec = av.CodecContext.create("mp3", "r")
		resampler = av.AudioResampler(
			format="s16",
			layout="mono",
			rate=config.SAMPLE_RATE,
		)

		# nhận - giải mã Mp3 -> PCM
		async for chunk in communicate.stream():
			if time.monotonic() > deadline:
				raise TtsError(ErrorCode.TTS_FAILED, "Qua han cho TTS")

			if chunk["type"] != "audio":
				continue

			for packet in codec.parse(chunk["data"]):
				for frame in codec.decode(packet):
					for r_frame in resampler.resample(frame):
						pcm_buffer.extend(bytes(r_frame.planes[0]))

						# Cắt từng khung 640 byte đẩy ra ngoài
						while len(pcm_buffer) >= chunk_bytes:
							yield bytes(pcm_buffer[:chunk_bytes])
							del pcm_buffer[:chunk_bytes]

		# Đẩy phần âm thanh còn động lại trong bộ giải mã
		for packet in codec.parse(None):
			for frame in codec.decode(packet):
				for r_frame in resampler.resample(frame):
					pcm_buffer.extend(bytes(r_frame.planes[0]))

		for r_frame in resampler.resample(None):
			pcm_buffer.extend(bytes(r_frame.planes[0]))

		while len(pcm_buffer) >= chunk_bytes:
			yield bytes(pcm_buffer[:chunk_bytes])
			del pcm_buffer[:chunk_bytes]

		# Phần còn lại không đủ 640 byte -> chèn thêm byte 0
		if len(pcm_buffer) > 0:
			pcm_buffer.extend(b"\x00" * (chunk_bytes - len(pcm_buffer)))
			yield bytes(pcm_buffer)

	except asyncio.CancelledError:
		raise
	except TtsError:
		raise
	except Exception as e:
		raise TtsError(ErrorCode.TTS_FAILED, f"Loi TTS: {e}")

	finally:
		pcm_buffer.clear()


	