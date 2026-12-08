# CHAT_BOT MINNY — KẾ HOẠCH, BẢN BÀN GIAO VÀ TIÊU CHÍ NGHIỆM THU
Cập nhật: 2026-12-08
Nguồn đối chiếu: plan.txt trên hai repo, firmware main.cpp/vad.cpp/vad.h/config.h, log và kết quả thử nghiệm đã trao đổi.
Trạng thái: đang ở chặng 4c, bước 4c-2c-4a (quan sát nền động); không còn hạn chót 20/12.

> NGUYÊN TẮC XUYÊN SUỐT
> “Hiểu đủ sâu để làm đúng. Kiểm thử đủ chắc để tin tưởng. Hoàn thành đủ tốt để đi tiếp.”

## 0. TRIẾT LÝ, VAI TRÒ VÀ QUY TRÌNH HỌC
- MINNY là dự án học tập tạo ra sản phẩm thật. Mục tiêu kép: hệ thống vận hành tin cậy và người phát triển hiểu được kiến trúc, dữ liệu, thuật toán, quyết định kỹ thuật.
- Không có deadline hoàn thành cố định; mốc 20/12 được bỏ. Không suy diễn rằng bỏ deadline đồng nghĩa với được trì hoãn vô hạn.
- Giữ lộ trình từ chặng 1 đến chặng 7, kiến trúc module và nguyên tắc an toàn đã chốt. Chỉ thay đổi thứ tự khi có phụ thuộc kỹ thuật rõ ràng, ghi lại lý do.
- Người học tự viết 100% code lõi (Session, protocol, state machine, wsClient, VAD, micCapture). Người hướng dẫn giải thích, chia nhiệm vụ nhỏ, review code thực, góp ý trọng tâm; không đổ cả module lớn vào một lần. Công cụ thử/HTML portal có thể sao chép.
- Mỗi bước: MỤC TIÊU → GIẢI THÍCH → DỰ ĐOÁN (kèm công thức nếu thích hợp) → TỰ VIẾT → TEST CHỌN LỌC → REVIEW → NGHIỆM THU → GHI NỢ (nếu có). Câu hỏi tự kiểm tra dùng khi giúp hiểu quyết định quan trọng, không rập khuôn.
- Chấm bài trung thực: nói rõ đúng/sai/đúng một phần; phân biệt kết quả đúng với lý do đúng. Khi sai, chỉ ra nguyên nhân và sửa nhận định.
- Chỉ thử phá các tình huống vận hành có ý nghĩa (mất mạng, buffer đầy, nhấn dồn, trạng thái cạnh tranh, sai thứ tự, mất dữ liệu) hoặc để chứng minh một bảo vệ cần thiết. Không kéo dài test vì lỗi cú pháp hiển nhiên hoặc thêm nhiều biến thể không tạo bằng chứng mới.
- Review code đúng phiên bản người học đã push lên GitHub hoặc code họ cung cấp; nếu repo chưa cập nhật phải nói rõ. Khi phân tích log, không lấy timestamp Serial Monitor làm thước đo trễ tuyệt đối.
- Sau MỖI BƯỚC ĐỦ LỚN: cập nhật plan.txt và đẩy bản đồng bộ lên cả hai repository. Bước đủ lớn = nghiệm thu một tiểu mốc chức năng (VD: 4c-2c-4 hoàn thành, 4c SpeechEnd hoàn thành, 4d tích hợp đạt), không cần commit plan cho từng lỗi in log.

### 0.1. CỔNG NGHIỆM THU — ĐẠT / GHI NỢ / CHƯA ĐẠT
- ĐẠT: chức năng cốt lõi đúng mục tiêu, bằng chứng đại diện đủ, người học giải thích được luồng xử lý, không còn lỗi nghiêm trọng biết trước. Chuyển bước.
- ĐẠT CÓ ĐIỀU KIỆN: chức năng cốt lõi đạt; điểm hạn chế KHÔNG làm sai dữ liệu/kiến trúc và không chặn phụ thuộc bước kế tiếp. Ghi nợ kèm điều kiện tái hiện, hậu quả, khi nào phải quay lại. Chuyển bước.
- CHƯA ĐẠT: có nguy cơ hỏng bộ nhớ, mất/sai PCM, vi phạm thứ tự giao thức, race condition, deadlock, không phục hồi khi lỗi, hoặc bước sau phụ thuộc trực tiếp. Phải xử lý trước.
- Giới hạn thử nghiệm theo RỦI RO chứ không theo ngày: một đường bình thường, trường hợp biên quan trọng và một kịch bản lỗi liên quan (khi thích hợp). Không tự mở nhánh tối ưu mới nếu chưa có bằng chứng cần nó.
- Mọi tối ưu ngoài phạm vi như high-pass phức tạp, ADPCM, tinh chỉnh vi mô, nhiều loại tiếng ồn được ghi nợ/backlog, không làm ngay trừ khi cản trở chức năng tối thiểu.

