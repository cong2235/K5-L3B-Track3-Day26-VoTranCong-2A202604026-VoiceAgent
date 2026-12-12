# Voice Agent Architecture Record

Team cập nhật tài liệu này cùng source. Ghi quyết định kiểm chứng được (số liệu, file, lệnh),
không ghi API key. `voice-agent submission-check` fail nếu còn chữ `TODO`.

> 👀 Xem bài mẫu đã điền đầy đủ, có sơ đồ và biểu đồ: [`ARCHITECTURE.example.md`](docs/examples/ARCHITECTURE.example.md)

## 1. System overview

Mô tả luồng từ âm thanh người dùng đến âm thanh trả lời, gồm transport, VAD, STT, LLM, tool,
TTS và nơi ghi transcript. Sửa sơ đồ nếu bạn thay đổi pipeline.

```text
Mic ─► WebRTC ─► VAD ─► STT ─► LLM ◄──► search_knowledge
                                │
Loa ◄── WebRTC ◄──────── TTS ◄──┘
```

**Domain:** "Trợ giảng Lab 26", trả lời câu hỏi về quy định, cách làm và cách nộp bài lab Day 26.
Nguồn là tài liệu thật của chính repo lab: `README.md`, `RULES.md`, `RUBRIC.md`, `SUBMISSION.md`,
`CHECKPOINTS.md`, viết lại thành 24 mục trong `knowledge/faq.md`.

**Người dùng mục tiêu:** học viên K5 Track 3 đang làm lab, hỏi nhanh bằng giọng nói trong lúc làm bài.

**Phạm vi:** hạn nộp và nộp muộn, hình thức cá nhân hay nhóm, đặt tên repo, nộp LMS, video demo,
thang điểm, bonus, lỗi bị trừ điểm, quy định dùng AI và sao chép, xử lý lộ API key, cài đặt,
checkpoint, yêu cầu KB, eval, tuning, `submission-check`, và các sự cố thường gặp (cắt lời, tiếng
vọng loa, micro). **Ngoài phạm vi:** điểm số cá nhân, học phí, lịch thi, các lab khác, kiến thức
chung (giá vàng, thời tiết, định nghĩa khái niệm) → từ chối lịch sự và gợi ý một chủ đề trong tài liệu.

## 2. Thành phần và cấu hình chốt

| Thành phần | Provider / model | Tham số chính | Lý do chọn |
| --- | --- | --- | --- |
| STT | TODO | TODO | TODO |
| LLM | TODO | TODO | TODO |
| TTS | TODO | TODO | TODO |
| VAD / turn-taking | TODO | TODO | TODO |
| Knowledge base | 24 mục, viết lại từ README/RULES/RUBRIC/SUBMISSION/CHECKPOINTS của repo lab | `KB_TOP_K=3`, `KB_MIN_SCORE=0.2` | 0.2 cho accuracy cao nhất khi quét 0.1–0.4 (90% trên 30 câu); top-3 chứa mục đúng ở 23/24 câu trong phạm vi (xem `docs/EVALUATION.md` mục 1) |

## 3. Grounding và an toàn

System prompt (`src/voice_agent/prompts.py`) bắt buộc:

1. **Không có kiến thức riêng.** Nguồn duy nhất là tool `search_knowledge`. Mọi lượt hỏi hoặc
   nhờ việc (trừ chào hỏi, cảm ơn, tạm biệt) đều phải gọi tool trước, kể cả câu định nghĩa kiểu
   "X là gì", và không được trả lời, từ chối hay hỏi lại trước khi có kết quả tool.
2. **Chỉ dùng `results` của tool.** Khi `found=false`, hoặc kết quả không thật sự trả lời đúng
   điều được hỏi (ví dụ hỏi "điểm của em" nhưng tìm ra "thang điểm"), bot nói câu cố định "Xin
   lỗi, mình chưa có thông tin này trong tài liệu." rồi gợi ý một chủ đề có trong tài liệu.
3. **Viết để đọc thành tiếng.** Không markdown, emoji, bảng, gạch đầu dòng; tối đa 3 câu ngắn.
4. **Văn bản đến từ STT nên có thể sai.** Bot tìm theo ý gần nhất; chỉ xin nói lại khi câu vô
   nghĩa, bị cụt hoặc không phải tiếng Việt. Ở CP1, STT từng sinh chữ Ả Rập, Nhật, Hàn từ tiếng ồn.

