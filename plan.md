# CHAT_BOT MINNY — KẾ HOẠCH, BÀN GIAO VÀ TIÊU CHÍ NGHIỆM THU

Cập nhật: 2026-12-26  
Trạng thái: Chặng 1, 2, 3, 4, 5 đạt (5/7 chặng — 71,4% tổng lộ trình).  
Tiếp theo: Chặng 6 — AI và hội thoại (STT Groq Whisper → LLM → TTS edge-tts → State machine).

> Hiểu đủ sâu để làm đúng. Kiểm thử đủ chắc để tin tưởng. Hoàn thành đủ tốt để đi tiếp.

## 0. Triết lý và quy trình học
- Dự án học tập tạo sản phẩm thật; hiểu kiến trúc, dữ liệu, thuật toán và quyết định kỹ thuật. Không deadline cố định; mốc 20/12 đã bỏ.
- Giữ lộ trình 7 chặng; chỉ đổi thứ tự vì phụ thuộc kỹ thuật, ghi lý do. Người học tự viết code lõi; mentor giải thích, chia bước nhỏ, review đúng code đã push; helper test/HTML portal có thể sao chép.
- Mục tiêu → giải thích → dự đoán → tự viết → test chọn lọc → review → nghiệm thu → ghi nợ. Không lặp test không tạo bằng chứng mới; không dùng timestamp Serial Monitor làm thước đo trễ tuyệt đối.
- `plan.md` ở repo firmware là nguồn kế hoạch chuẩn; cập nhật sau mốc đủ lớn, không duy trì song song plan.txt. Nếu cần bản tham chiếu ở repo server, trỏ về nguồn chuẩn.

### 0.1. Cổng nghiệm thu
- Đạt: chức năng cốt lõi đúng, bằng chứng đại diện đủ, hiểu luồng xử lý; chuyển bước.
- Đạt có điều kiện: hạn chế không chặn phụ thuộc, ghi điều kiện tái hiện, hậu quả và điểm quay lại; chuyển bước.
- Chưa đạt: mất/sai dữ liệu, race, deadlock, sai giao thức, không phục hồi hoặc chặn bước sau; sửa trước.
- Test theo rủi ro: đường bình thường, biên quan trọng, lỗi liên quan. Không tối ưu khi chưa có bằng chứng cần thiết.

### 0.2. Phân loại phát hiện khi review
- P0: nguy cơ hỏng bộ nhớ, deadlock, trộn PCM hoặc sai giao thức nghiêm trọng; sửa ngay.
- P1: lỗi chức năng cốt lõi, mất dữ liệu đáng kể, không phục hồi hoặc chặn phụ thuộc; sửa trước mốc liên quan.
- P2: hạn chế ít gặp, thường mất một lượt và có khả năng phục hồi; ghi nợ hoặc sửa nếu chi phí thấp.
- P3: tên, comment, dư thừa, tối ưu nhỏ; không chặn tiến độ.
- Đánh giá xác suất (phân biệt suy luận và số đo), hậu quả, khả năng phục hồi, chi phí/rủi ro sửa và ảnh hưởng bước sau. Không coi mọi race giả định là P0; không hạ mức lỗi nghiêm trọng chỉ vì hiếm. Nợ phải có điểm quay lại; nâng mức khi có bằng chứng mới.

### 0.3. Cập nhật theo mốc
Ghi ngày, commit/log nếu có, dự đoán và thực tế, giới hạn, nợ kỹ thuật, bước tiếp theo và % theo mục 8. Không tự đổi phạm vi trong im lặng.

## 1. Mục tiêu sản phẩm
Nhấn nút một lần → nghe → VAD phát hiện lời nói → gửi pre-roll và PCM 16 kHz/16-bit/mono qua WebSocket → tự kết thúc câu → Groq Whisper tiếng Việt → Groq LLM → edge-tts hoặc lệnh/nhạc → PCM về loa → tự nghe tiếp; không nói 4 giây thì về chờ. MVP ổn định ở vị trí micro hợp lý, có timeout và lỗi rõ ràng; không bắt buộc chống gió trực tiếp.

