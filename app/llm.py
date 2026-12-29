# ===== KHAI BÁO THƯ VIỆN =====
import json
from dataclasses import dataclass
from groq import AsyncGroq, RateLimitError, BadRequestError
from app import config
from app.protocol import ErrorCode

# ===== LLM ERROR CODE =====
class LlmError(Exception):
	""""""
	def __init__(self, code: ErrorCode, message: str):
		super().__init__(message)
		self.code = code
		self.message = message

# ===== LLM RESULT =====
@dataclass
class LlmResult:
	reply: str
	actions: list[str]

# ===== BIẾN TOÀN CỤC =====
_client: AsyncGroq | None = None

# ===== HÀM KHỞI TẠO GROQ CLIENT =====  
def _get_client() -> AsyncGroq:
	global _client
	if not config.GROQ_API_KEY:
		raise LlmError(ErrorCode.LLM_FAILED, "Thieu GROQ_API_KEY")

	if _client is None:
		_client = AsyncGroq(api_key=config.GROQ_API_KEY, timeout=config.LLM_TIMEOUT_S)

	return _client

# ===== SYSTEM_PROMPT =====
SYSTEM_PROMPT = """
	- Vai trò: Bạn là MINNY, trợ lý ảo chạy trên mạch ESP32-S3 có gắn đèn LED RGB, giao tiếp bằng giọng nói tiếng Việt thân thiện, tự nhiên, tinh tế.
	- Định dạng bắt buộc: Luôn trả về duy nhất một đối tượng JSON có đúng 2 khóa: {"reply": "...", "actions": [...]}.
	- Quy tắc trả lời: Trả lời ngắn gọn (1 đến 3 câu), tự nhiên để đọc thành tiếng. KHÔNG dùng ký tự markdown (*, #, -), KHÔNG dùng emoji hay đường dẫn web.
	- Quy tắc điều khiển LED:
		+ Khi người dùng yêu cầu bật, tắt, đổi màu đèn hoặc bật đèn theo tâm trạng/ngữ cảnh, hãy thêm đối tượng {"led": "<gia_tri>"} vào mảng "actions".
		+ <gia_tri> là mã màu RGB hex gồm đúng 6 ký tự (không có dấu #, ví dụ "ffaa00" cho vàng ấm, "00aaff" cho xanh dịu, "ff3366" cho hồng), HOẶC một trong các từ khóa: "off" (tắt đèn), "on" (bật đèn), "rainbow" (hiệu ứng cầu vồng).
		+ Nếu người dùng KHÔNG yêu cầu liên quan đến đèn, để "actions": [].
"""

# ===== XỬ LÝ LỆNH ĐIỀU KHIỂN LED =====
def _normalize_led_action(raw_value: object) -> str | None:

	if not isinstance(raw_value, str):
		return None

	# Tiền xử lý
	cleaned = raw_value.strip().lstrip("#").lower()

	if cleaned in config.LED_SPECIAL_MODES:
		return f"led:{cleaned}"

	if len(cleaned) == 6 and all(c in config.HEX_CHARS for c in cleaned):
		return f"led:#{cleaned}"

# ===== HÀM PHÂN TÍCH PHẢN HỒI TỪ LLM =====
def _parse_llm_response(raw_text: str) -> LlmResult:
	# phân tích json
	try:
		data = json.loads(raw_text)
	except json.JSONDecodeError as e:
		raise LlmError(ErrorCode.LLM_FAILED, f"JSON tu LLM khong hop le: {e}") from e

	# Kiểm tra dict, bóc tách trường "reply"
	if not isinstance(data, dict):
		raise LlmError(ErrorCode.LLM_FAILED, f"Phan hoi tu LLM khong phai la oject (dict)")

	# Kiểm tra tính hợp lệ của reply
	raw_reply = data.get("reply")
	if not isinstance(raw_reply, str) or not raw_reply.strip():
		raise LlmError(ErrorCode.LLM_FAILED, "LLM phan hoi 'reply' khong hop le hoac rong")
	reply = raw_reply.strip()

	# Bóc tách actions
	raw_actions = data.get("actions", [])
	actions: list[str] = []

	if isinstance(raw_actions, list):
		for item in raw_actions:
			if isinstance(item, dict) and "led" in item:
				cmd = _normalize_led_action(item["led"])
				if cmd is not None:
					actions.append(cmd)

	# Trả kết quả sạch
	return LlmResult(reply=reply, actions=actions)

# ===== GỌI LLM NHẬN TEXT =====
async def generate_reply(user_text: str, history: list[dict[str,str]]) -> LlmResult:

	# Xây dựng messages 
	messages = [{"role":"system", "content": SYSTEM_PROMPT}]
	for item in history:
		messages.append(item)
	messages.append({"role": "user", "content": user_text})

	# Khởi tạo client
	client = _get_client()
	raw_content = None
	last_error = None

	# Duyệt qua từng model
	for model in config.LLM_MODELS:
		try:
			response = await client.chat.completions.create(
				model=model,
				messages=messages,
				temperature=config.LLM_TEMPERATURE,
				max_tokens=config.LLM_MAX_TOKENS,
				reasoning_effort=config.LLM_REASONING_EFFORT,
				response_format={"type":"json_object"},
			)
			raw_content = response.choices[0].message.content
			break
		except (RateLimitError, BadRequestError) as e:
			last_error = e
			print(f"[LLM] Model {model} loi ({type(e).__name__}), thu model du phong...", flush=True)
			continue

		except Exception as e:
			raise LlmError(ErrorCode.LLM_FAILED, f"Loi LLM: {e}")

	if raw_content is None:
		raise LlmError(ErrorCode.LLM_FAILED, f"Tat ca cac model deu dat gioi han: {last_error}")

	# Trả kết quả
	return _parse_llm_response(raw_content)

	
			
	


	