### 0.2. CẬP NHẬT KẾ HOẠCH THEO MỐC
Mỗi lần cập nhật ghi:
1) Ngày, mốc vừa nghiệm thu và liên kết commit/log liên quan (nếu có).
2) Điều kiện đã thử; dự đoán so với thực tế; giới hạn của kết luận.
3) Trạng thái các mốc kế tiếp và nợ kỹ thuật phát sinh.
4) % hoàn thành theo cùng thước đo ở mục 8; không tự sửa % theo cảm giác.
Không thay đổi lộ trình cũ trong im lặng; việc đổi phạm vi phải có lý do.

## 1. MỤC TIÊU SẢN PHẨM
Nhấn nút một lần → ESP32 vào chế độ nghe → VAD phát hiện bắt đầu nói → gửi pre-roll và PCM 16 kHz / 16-bit / mono qua WebSocket → tự xác định hết câu → server STT tiếng Việt (Groq Whisper) → LLM (Groq) → TTS (edge-tts) hoặc lệnh/nhạc → stream PCM về ESP32 phát loa → quay lại nghe; nếu không nói trong 4 giây thì về chờ.
Tiêu chuẩn MVP: có một vòng hội thoại thật, ổn định trong điều kiện đặt micro hợp lý, có timeout và lỗi rõ ràng. Không bắt buộc chống được quạt thổi trực tiếp vào lỗ micro.

## 2. PHẦN CỨNG VÀ MÔI TRƯỜNG (GIỮ TỪ KẾ HOẠCH GỐC)
- ESP32-S3 N16R8; PSRAM octal 8 MB đã kiểm tra; PlatformIO espressif32@7.0.1 / Arduino core 2.0.17 / C++11; legacy I2S driver/i2s.h.
- Mic INMP441 trái (L/R nối GND) I2S_NUM_1 RX: SCK GPIO5, WS GPIO4, SD GPIO6. Chân phải từng đọc toàn 0; đã xác nhận chọn trái.
- OLED SSD1306 128×64: SDA GPIO41 / SCL GPIO42, U8g2 HW_I2C. Nút GPIO2 INPUT_PULLUP. Biến trở 100 kΩ GPIO1 ADC; LED RGB GPIO48.
- Loa 3Ω/8W + MAX98357A I2S_NUM_0 TX: BCLK GPIO15, LRCK GPIO16, DOUT GPIO7 (theo sơ đồ dự kiến, kiểm tra khi chặng 5).
- Firmware: https://github.com/9999lpt-source/CHATBOT_MINNY_ESP32S3
- Server: https://github.com/9999lpt-source/CHATBOT_MINNY
- Server Python 3.12 / FastAPI / uvicorn; local: `uvicorn app.main:app --host 0.0.0.0 --port 8000`; sau đó Render/TLS. Git phải bỏ qua .env, API keys, recordings/, .venv.
- Lib đã ghim trong kế hoạch gốc: ArduinoJson 7.4.3, WebSockets 2.7.3, U8g2 2.36.18; kiểm tra platformio.ini thực tế khi nâng cấp.