## 2. Phần cứng và môi trường
- ESP32-S3 N16R8, PSRAM octal 8 MB đã kiểm tra; PlatformIO espressif32@7.0.1, Arduino core 2.0.17, C++11, legacy I2S.
- INMP441 kênh trái L/R GND, I2S_NUM_1 RX: SCK5, WS4, SD6. OLED SSD1306 128×64 SDA41/SCL42 U8g2 HW_I2C; nút GPIO2 INPUT_PULLUP.
- MAX98357A + loa 3Ω/8W, I2S_NUM_0 TX: BCLK15, LRCK16, DOUT7; biến trở âm lượng 100 kΩ trên GPIO1 (ADC1); LED RGB48.
- Firmware: https://github.com/9999lpt-source/CHATBOT_MINNY_ESP32S3
- Server: https://github.com/9999lpt-source/CHATBOT_MINNY
- Python 3.12, FastAPI, uvicorn; local `uvicorn app.main:app --host 0.0.0.0 --port 8000`; Render/TLS sau. Bỏ qua .env, API keys, recordings/, .venv trong Git.
- Lib tham chiếu: ArduinoJson 7.4.3, WebSockets 2.7.3, U8g2 2.36.18; đối chiếu platformio.ini khi nâng cấp.

## 3. Kiến trúc và quy tắc bắt buộc
- Module sở hữu trạng thái riêng, API .h/.cpp; main.cpp điều phối. OLED_Task sở hữu I2C; Network_Task sở hữu WebSocket; Mic_Task sở hữu PCM, VAD và pre-roll; Speaker_Task sở hữu I2S TX, biến trở volume và StreamBuffer phát; Button_Task chỉ phát tín hiệu.
- Các module không biết nhau (không include chéo giữa `micCapture`, `wsClient`, `speaker`); mọi giao tiếp đều đi qua `main.cpp` và callback/queue.
- Callback mic/network không Serial dài, cấp phát động, sleep, chờ mạng/mutex lâu. Sai khung hoặc mất PCM giữa câu phải báo lỗi/hủy lượt, không âm thầm bỏ qua.
- PCM signed int16 mono 16000 Hz, 320 mẫu/20 ms/640 byte, 50 fps. MIC_SHIFT=15 chốt cho MVP ngày 17/12; giữ miền RMS nhất quán.
- Queue cấu trúc cố định, xQueueSend timeout 0 ở luồng ưu tiên cao; đo report rơi. volatile không thay thế đồng bộ; atomic/queue theo ownership.
- StreamBuffer thu âm 160 KiB (163840 byte, 5,12 s) và StreamBuffer phát loa 256 KiB (262144 byte, 8,192 s) đều đặt tĩnh trong PSRAM.
- PCM nhị phân không có turn; tuyệt đối không trộn lượt. Lượt mới hủy lượt cũ đúng giao thức; `ttsTurn` (atomic trong `main.cpp`) đối chiếu theo `m.turn` từ `tts_start`.
- initXxx không chặn; tác vụ lâu có task riêng; timeout hữu hạn; ưu tiên mic > speaker/network > OLED. Đo stack sau thay đổi lớn, giữ dư an toàn. USB CDC delay đầu setup; đo bằng millis() thay vì timestamp monitor.

## 4. Giao thức ESP32 ↔ server
- Endpoint `/ws/minny`.
- ESP → server: `{"type":"audio_start","turn":N}`, PCM nhị phân, `{"type":"audio_end","turn":N}`, hoặc `{"type":"cancel"}` (turn tùy chọn).
- Server → ESP: state (transcribing/thinking), command LED, `tts_start` (kèm `turn`), PCM nhị phân, `tts_end` (kèm `turn`), error (code/message/recoverable), music_title sau này.
- Session quản lý turn tăng, hủy/close sạch, lọc lượt cũ; firmware lọc phản hồi cũ theo `turnCounter` và `ttsTurn`.
- Tham chiếu: MAX_AUDIO_BYTES=640000 (20 s), NO_FRAME_TIMEOUT_S=6, TURN_TIMEOUT_S=25. Max VAD 750 khung gồm 5 Candidate; tổng PCM có thể tới 760 khung/15,2 s nếu pre-roll đầy (không gửi lặp 5 khung Candidate).

## 5. Lộ trình và tiến độ thực tế

### Chặng 1 — Nền server [x]
Config, protocol, FastAPI main, endpoint: đạt theo bàn giao gốc.

