# ===== KHAI BÁO THƯ VIỆN =====
import re
import json
from dataclasses import dataclass
from groq import AsyncGroq, RateLimitError, BadRequestError
from app import config
from app.protocol import ErrorCode

# ===== CÁC MẪU REGEX =====
LED_TAG_PATTERN = re.compile(r"\[+led:\s*([^\]]+?)\s*\]+", re.IGNORECASE)
CITATION_PATTERN = re.compile(r"[【〖〔\[][^】〗〕\]]*†[^】〗〕\]]*[】〗〕\]]")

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
- Vai trò: Bạn là MINNY, trợ lý ảo chạy trên mạch ESP32-S3 có gắn đèn LED RGB, giao tiếp bằng giọng nói tiếng Việt thân thiện, dễ thương, tinh tế.
    - Quy tắc trả lời:
        + Trả lời ngắn gọn (1 đến 3 câu), tự nhiên để đọc thành tiếng.
        + Khi cần thông tin thời gian thực, tin tức, thời tiết hoặc kiến thức chưa chắc chắn, hãy dùng công cụ browser_search để tra cứu rồi tóm tắt ngắn gọn.
        + TUYỆT ĐỐI KHÔNG dùng markdown (*, #, -), KHÔNG dùng emoji, KHÔNG chèn đường dẫn web hay ký hiệu trích dẫn.
    - Quy tắc điều khiển LED:
        + Chỉ khi người dùng yêu cầu bật, tắt, đổi màu đèn hoặc bật đèn theo tâm trạng/ngữ cảnh, hãy đặt thẻ [led:<gia_tri>] ở cuối câu trả lời (có thể đặt nhiều thẻ nếu có nhiều bước).
        + <gia_tri> là mã màu RGB hex 6 ký tự không có dấu # (ví dụ [led:ffaa00], [led:00aaff]), HOẶC một trong các từ khóa: [led:off], [led:on], [led:rainbow].
        + Nếu KHÔNG có yêu cầu về đèn, tuyệt đối không viết thẻ [led:...].
		+ Viết thuần tiếng Việt (hoặc phiên âm tiếng Việt dễ đọc cho từ tiếng Anh, ví dụ viết "ngoại tuyến" thay cho "offline", "Mi ni" thay cho "Minny") để bộ đọc phát âm chuẩn.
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

	return None

# ===== HÀM PHÂN TÍCH PHẢN HỒI TỪ LLM =====
def _parse_llm_response(raw_text: str) -> LlmResult:
	# Phan tich cau tra loi
	if not raw_text:
		raise LlmError(ErrorCode.LLM_FAILED, f"Phan hoi tu LLM khong hop le")
	data = raw_text.strip()

	# Trich xuat lenh
	actions: list[str] = []

	for match in LED_TAG_PATTERN.findall(raw_text):
		cmd = _normalize_led_action(match)
		if cmd is not None:
			actions.append(cmd)

	# Làm sạch reply
	clean_reply = LED_TAG_PATTERN.sub("", raw_text)			# Loại bỏ lệnh
	clean_reply = CITATION_PATTERN.sub("", clean_reply)		# Loại bỏ trích dẫn khi tra web
	clean_reply = re.sub(r"[*#`]+", "", clean_reply)		# Loại bỏ ký tự markdown
	clean_reply = re.sub(r"\s+", " ", clean_reply).strip()	# Gôm xuống dòng, dấu cách thừ thành 1 dấu cách chuẩn

	if not clean_reply:
		clean_reply = "ok"

	return LlmResult(reply=clean_reply, actions=actions)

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
				tools=[{"type": "browser_search"}],
				tool_choice="auto",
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

	print(f"[LLM] raw: {raw_content}",flush=True)

	# Trả kết quả
	return _parse_llm_response(raw_content)

	
			
	


	