Persona (`AGENT_PERSONA`) giới hạn phạm vi vào quy định và cách làm lab Day 26. Tool trả về
top-3 mục có điểm ≥ `KB_MIN_SCORE`. Dưới ngưỡng thì `found=false`, `results` rỗng, nên LLM
không có dữ liệu để bịa.

**Đã đo** (gửi text thẳng tới Bedrock Claude Haiku 4.5, 10 câu cố định): prompt gốc chỉ gọi tool
3/10 lần. Bot trả lời "Voice agent là gì?" bằng kiến thức riêng và từ chối câu "Có được dùng
ChatGPT không?" dù tài liệu có câu trả lời. Prompt mới gọi tool ở cả 7/7 câu trong hoặc gần phạm
vi. 3 câu rõ ràng ngoài phạm vi (giá vàng, thời tiết, điểm cá nhân) bị từ chối thẳng, không bịa,
đỡ được một lượt gọi LLM.

**Không ghi vào log:** audio, API key (`log_summary()` không có key, kể cả dạng đã che), thông
tin cá nhân. Transcript (`logs/`, đã gitignore) chỉ chứa lời thoại, cấu hình phiên, lần gọi tool
(query, found, mục đầu, điểm) và latency từng lượt. `docs/EVALUATION.md` chỉ trích đoạn.

## 4. Thí nghiệm tuning

Đo latency = từ lúc ngừng nói đến lúc nghe tiếng đầu tiên của bot (bấm giờ hoặc đọc TTFB
trong log). Mỗi cấu hình hỏi cùng ≥ 5 câu.

| # | Thay đổi so với baseline | Latency TB (s) | Số lần bị cắt lời | Đúng / tổng | Nhận xét |
| --- | --- | ---: | ---: | ---: | --- |
| 0 | Baseline (`.env.example`) | TODO | TODO | TODO | TODO |
| 1 | TODO | TODO | TODO | TODO | TODO |
| 2 | TODO | TODO | TODO | TODO | TODO |
| 3 | TODO | TODO | TODO | TODO | TODO |

Kết luận cấu hình chốt và trade-off: TODO

## 5. Failure policy

| Tình huống | Hành vi mong muốn | Đã kiểm tra? |
| --- | --- | --- |
| Câu hỏi ngoài tài liệu | Từ chối lịch sự, gợi ý chủ đề khác | TODO |
| STT nghe sai / câu mơ hồ | Hỏi lại một câu ngắn | TODO |
| Người dùng ngắt lời | TODO | TODO |
| Provider lỗi 401/429/timeout | TODO | TODO |
| Người dùng im lặng lâu | TODO | TODO |

## 6. Reproducibility

| Mục | Giá trị |
| --- | --- |
| Python | 3.12.13 (CPython do uv cài; README khuyên dùng 3.11–3.13 vì `onnxruntime`) |
| Thư viện chính | `pipecat-ai` 1.18.0 (extras `openai, anthropic, aws, deepgram, cartesia, runner, silero, webrtc`), `onnxruntime` 1.32.0 |
| Model | STT `gpt-4o-transcribe`; TTS `gpt-realtime-2.1-mini`; LLM Claude Haiku 4.5 qua Bedrock (`global.anthropic.claude-haiku-4-5-20251001-v1:0`, region `ap-southeast-2`) hoặc OpenAI `gpt-4.1-mini` |
| Máy đo | Laptop AMD Ryzen 5 5500U, 8 GB RAM, Windows 11 Pro, Wi-Fi; Chrome tại `localhost:7860/client`, tai nghe |
| Mạng | Kết nối dân dụng ở Việt Nam; Bedrock chạy ở Sydney (`ap-southeast-2`), OpenAI qua endpoint công khai |

Lệnh tái lập:

```powershell
uv venv --python 3.12 --seed .venv; .\.venv\Scripts\Activate.ps1
uv pip install -e ".[dev]"           # hoặc: python -m pip install -e ".[dev]"
Copy-Item .env.example .env          # điền OPENAI_API_KEY (+ AWS_BEARER_TOKEN_BEDROCK nếu dùng Bedrock)
ruff check . ; pytest -q ; voice-agent eval
voice-agent run                      # mở http://localhost:7860/client
voice-agent latency --by-config      # latency TB/p90 theo cấu hình, từ logs/transcript-*.jsonl
```