## 3. KIẾN TRÚC VÀ QUY TẮC BẮT BUỘC
- Module sở hữu trạng thái riêng và có API .h/.cpp; main.cpp điều phối qua callback/cờ/queue; module không tự gọi chéo tùy tiện.
- Một task duy nhất đụng OLED/I2C; một Network_Task duy nhất sở hữu WebSocket; Mic_Task duy nhất sở hữu callback PCM và VAD. Button_Task chỉ phát tín hiệu, không đụng VAD trực tiếp.
- Callback Mic_Task phải ngắn: không Serial dài, không cấp phát động, không chờ mạng/mutex lâu, không sleep; sai khung PCM phải được báo lỗi, không âm thầm bỏ mẫu giữa câu.
- PCM mono 16 kHz, signed 16-bit, khung 320 mẫu / 20 ms / 640 byte; mục tiêu 50 khung/giây. MIC_SHIFT=15 là giá trị tạm, chốt khi nghe WAV thật.
- Queue cấu trúc cố định, xQueueSend(..., 0) ở luồng ưu tiên cao; số bản ghi rơi phải đo được. Quan hệ liên task cần đúng ownership, thứ tự và timeout. volatile không thay thế đồng bộ hóa cho mọi kiểu truy cập; std::atomic/queue cho trường hợp cần thiết.
- StreamBuffer 160 KB ở PSRAM; Network_Task phát audio nhị phân. Network_Task chỉ gửi trong lượt hợp lệ và phải gửi audio_end sau khi hoàn tất dữ liệu của lượt; Mic_Task không gọi WebSocket trực tiếp.
- Khung audio là dữ liệu nhị phân không gắn turn; điều khiển JSON có turn; server Session lọc turn và giữ thứ tự. Lượt mới hủy lượt cũ đúng quy tắc, không để audio rơi vào lượt khác.
- initXxx() không chặn; tác vụ lâu trong task riêng; trạng thái chờ bên ngoài phải có timeout; ưu tiên mic > network > OLED.
- Lỗi phải nhìn thấy được. Stack task phải đo lại sau thay đổi lớn; giữ dư an toàn. USB CDC delay đầu setup để tránh mất log; timestamp trình Serial có thể trì hoãn vài giây, khi đo dùng millis().

## 4. GIAO THỨC ESP32 ↔ SERVER
- Endpoint: `/ws/minny`.
- ESP32 → server: `{"type":"audio_start","turn":N}`, PCM nhị phân liên tục, `{"type":"audio_end","turn":N}`, hoặc `{"type":"cancel"}` (turn tùy chọn).
- Server → ESP32: state (transcribing, thinking), command (LED), tts_start, tts_end, error (code, message, recoverable); music_title sau này.
- Server theo Session, turn tăng, loại bỏ lượt cũ, hủy/close sạch; không gộp audio giữa các lượt. Firmware lọc phản hồi turn cũ.
- Mức tham chiếu trong bản gốc: MAX_AUDIO_BYTES=640000 (~20 s), firmware max lời nói 15 s; NO_FRAME_TIMEOUT_S=6; TURN_TIMEOUT_S=25; StreamBuffer 160 KB ~5,12 s tại 32 KB/s. Khi triển khai xác nhận lại giá trị hiện hành ở hai đầu.

## 5. TIẾN ĐỘ THỰC TẾ — 2026-12-08
Ký hiệu: [x] đã có bằng chứng, [~] đang làm hoặc chưa đủ bằng chứng, [ ] chưa làm.

### Chặng 1 — Nền server [x]
Config, protocol, FastAPI main, thử endpoint: hoàn thành theo bản bàn giao gốc.

### Chặng 2 — Session [x]
Turn, sender queue, hủy lượt, close; fake_esp32 kịch bản 1-3: hoàn thành theo bản bàn giao gốc.
Nợ: bài test _clear_outbox() nhạy hơn, xem lại khi chặng 5.

### Chặng 3 — WebSocket firmware [x]
3a kết nối; 3b queue control + nút; 3c nhận tin + OLED + lọc turn; 3d heartbeat. Đã thực hiện theo bản bàn giao gốc; kiểm tra lại TLS/proxy khi chặng 7.

### Chặng 4 — Micro, VAD, ghi âm [~]
[x] 4a: INMP441 kênh trái, khung PCM, RMS/peak, MIC_SHIFT tạm.
[x] 4b-1: server nhận nhị phân, watchdog, ghi WAV; normal/stall/long đã thử.
[x] 4b-2a: callback Mic_Task 320 mẫu / 20 ms, đo ~50 khung/giây; không blocking.
[x] 4b-2b: firmware đã có wsPushAudio/StreamBuffer + Network_Task gửi audio (thể hiện ở code đang dùng và các phiên thử trước). Giữ tiêu chí đo trường hợp mạng khựng.
[x] 4b-2c: nhấn nút gửi audio_start → 5 giây PCM → audio_end; chức năng trên đường legacy đã qua thử theo tiến độ hội thoại.
[~] 4b-3: NGHE WAV giọng thật và chốt MIC_SHIFT cuối; chưa có bằng chứng nghiệm thu đầy đủ trong bản rà soát này, cần đối chiếu log/file khi có dịp. Không đánh dấu xong nếu chưa kiểm chứng.