### Chặng 2 — Session [x]
Turn, sender queue, cancel/close, fake_esp32 kịch bản 1–3: đạt theo bàn giao gốc. Đã kiểm chứng thêm `_clear_outbox()` ở Chặng 5.

### Chặng 3 — WebSocket firmware [x]
3a kết nối; 3b queue control/nút; 3c nhận tin/OLED/lọc turn; 3d heartbeat. TLS/proxy kiểm tra ở chặng 7.

### Chặng 4 — Micro, VAD, ghi âm [x]
- [x] 4a: INMP441 trái, PCM, RMS/peak.
- [x] 4b-1: server binary/watchdog/WAV, normal/stall/long.
- [x] 4b-2a: callback 320 mẫu/20 ms, ~50 fps, không blocking.
- [x] 4b-2b: wsPushAudio/StreamBuffer, Network_Task gửi PCM; kiểm tra nghẽn lại ở 4d.
- [x] 4b-2c: legacy audio_start → PCM 5 s → audio_end.
- [x] 4b-3: nghiệm thu WAV và chốt MIC_SHIFT=15 cho MVP (17/12/2026).
  - Ba lượt 250 khung, elapsed 4980/4980/4979 ms, ok=1, pushError=0; server nhận 160000 byte/lượt, WAV 160044 byte.
  - File turn1_155540.wav, turn2_155547.wav, turn3_155552.wav: header PCM mono 16 kHz, 16-bit, 80000 mẫu, 5 s; peak 4976/5160/5459; RMS toàn file 681/695/739; không clipping, không khung toàn 0.
- [x] 4c: VAD (RMS 64-bit, median 25 khung hiệu chuẩn, ngưỡng động start/keep, thích nghi nền 1/8 clamp ±32, hangover 60 khung, min 10 voiced frames, max 750 speech frames, NoSpeech 200 frames) + Pre-roll ring tĩnh 15 khung (9600 byte). Nghiệm thu toàn cụm 17/12: đạt có điều kiện.
- [x] 4d: Ghép VAD, Pre-roll và WebSocket (`AudioPhase` Waiting/Opening/Streaming/Draining, `listenRequest` tách `turnCounter`, đẩy logical pre-roll + live PCM không lặp Candidate). Nghiệm thu end-to-end 20/12/2026 — **Đạt** (`49.92–50.17 fps`, `MicStack=3260 B`, `NetworkStack=5264 B`, PSRAM đứng im `8207151/8385847 B`).

### Chặng 5 — Loa và PCM về [x]
- [x] 5a: Đấu nối & kiểm tra phần cứng MAX98357A + loa 3Ω/8W trên `I2S_NUM_0` TX (`BCLK=15`, `LRCK=16`, `DOUT=7`) và biến trở âm lượng `100 kΩ` trên `GPIO 1` (ADC1). Đọc ADC 12-bit có lọc làm mượt EMA (`POT_SMOOTH_SHIFT`) và deadzone hai đầu; test sóng sin `playTestTone()` rõ tiếng, chỉnh âm lượng êm.
- [x] 5b: Xây dựng module `speaker.h/.cpp` độc lập:
  - Cấp phát tĩnh `StreamBuffer` `256 KiB` (`262144 B` = `8,192 s`) trong PSRAM; bảo vệ trạng thái chia sẻ (`activeTurn`, `streamEnded`, `needZeroDma`, `finishedTurn`, `finishedEvent`) bằng `spkMutex` với timeout hữu hạn.
  - Máy trạng thái `SpkState::Idle → Buffering → Playing` độc quyền trong `Speaker_Task`: gom đủ `PREBUFFER_BYTES` (`9600 B` = `300 ms`) hoặc nhận `tts_end` sớm mới bắt đầu phát (`SpkEventType::Started`), nhân volume `adjustVolume()` theo thời gian thực và đẩy ra I2S; xử lý sạch `Finished`, `Cancelled`, `Overflow` và underrun (tận dụng `tx_desc_auto_clear = true`, không xóa nhầm DMA khi hụt gói tạm thời).
  - Kiểm thử giả lập sóng sin 150 khung (`96000 B`): phát trọn vẹn `type=0 → type=1` (`underruns=0`, `playedBytes=96000`), bấm đè 2 lần liên tiếp hủy tức thì (`type=2`).
