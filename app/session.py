# ========== KHAI BAO THU VIEN ==========
import asyncio
import os
import time
import wave
from datetime import datetime
from collections.abc import AsyncIterator

from fastapi import WebSocket

from app import config
from app.protocol import ClientMessage, ClientMsg, State, msg_state, msg_tts_start, msg_tts_end, msg_error, msg_command, ErrorCode
from app.stt import transcribe_pcm, SttError
from app.llm import generate_reply, LlmError
from app.tts import stream_tts_pcm, TtsError

class Session:
	def __init__(self, ws: WebSocket):
		self.ws = ws
		self.current_turn: int | None = None
		self.active = False

		self._out: asyncio.Queue = asyncio.Queue()
		self._sender_task: asyncio.Task | None = None   #Task của vòng dời Session
		self._turn_task : asyncio.Task | None = None    #Task của luot dang chay

		self._audio = bytearray()                        #Âm thanh của lượt đang thu
		self._start_time = 0.0
		self._last_frame_time = 0.0
		self._watchdog_task: asyncio.Task | None = None

		self._history: list[dict[str, str]] = []
		
	# ========== HÀNG ĐỢI - GỬI TIN ==========
	# ===== VÒNG ĐỜI SESSION =====
	def start(self) -> None:
		self._sender_task = asyncio.create_task(self._sender())
		
	async def close(self) -> None:
		self._stop_watchdog()
		await self._cancel_turn_task()  
		if self._sender_task is not None:
			self._sender_task.cancel()
			try:
				await self._sender_task
			except asyncio.CancelledError:
				pass
			self._sender_task = None
			
	# ===== NHẬN DỮ LIỆU TỪ BÊN NGOÀI =====
	def send(self, data: str | bytes) -> None:
		self._out.put_nowait(data)
		
	def _clear_outbox(self) -> None:
		while not self._out.empty():
			self._out.get_nowait()
			
	async def _cancel_turn_task(self) -> None:
		task = self._turn_task
		self._turn_task = None
		if task is not None and not task.done():
			task.cancel()
			try:
				await task
			except asyncio.CancelledError:
				pass
		self._clear_outbox()

	# ===== GIÁM SÁT LƯỢT THU ÂM =====
	def _start_watchdog(self, turn: int) -> None:
		self._stop_watchdog()
		self._watchdog_task = asyncio.create_task(self._watchdog(turn))

	def _stop_watchdog(self) -> None:
		task = self._watchdog_task
		self._watchdog_task = None
		if task is not None and not task.done():
			task.cancel()

	async def _watchdog(self, turn: int) -> None:
		while True:
			await asyncio.sleep(config.WATCHDOG_TICK_S)
			now = time.monotonic()
			if now - self._last_frame_time > config.NO_FRAME_TIMEOUT_S:
				await self._abort_audio(turn, "Khong co khung am thanh")
				return
			if now - self._start_time > config.TURN_TIMEOUT_S:
				await self._abort_audio(turn, "qua han cho audio_end")
				return

	async def _abort_audio(self, turn: int, reason: str) -> None:
		if turn != self.current_turn or not self.active:
			return
		self.active = False
		self._audio = bytearray()
		await self._cancel_turn_task()
		print(f"[SESSION] bo luot {turn}: {reason}", flush=True)

	# ===== NHẬN KHUNG ÂM THANH (nhị phân) =====
	async def on_audio_bytes(self, data: bytes) -> None:
		if not self.active:
			return
		if len(self._audio) + len(data) > config.MAX_AUDIO_BYTES:
			self._stop_watchdog()
			await self._abort_audio(self.current_turn, "vuot gioi han dung luong")
			return
		self._audio.extend(data)
		self._last_frame_time = time.monotonic()

	def _save_wav(self, turn: int) -> str | None:
		try:
			os.makedirs(config.WAV_DIR, exist_ok=True)
			name = f"turn{turn}_{datetime.now().strftime('%H%M%S')}.wav"
			path = os.path.join(config.WAV_DIR, name)
			with wave.open(path, "wb") as f:
				f.setnchannels(config.CHANNELS)
				f.setsampwidth(config.SAMPLE_WIDTH)
				f.setframerate(config.SAMPLE_RATE)
				f.writeframes(bytes(self._audio))
			print(f"[SESSION] da ghi {path}", flush=True)
			return path
		except OSError as e:
			print(f"[SESSION] ghi WAV loi: {e}", flush=True)
			return None
		
	# ===== NƠI DUY NHẤT GỬI ĐẾN WEBSOCKET =====
	async def _sender(self) -> None:
		try:
			while True:
				data = await self._out.get()
				if isinstance(data, bytes):
					await self.ws.send_bytes(data)
				else:
					await self.ws.send_text(data)
		except asyncio.CancelledError:
			raise
		except Exception as e:
			print(f"[SESSION] sender loi: {e}", flush=True)
	
	# ========== NHẬN TIN TỪ CLIENT ==========
	# ===== PHÂN LOAI TIN =====
	async def handle_message(self, m: ClientMessage) -> None:
		"""Nhận một tin ĐÃ được kiểm tra hợp lệ về định dạng"""
		if m.type == ClientMsg.AUDIO_START:
			await self._on_audio_start(m.turn)
		if m.type == ClientMsg.AUDIO_END:
			self._on_audio_end(m.turn)
		if m.type == ClientMsg.CANCEL:
			await self._on_cancel(m.turn)
			
	# ===== XỬ LÝ TIN audio_start =====
	async def _on_audio_start(self, turn: int) -> None:
		if self.current_turn is not None and turn <= self.current_turn:
			print(f"[SESSION] bo audio_start cu/trung: turn = {turn}", flush=True)
			return
		await self._cancel_turn_task() 
		self.current_turn = turn
		self.active = True
		self._audio = bytearray()
		self._start_time = time.monotonic()
		self._last_frame_time = self._start_time
		self._start_watchdog(turn)
		print(f"[SESSION] bat dau luot {turn}", flush=True) 
	   
	# ===== XỬ LÝ TIN audio_end ===== 
	def _on_audio_end(self, turn: int) -> None:
		if turn != self.current_turn or not self.active:
			print(f"[SESSION] bo audio_end sai luot: turn = {turn}", flush=True)
			return
		self.active = False
		self._stop_watchdog()
		seconds = len(self._audio) / config.BYTES_PER_SECOND
		print(f"[SESSION] ket thuc luot {turn}: {len(self._audio)} bytes ({seconds:.2f} giay)", flush=True)
		wav_path: str | None = None
		if config.SAVE_WAV:
			wav_path = self._save_wav(turn)

		pcm_bytes = bytes(self._audio)
		self._turn_task = asyncio.create_task(self._ai_pipeline(turn, pcm_bytes))

	# ===== HÀM HỖ TRỢ GIẢI MÃ MP3 -> PCM TỪ EDGE =====
	async def _stream_pcm(self, turn: int, pcm_stream: AsyncIterator[bytes]) -> int:
		frame_duration_s = config.TTS_FRAME_SAMPLES / config.SAMPLE_RATE
		started = False
		start_stream = 0.0
		frame_idx = 0

		try:
			async for chunk in pcm_stream:
				if not chunk:
					continue

				# Gửi tts_start
				if not started:
					self.send(msg_tts_start(turn))
					started = True
					start_stream = time.monotonic()

				# Gửi dữ liệu
				self.send(chunk)

				# Bơm nhanh TTS_BURST_FRAMES đầu, sau đó giữ nhịp 20ms/khung
				if frame_idx >= config.TTS_BURST_FRAMES:
					paced_idx = frame_idx - config.TTS_BURST_FRAMES + 1
					target_time = start_stream + paced_idx * frame_duration_s
					sleep_time = target_time - time.monotonic()
					if sleep_time > 0:
						await asyncio.sleep(sleep_time)
				else:
					await asyncio.sleep(0)

				frame_idx += 1
			
		finally:
			if started:
				self.send(msg_tts_end(turn))

		return frame_idx
		

	# ===== CHAY CHU TRINH AI =====
	async def _ai_pipeline(self, turn: int, pcm_bytes: bytes) -> None:

		try:
			# ----- TRANSCRIBE -----
			# Gửi yêu cầu đến STT
			self.send(msg_state(turn, State.TRANSCRIBING))

			try:
				t0 = time.monotonic()
				text = await transcribe_pcm(pcm_bytes)
			except SttError as e:
				print(f"[SESSION] luot {turn} STT loi ({e.code.value}):{e.message}", flush=True)
				self.send(msg_error(turn, e.code, e.message))
				return
			
			print(f"[SESSION] luot {turn} nghe duoc ({time.monotonic() - t0:.2f}s): {text}", flush=True)
			
			# ----- THINKING -----
			# Gửi yêu cầu đến LLM
			self.send(msg_state(turn, State.THINKING))
			t0 = time.monotonic()

			try:
				llm_res = await generate_reply(text, self._history)
			except LlmError as e:
				print(f"[SESSION] luot {turn} LLM loi ({e.code.value}): ({e.message})", flush=True)
				self.send(msg_error(turn, e.code, e.message))
				return

			dt = time.monotonic() - t0

			# Cập nhật lịch sử trò chuyện
			self._history.append({"role": "user", "content": text})
			self._history.append({"role": "assistant", "content": llm_res.reply})
			max_messages = config.MAX_HISTORY_TURNS * 2
			if len(self._history) > max_messages:
				self._history = self._history[-max_messages:]

			# Gửi lệnh xuống esp32 (nếu có)
			if llm_res.actions:
				self.send(msg_command(turn, llm_res.actions))

			print(f"[SESSION] luot {turn} AI dap ({dt:.2f}s) actions={llm_res.actions}: {llm_res.reply}", flush=True)

			# ----- SPEAKING (TTS) -----
			t0 = time.monotonic()

			try:
				frame_count = await self._stream_pcm(turn, stream_tts_pcm(llm_res.reply))

			except TtsError as e:
				print(f"[SESSION] luot {turn} TTS loi ({e.code.value}): {e.message}", flush=True)
				self.send(msg_error(turn, e.code, e.message))
				return

			if not frame_count:
				print(f"[SESSION] luot {turn} TTS khong co am thanh", flush=True)
				self.send(msg_error(turn, ErrorCode.TTS_FAILED, "TTS khong tao duoc am thanh"))
				return

			print(f"[SESSION] luot {turn} da phat xong ({frame_count} khung, {time.monotonic() - t0:.2f}s)", flush=True)

		except asyncio.CancelledError:
			print(f"[SESSION] luot {turn} bi huy giua chung", flush=True)
			raise


	# ===== XỬ LÝ TIN cancel =====  
	async def _on_cancel(self, turn: int | None = None) -> None:
		if turn is not None and turn != self.current_turn:
			print(f"[SESSION] bo cancel sai luot: turn = {turn}", flush=True)
			return
		if self.current_turn is None:
			return
		await self._cancel_turn_task() 
		self._stop_watchdog()
		self._audio = bytearray()
		self.active = False
		print(f"[SESSION] huy luot {self.current_turn}", flush=True)