4c — VAD (không được lẫn trạng thái kết thúc VAD với chatbot state machine ở 6e):
[x] 4c-2a: RMS 64-bit sum-of-squares / sqrtf cho khung 320 mẫu.
[x] 4c-2c-1: hiệu chuẩn 25 khung / 500 ms, lấy median nền; Calibrated phát một lần.
[x] 4c-2c-2: ngưỡng start=max(3N, N+400), keep=max(2N,N+150), keep<start, clamp 32768; test biên đã qua.
[x] 4c-2c-3: Listening → Candidate xác nhận 5 khung >= startThreshold / 100 ms → Speaking, SpeechStart phát đúng một lần; test PCM và INMP441. Có hạn chế gió trực tiếp.
[~] 4c-2c-4a: bộ đệm 25 RMS nền hợp lệ trong Listening, median mới `backgroundNoise`, sự kiện `HasNewBackground=8`. Năm bài PCM giả đạt; CHƯA chốt test micro thật với báo cáo sự kiện 8 (main.cpp phải đưa sự kiện vào queue).
[ ] 4c-2c-4b: cập nhật noiseFloor CHẬM từ backgroundNoise đã lọc; giới hạn thay đổi và chặn học trong Candidate/Speaking; đồng bộ cập nhật threshold; thử PCM trước rồi mic thật.
[ ] 4c-2c-4c: kiểm thử thích nghi nền trong vận hành mục tiêu; không đòi chống gió cực mạnh.
[ ] 4c — Speaking/SpeechEnd: yêu cầu tối thiểu 200 ms tiếng nói đủ điều kiện; hết câu sau ~1200 ms im lặng, hysteresis keepThreshold; Rejected cho câu quá ngắn.
[ ] 4c — NoSpeech: chờ 4 giây không cất tiếng sau hiệu chuẩn thì kết thúc lượt nghe.
[ ] 4c — MaxDuration: tối đa 15 giây, dừng an toàn đúng một lần.
[ ] 4c — Pre-roll: đệm 300 ms PCM GỐC, không mất đầu từ; kiểm tra thứ tự/lượng khung, reset khi đổi phiên.
[ ] 4c — Nghiệm thu VAD tích hợp riêng (log/queue/INMP441): khởi đầu, kết thúc, timeout, lời quá ngắn, không phát sự kiện lặp, không ảnh hưởng 50 fps.

[ ] 4d — Ghép VAD với stream: nút chỉ bật nghe; khi SpeechStart mới gửi audio_start và mở turn; phát pre-roll + PCM; SpeechEnd mới audio_end; mạng lỗi/hết thời gian hủy lượt; server nhận WAV nguyên câu, không mất âm đầu hoặc dư đuôi quá mức; đảm bảo Network_Task/StreamBuffer giữ thứ tự.

### Chặng 5 — Loa và PCM về [ ]
MAX98357A/I2S_NUM_0 TX; ring buffer PSRAM ~256 KB; pre-buffer ~300 ms; volume biến trở; server stream PCM có điều tốc; nghe WAV thử. Kiểm tra bỏ đói task, underrun, reconnect. Viết lại test _clear_outbox() nhạy hơn. Quyết định WiFi.setSleep(false) bằng đo thực tế.

### Chặng 6 — AI và hội thoại [ ]
6a STT Groq Whisper tiếng Việt, đóng WAV trong bộ nhớ, thay fake pipeline; kiểm tra tài liệu hiện hành trước code.
6b Groq LLM + parser lệnh; lịch sử trong Session.
6c TTS edge-tts MP3 → PCM 16 kHz bằng thư viện phù hợp; kiểm tra tính khả thi/đường phát.
6d LED commands và controlLed (giữ giao thức nhất quán).
6e chatbot state machine IDLE/LISTENING/PROCESSING/SPEAKING/ERROR; một nơi duy nhất quyết định OLED/state; tự quay lại nghe; phục hồi lỗi.
6f music.py + music_title; có thể hoãn nếu MVP hội thoại cần được ưu tiên, nhưng giữ trong lộ trình.