- [x] 5c: Nối luồng PCM 2 chiều Server ↔ ESP32 (decoupled qua `main.cpp`):
  - Mở rộng `wsClient.h/.cpp` thêm `WsBinaryCallback` nhận `WStype_BIN` mà không `#include "speaker.h"`.
  - Tại `main.cpp`, thêm `ttsTurn` (`std::atomic<int32_t>`) đối chiếu `m.turn` từ `ServerMsg::TtsStart` / `ServerMsg::TtsEnd`, điều phối `onWsBinary` → `spkPushPcm`, và ngắt loa ngay (`ttsTurn = NO_TURN; spkCancelAudio();`) tại 3 điểm: bấm nút mới (barge-in), mất kết nối WebSocket (`WsStatus::Disconnected`) và mất Wi-Fi.
  - Phía server (`app/session.py`), nâng cấp `_fake_pipeline()` stream ngược file WAV vừa thu dưới dạng `tts_start` → chunk `640 B` có pacing bù trừ thời gian theo `time.monotonic()` → `tts_end`; kiểm chứng `_cancel_turn_task()` + `_clear_outbox()` xóa sạch gói chờ khi hủy.
- [x] 5d: Nghiệm thu end-to-end, ngắt lời, rớt mạng và sức khỏe hệ thống (26/12/2026 — **Đạt**):
  - **Loopback âm thanh thật:** Các lượt `turn=3` (167 khung), `turn=4` (164 khung), `turn=5` (160 khung), `turn=7` (140 khung) thu từ mic lên server và phát ngược về loa khớp 100% số khung, âm thanh rõ ràng, biến trở chỉnh mượt.
  - **Barge-in (ngắt lời giữa chừng):** Đang phát `turn=2` (`playedBytes=26880 B`), bấm nút nói đè lên → loa im bặt ngay (`type=2` `Cancelled`), server hủy lượt 2 và thu/phát tiếp lượt 3 trọn vẹn (`315` khung).
  - **Rớt server nóng giữa lúc phát:** Tắt server (`Ctrl+C`) khi loa đang phát `turn=6` (`21760 B`), `turn=7` (`59520 B`), `turn=9` (`38400 B`) → `[MAIN] WS status=0` kích hoạt `Cancelled` ngay lập tức, không treo task; bấm nút khi mất mạng (`turn=8`) trả `BeginFailed` (`reason=5`) an toàn; bật lại server ESP32 tự reconnect (`WS status=1`) và chạy tiếp bình thường.
  - **Sức khỏe hệ thống sau 9 lượt hỗn hợp:** `micFps = 49.92 – 50.18 fps`; `MicStack = 3260 B`, `NetworkStack = 5260 B`, `SpeakerStack = 6436 B` (dư lớn, đứng im); `PSRAM = 7944919 / 8385815 B` (cố định, 0 byte rò rỉ); `Min Heap = 8141479 B` ổn định xuyên suốt phiên chạy.

### Chặng 6 — AI và hội thoại [ ]
- [ ] 6a: Tích hợp Groq Whisper tiếng Việt (STT) từ buffer WAV trong bộ nhớ thay cho `_fake_pipeline`; kiểm tra tài liệu API hiện hành, xử lý mã lỗi `STT_FAILED`/`STT_EMPTY`/`AUDIO_TOO_SHORT`, đánh giá thực tế `MIC_SHIFT=15` trên giọng nói thật.
- [ ] 6b: Tích hợp Groq LLM, quản lý lịch sử hội thoại theo `Session`, parser trích xuất phản hồi thoại và lệnh điều khiển (`command`).
- [ ] 6c: Tích hợp `edge-tts` tổng hợp giọng nói tiếng Việt → giải mã/chuyển đổi sang PCM 16 kHz / 16-bit / mono và stream có pacing về ESP32 (`tts_start` → binary → `tts_end`); kiểm tra khả năng hủy giữa chừng khi barge-in.
- [ ] 6d: Điều khiển LED trạng thái (`LED RGB48` / `controlLed`) đồng bộ với các trạng thái hệ thống và lệnh từ server.
- [ ] 6e: Hoàn thiện máy trạng thái hội thoại phía firmware (`IDLE` / `LISTENING` / `PROCESSING` / `SPEAKING` / `ERROR`), chuẩn hóa hiển thị OLED (tránh ghi đè), timeout chờ phản hồi đầu tiên và cơ chế tự nghe tiếp sau `tts_end` (kèm giới hạn vòng lặp nếu không có người nói).
- [ ] 6f: Tính năng phát nhạc (`music.py` / `music_title` — có thể tách sau MVP hội thoại nếu cần nhưng giữ đúng giao thức).

### Chặng 7 — Triển khai và nghiệm thu toàn hệ [ ]
Ghim `requirements.txt`, môi trường sạch, triển khai Render/TLS 443, cold-start timeout, quản lý secrets `.env`, tắt `SAVE_WAV`, heartbeat proxy, kiểm tra stack & Internal SRAM khi bật TLS, test mất mạng/lượt dồn/phục hồi dài hơi. Docker/ADPCM chỉ triển khai khi có bằng chứng cần thiết.

## 6. Mốc hiện tại và điều kiện chuyển bước
Đã hoàn thành và nghiệm thu toàn bộ **Chặng 5** (26/12/2026). Chuyển sang **Chặng 6 — AI và hội thoại**.

Mục tiêu khởi đầu Chặng 6 (bước **6a — STT Groq Whisper**):
- Giữ nguyên toàn bộ kiến trúc thu/phát 2 chiều đã nghiệm thu trên ESP32 và luồng `Session` trên Server.
- Xây dựng module STT trên server (`app/stt.py`) nhận buffer PCM/WAV trong bộ nhớ (không phụ thuộc ghi đĩa khi `SAVE_WAV=False`), gọi Groq Whisper API (`whisper-large-v3` / `whisper-large-v3-turbo`, ngôn ngữ `"vi"`), và trả về văn bản nhận dạng kèm xử lý timeout/lỗi (`STT_FAILED`, `STT_EMPTY`, `AUDIO_TOO_SHORT`).
- Kiểm chứng độ chính xác nhận dạng tiếng Việt trên giọng nói thực tế thu từ INMP441 (`MIC_SHIFT=15`) để quyết định có cần điều chỉnh gain hay không trước khi sang **6b (LLM)**.

## 7. Nợ kỹ thuật và điểm quay lại
- P2 / 4d-5 (giữ theo dõi): Opening 2000 ms là soft timeout; Network_Task không thể ngắt lời gọi mạng đang block. Đo thêm khi mạng lag thực tế ở Chặng 7.
- P2 / 4d-5 (giữ theo dõi): reset lỗi đồng thời Begin mới có thể làm mất một lượt trong cửa sổ phục hồi; chưa có bằng chứng trộn PCM, chấp nhận hiện tại.
- P2 / 5d (theo dõi ở 6c): Ghi nhận `underruns=51` ở lượt dài `7,71 s` (`turn=1`) và `underruns=6` ở `turn=5` do Wi-Fi jitter đẩy gói binary sát nhịp 20 ms của I2S. Khi ghép `edge-tts` ở **6c**, theo dõi lại chỉ số `underruns` trên mạng thực; nếu cần có thể tăng `PREBUFFER_BYTES` từ `300 ms` lên `400–500 ms` hoặc kiểm thử `WiFi.setSleep(false)` bằng số đo thực tế.
- P3 / 5d (bổ sung ở 6e/7): `esp_get_free_heap_size()` hiện gộp cả PSRAM (~`8,16 MB`). Bổ sung đo riêng `heap_caps_get_free_size(MALLOC_CAP_INTERNAL)` trong log `[HEALTH]` trước khi bật TLS/mbedTLS ở Chặng 7.
- 4d/6a: nền thay đổi cùng phiên chưa kiểm chứng; 25 mẫu nền có thể kéo dài khi Candidate liên tục, chỉ thêm expiration nếu có ảnh hưởng.
- Vị trí mic: gió trực tiếp từng làm noiseFloor 4708–9510, miss/false start. Đưa mic ngoài luồng gió cải thiện; nếu cần, bố trí lại/foam/high-pass VAD độc lập PCM STT, hiệu chuẩn cùng miền tín hiệu.
- 4d/6a: giọng nhỏ/nền cao; giữ `MIC_SHIFT=15` đã chốt cho MVP; đánh giá nhận dạng STT thực tế ở **6a** trước khi quyết định có tăng gain hay không.
- 6e: timeout phản hồi đầu tiên/sau `audio_end`, OLED tránh ghi đè, cơ chế tự nghe tiếp sau `tts_end`.
- 7: TLS/Render heartbeat/cold start, stack TLS, IP DHCP reservation, `lastUserAction` portal, `CORE_DEBUG_LEVEL`, tắt `SAVE_WAV`.
- Sau MVP tùy chọn: ADPCM, Docker, lọc ồn nâng cao, tối ưu RMS/queue nhỏ.