### Chặng 7 — Triển khai và nghiệm thu toàn hệ [ ]
Ghim requirements; dựng môi trường sạch; Render, TLS 443/SSL và timeout cold-start; biến môi trường chứa secrets; tắt SAVE_WAV và tránh lưu dữ liệu giọng nói không cần; kiểm tra heartbeat qua proxy, stack qua TLS, mất mạng, lượt dồn, hồi phục. Docker/ADPCM chỉ khi có lý do kỹ thuật.

## 6. MỐC GẦN NHẤT VÀ ĐIỀU KIỆN CHUYỂN BƯỚC
**Đang thực hiện: 4c-2c-4a.**
- ĐÃ ĐẠT: 25×220 → backgroundNoise=220, event=8 tại khung 25; 24×220 + 550 → median 220; 1×700 đưa VAD sang Candidate nên không hoàn thành đủ 25 mẫu nền; 5×700 → SpeechStart không học nền; 20 mẫu → chưa phát báo cáo nền.
- VIỆC CÒN LÀM: main.cpp thêm `event == VadEvent::HasNewBackground` vào điều kiện đưa VadDiagReport vào queue (cùng báo cáo 25 khung và SpeechStart); vẫn chỉ reset thống kê theo cửa sổ 25 khung. Chạy micro thật vài phiên nền ổn định, kiểm tra backgroundNoise cập nhật mà noiseFloor/startThreshold/keepThreshold không đổi.
- Nên thêm tối đa 2 bài bổ sung có ích: hai đợt đủ 25 mẫu liên tiếp (220 rồi 300); Candidate ngắn xen giữa bộ đệm đang thu. Nếu đã có bằng chứng thì không kéo dài.
- NGHIỆM THU 4c-2c-4a rồi chuyển 4c-2c-4b. Chưa thêm high-pass hoặc phức tạp hóa thuật toán nhận diện gió ở bước này.

## 7. NỢ KỸ THUẬT / BACKLOG CÓ ĐIỂM QUAY LẠI
[Ưu tiên trước 4d] Kiểm tra pre-roll và gửi audio_end theo đúng thứ tự; không làm mất PCM hoặc trộn turn. Xác minh 4b-3 bằng nghe file WAV và MIC_SHIFT. Đây là phụ thuộc chức năng, không được lướt qua.
[Ưu tiên khi hoàn thiện VAD] Việc thu 25 mẫu nền hợp lệ có thể kéo dài nếu Candidate xuất hiện liên tục; mẫu cũ có thể không còn đại diện. Ghi nhận, chỉ thêm cơ chế hết hạn/cửa sổ trượt nếu thử thực tế cho thấy ảnh hưởng.
[Ưu tiên điều kiện lắp đặt] Gió quạt thổi TRỰC TIẾP vào INMP441 có thể làm noiseFloor lên 4708–9510 và miss SpeechStart; cũng có lần gây SpeechStart giả. Đưa micro ra gần như ngoài luồng gió trực tiếp đã cải thiện rõ rệt; KHÔNG gọi đó là kết quả thử nghiệm mút chắn gió. Vị trí lắp đặt tránh gió trực tiếp là yêu cầu thực tế cho MVP. Nếu vẫn lỗi trong vị trí sử dụng, cân nhắc bố trí lại micro, foam phù hợp hoặc thử high-pass VAD độc lập với PCM STT và test đối chứng.
[Chặng 5] _clear_outbox() test nhạy hơn trong điều kiện có audio PCM trong queue; kiểm tra độ trễ/underrun loa.
[Chặng 6e] Timeout phản hồi đầu tiên và sau audio_end; trạng thái OLED/WS chỉ do state machine quản lý, tránh chữ lỗi cũ và các task ghi đè; chuyển turnCounter vào chatbot; tự nghe tiếp.
[Chặng 7] TLS/Render heartbeat, cold start, stream PCM, stack, IP laptop không tĩnh/DHCP reservation, lastUserAction portal, giảm CORE_DEBUG_LEVEL; cân nhắc kiểm tra số khung mic thực nhận so với mục tiêu 50 fps.
[Tùy chọn sau MVP] ADPCM, Docker, bộ lọc ồn nâng cao, tối ưu RMS/queue nhỏ chưa gây vấn đề; không chặn các chặng.