## 8. Cách đo tiến độ
Bảy chặng trọng số bằng nhau 1/7; % là chỉ số lộ trình, không phải thời gian/công sức. Chặng đang làm ước lượng theo cụm chức năng, chỉ cập nhật sau mốc lớn.

| Chặng | Tiến độ |
|---|---:|
| 1 | 100% |
| 2 | 100% |
| 3 | 100% |
| 4 | 100% |
| 5 | 100% |
| 6 | 0% |
| 7 | 0% |

Tổng `(100 + 100 + 100 + 100 + 100) / 7 ≈ 71,4%`. Mốc 26/12: hoàn tất 100% Chặng 5 sau khi nghiệm thu toàn bộ cụm 5a–5d với bằng chứng loopback WAV, barge-in, tắt server đột ngột và số đo FPS/Stack/Heap/PSRAM.

## 9. Bài học
- Test đúng mục tiêu, dự đoán trước, phân biệt bằng chứng và suy luận. Callback delay 100 ms từng giảm fps dù không báo khung ngắn.
- Watchdog server tương thích nghẽn firmware; không gửi lượt đã chết. Debug theo tầng raw mic → PCM/WS/WAV → VAD → ghép stream → loa → AI.
- RMS đo năng lượng; hiệu chuẩn và ngưỡng cùng miền tín hiệu. Signed/unsigned: delta int32 âm chia uint32 từng khiến nền 200, đo 120 tăng 232 thay vì giảm 190; sửa divisor/max step int32, test hai chiều.
- Ring buffer: logical khác physical; deep copy PCM vì mảng nguồn tái sử dụng; valid không chứng minh nội dung bất biến. Candidate thất bại không reset lịch sử; ghi trước VAD giữ khung SpeechStart; không gửi lại khung đó.
- C++ integer division: luôn nhân hệ số `1000.0f` trước khi chia khoảng thời gian `dtMs` khi tính FPS để tránh triệt tiêu về `0`.
- Kiến trúc decouple: `wsClient` và `speaker` không bao giờ gọi chéo nhau; `main.cpp` giữ `ttsTurn` (`std::atomic<int32_t>`) làm cầu nối giữa `tts_start`/binary PCM/`tts_end` và các sự kiện ngắt (`onButtonPress`, rớt WS/Wi-Fi).
- Underrun tạm thời ở loa khi I2S bật `tx_desc_auto_clear = true`: không gọi `i2s_zero_dma_buffer()` ngay trong nhánh hụt gói tạm thời vì sẽ xóa nhầm các descriptor DMA đang xếp hàng phát tiếp; chỉ zero DMA khi hủy lượt hoặc kết thúc hẳn sau `tts_end`.
- Pacing luồng phát từ server: dùng mốc thời gian tuyệt đối `time.monotonic()` (`start_stream + (frame_idx + 1) * frame_duration_s`) để bù trừ chi phí đọc file/xử lý, tránh trôi nhịp tích lũy.

## 10. Bàn giao khi mở chat mới
1. Đọc plan.md này và code mới nhất đúng repo/branch (cả firmware và server); không suy đoán API từ trí nhớ.
2. Tóm tắt mục tiêu, bằng chứng, giới hạn và nhiệm vụ nhỏ nhất; mentor hướng dẫn, người học tự viết.
3. Hiện tại: Chặng 1–5 đã đạt 100% (71,4% tổng lộ trình); bắt đầu **Chặng 6 — AI và hội thoại** với bước đầu tiên **6a — STT Groq Whisper tiếng Việt**.
4. Cập nhật plan.md sau mốc lớn, ghi ngày/commit/log/nợ/%; không đồng bộ plan.txt cũ.
5. Không đặt lại deadline 20/12 nếu người học không yêu cầu.