## 8. CÁCH ĐO % TIẾN ĐỘ (NHẤT QUÁN, KHÔNG ĐỒNG NHẤT VỚI CÔNG SỨC)
Báo cáo hai cách:
A. **Tiến độ lộ trình theo CHẶNG**: 7 chặng có cùng trọng số 1/7 để dễ tái lập qua các kỳ. Chặng hoàn tất = 100%; chặng đang làm được ước lượng rõ từ các cụm chức năng và nêu lý do; chặng chưa làm = 0%.
B. **Trạng thái chất lượng**: nói rõ đã có bằng chứng gì và còn cổng nghiệm thu gì. Không giả vờ số % đo chính xác thời gian/độ khó.

Chốt tạm thời 2026-12-08:
- Chặng 1: 100%; Chặng 2: 100%; Chặng 3: 100%.
- Chặng 4: xấp xỉ 55% (4a đã đạt, 4b truyền PCM cơ bản đã đạt nhưng 4b-3 chưa xác minh, 4c đang làm phần nền động còn SpeechEnd/timeout/pre-roll, 4d chưa tích hợp).
- Chặng 5: 0%; Chặng 6: 0%; Chặng 7: 0%.
- Tổng: (100 + 100 + 100 + 55 + 0 + 0 + 0) / 7 = **50,7% ≈ 51% lộ trình**.
- Đây là CHỈ SỐ TIẾN ĐỘ THEO CHẶNG, KHÔNG PHẢI 51% thời gian hoặc độ khó đã hoàn thành: loa, AI, end-to-end, deploy có thể chiếm nhiều công sức hơn các chặng trước.
- Không tự điều chỉnh 55% cho mỗi commit nhỏ. Chỉ cập nhật sau nghiệm thu mốc đủ lớn với bằng chứng và lý do thay đổi; khi xong chặng 4 sẽ là 4/7 ≈ 57,1%.

## 9. BÀI HỌC VÀ GIỚI HẠN ĐÃ XÁC NHẬN
- Test chạy đúng chưa chắc thử đúng điều cần bảo vệ. Dự đoán trước, đối chiếu với hiện tượng và giới hạn kết luận.
- Không chặn Mic_Task: callback delay(100 ms) từng khiến tốc độ khung giảm mạnh mà số khung ngắn không báo lỗi; đo throughput riêng.
- Watchdog/timeout server phải tương thích với khả năng chịu nghẽn firmware; không gửi audio vào lượt đã chết.
- Phân lớp debug: raw mic → PCM/WebSocket/WAV → VAD → ghép stream → loa → AI; không điều tra tất cả tầng cùng lúc.
- RMS chỉ đo năng lượng, không chứng minh đó là tiếng nói; 5 khung Candidate lọc xung nhiễu ngắn nhưng không phân biệt hoàn toàn gió/giọng.
- `noiseFloor` và ngưỡng phải xuất phát cùng miền tín hiệu với RMS dùng so sánh (nếu có high-pass cho VAD thì hiệu chuẩn cũng phải dùng tín hiệu được lọc).
- Theo kinh nghiệm mới, tối ưu quá sớm cũng là một rủi ro tiến độ. Chốt đạt khi bằng chứng đủ, ghi nợ rõ và chuyển bước.

## 10. BÀN GIAO KHI MỞ CHAT MỚI
1. Đọc chính plan.txt này và bản code mới nhất trên GitHub (đặc biệt main.cpp, vad.cpp, vad.h, config.h, micCapture, wsClient; server session/main/protocol/config khi bước liên quan). Không dựa vào tên API từ trí nhớ.
2. Tóm tắt mục tiêu hiện tại, những gì đã có bằng chứng, phần chưa xác minh và một nhiệm vụ nhỏ nhất để tiếp tục; giữ phong cách mentor, người dùng tự viết code.
3. Đang ở 4c-2c-4a: bổ sung log HasNewBackground vào queue, thử micro thật và nghiệm thu; sau đó chuyển 4c-2c-4b để cập nhật noiseFloor chậm. Không quay lại 4b-2b chỉ vì bản plan cũ từng ghi vậy.
4. Khi hoàn thành tiểu mốc lớn, cập nhật plan.txt trên cả hai repo, ghi ngày/commit/log/tiêu chí nghiệm thu/nợ kỹ thuật và % theo mục 8.
5. Không đặt lại deadline 20/12 trừ khi người dùng chủ động yêu cầu trong tương lai.
