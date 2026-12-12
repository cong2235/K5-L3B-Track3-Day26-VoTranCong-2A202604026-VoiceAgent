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
| STT | OpenAI `gpt-4o-transcribe` | `AGENT_LANGUAGE=vi` | Dùng chung key OpenAI, TTFB TB 1.13 s (CP1). Nhận đúng ý đa số câu, kể cả khi sai chính tả ("Hạm chốt nội bài"); điểm yếu là sinh chữ nước ngoài từ tiếng ồn và đoạn ngập ngừng (xem `docs/EVALUATION.md`) |
| LLM | OpenAI `gpt-4.1-mini` | `temperature=0.3`, `max_tokens=300` | Ở CP4, phần phản hồi (sau khi chốt lượt) TB 2.62 s so với 3.42 s của Claude Haiku 4.5 qua Bedrock (đã bỏ lượt khởi động nguội 17 s). Haiku còn thêm ý không có trong tài liệu ("nếu có lý do chính đáng"). Bedrock vẫn dùng được qua `LLM_PROVIDER=bedrock` |
| TTS | OpenAI `gpt-realtime-2.1-mini` | `voice=marin`, `speed=1.0` | TTFB TB 0.84 s (CP1), giọng Việt nghe rõ. Lần mở kết nối đầu mỗi phiên hay bị timeout (mục 5) |
| VAD / turn-taking | Silero VAD + smart-turn của Pipecat | `VAD_STOP_SECS=0.2`, `VAD_CONFIDENCE=0.7`, `ALLOW_INTERRUPTIONS=true` | 0.6 làm latency TB tăng từ 4.26 s lên 8.01 s mà không giảm rõ số lần bị cắt lời (mục 4). Cho phép ngắt lời để người dùng chen ngang được; đo không dùng tai nghe nên micro có thể thu lại tiếng loa (mục 5) |
| Knowledge base | 24 mục, viết lại từ README/RULES/RUBRIC/SUBMISSION/CHECKPOINTS của repo lab | `KB_TOP_K=3`, `KB_MIN_SCORE=0.2` | 0.2 cho accuracy cao nhất khi quét 0.1–0.4 (91% trên 33 câu); top-3 chứa mục đúng ở 26/27 câu trong phạm vi (xem `docs/EVALUATION.md` mục 1) |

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

**Cách đo** (bonus C, `src/voice_agent/latency.py`): observer lấy mốc người dùng thật sự ngừng
nói (`VADUserStoppedSpeakingFrame.timestamp - stop_secs`) và mốc bot phát âm thanh đầu tiên
(`BotStartedSpeakingFrame`), ghi từng lượt vào transcript. Bảng dưới lấy từ
`voice-agent latency --by-config`.

**Quy trình:** 2026-12-12, khoảng 19:56–20:08. Bốn bot chạy song song trên các cổng 7860–7863,
mỗi bot một cấu hình. Cùng một người hỏi, dùng loa và micro của laptop (không tai nghe), cùng 5 câu cố định: hạn chót; "cho em
hỏi… ờ… chấm điểm thế nào" (cố ý ngập ngừng); dùng ChatGPT viết code; lỡ đẩy API key; giá vàng.
Mỗi cấu hình chỉ đổi một tham số so với #0.

**Định nghĩa các cột:**
- "Đúng / tổng": câu trả lời cuối cho 5 câu cố định, chấm theo `knowledge/faq.md`; thêm ý không
  có trong tài liệu tính là sai.
- "Hỏi lại": số lần người hỏi phải nói lại vì lượt bị tách hoặc STT hỏng, đếm từ transcript.

| # | Thay đổi so với baseline | Latency TB (s) | Số lần bị cắt lời | Đúng / tổng | Nhận xét |
| --- | --- | ---: | ---: | ---: | --- |
| 0 | Baseline (`.env.example`): OpenAI `gpt-4.1-mini`, VAD 0.2, max_tokens 300 | 4.26 (trung vị 3.76, p90 6.31, n=11) | 5 lần hỏi lại | 4/5 | Phản hồi nhanh nhất (TB 2.62 s). Đoạn "ờ…" bị STT ra chữ Hán và phải hỏi lại câu chấm điểm 3 lần. Sai câu "GPT": query `found=false` |
| 1 | `LLM_PROVIDER=bedrock` (Claude Haiku 4.5, `ap-southeast-2`) | 7.08 (trung vị 4.92, n=5; bỏ lượt khởi động nguội 17.14 s thì 4.57) | 0 | 3/5 | Lượt đầu chờ 15.8 s ở LLM. Phản hồi TB 3.42 s khi đã ấm. Câu hạn chót thêm "nếu bạn có lý do chính đáng", không có trong tài liệu (đã gặp ở lần thử text CP2). Cũng sai câu "GPT" |
| 2 | `VAD_STOP_SECS=0.6` | 8.01 (trung vị 6.59, p90 12.53, n=7) | 0 | 4/5 | Thời gian chờ chốt lượt (VAD + smart-turn) trung vị 2.99 s so với 1.14 s, có 3 lượt chờ 7.6–7.8 s. Câu ngập ngừng không bị tách, nhưng chậm hơn rõ. Cũng sai câu "GPT" |
| 3 | `LLM_MAX_TOKENS=150` | 5.40 (trung vị 4.41, n=6) | 0 | 5/5 | Không câu nào bị cụt, vì prompt đã giới hạn 3 câu nên max_tokens gần như không tác động. Latency chênh nằm trong nhiễu (1 lượt chờ chốt 8.18 s). Đúng câu AI vì lần này người hỏi nói đủ "ChatGPT" |

**Cùng phiên CP4, từ log:**
- Cả 4 cấu hình đều có lỗi: LLM tự chèn "lab Day 26" vào 19/20 query, làm điểm tìm kiếm tụt
  (0.205; 0.232), và STT nghe "ChatGPT" thành "GPT" khiến `found=false` ở 3/4 phiên.
- Sửa ngay sau CP4 (#4): prompt và mô tả tool cấm chèn từ không có trong câu hỏi; heading mục AI
  thêm "GPT". Gửi text thẳng tới `gpt-4.1-mini` với 5 câu STT đúng như trong CP4: không query nào
  còn bị chèn, 4/4 câu trong phạm vi tìm thấy với điểm 0.49–1.0 (trước đó 0.2–0.5). Đo lại bằng
  giọng nói ở CP5 (`docs/EVALUATION.md`).

**Kết luận cấu hình chốt:** giữ tham số của #0 (OpenAI `gpt-4.1-mini`, `VAD_STOP_SECS=0.2`,
`LLM_MAX_TOKENS=300`, `KB_TOP_K=3`, `KB_MIN_SCORE=0.2`) và áp dụng bản sửa #4. Lý do:
- `gpt-4.1-mini` phản hồi nhanh hơn Haiku qua Bedrock (2.62 s so với 3.42 s khi ấm) và không
  thêm thắt. Bedrock còn chịu khởi động nguội ở lượt đầu.
- VAD 0.6 đổi gần 4 s latency trung bình lấy việc không tách lượt ngập ngừng. Ở 0.2, việc tách
  lượt chỉ xảy ra ở 1/3 phiên, vì smart-turn đã chặn phần lớn các trường hợp.
- `max_tokens=150` không đổi được gì vì độ dài câu trả lời đã do prompt quyết định; giữ 300 để
  không có nguy cơ cụt câu.

**Trade-off còn lại:** latency TB khoảng 4 s, cao hơn mức hội thoại tự nhiên (dưới 1 s). Phần lớn
nằm ở chuỗi STT không streaming → LLM gọi tool (2 lượt LLM) → TTS. Bước tiếp nên thử STT
streaming (Deepgram) hoặc mô hình speech-to-speech.

**Giới hạn của thí nghiệm:** mỗi cấu hình chỉ một phiên, 5–11 lượt, cùng một mạng Wi-Fi, nên
khác biệt dưới khoảng 1 s nằm trong nhiễu. Các lượt chờ chốt lượt 7–8 s xuất hiện ở nhiều cấu
hình, làm trung bình lệch lên, vì vậy bảng ghi kèm trung vị.

### Bài nâng cao A: retrieval bằng embedding (thử, không chọn)

`src/voice_agent/embedding.py` thêm `EmbeddingKnowledgeBase`, giữ nguyên interface
`search(query, top_k, min_score) -> list[Hit]`: mỗi mục nhúng từ "câu hỏi + câu trả lời" bằng
OpenAI `text-embedding-3-small`, điểm là cosine, vector cache ra `.cache/` (gitignore) theo
sha256 nên chạy lại không gọi API. Bật bằng `KB_RETRIEVAL=embedding`; test ở
`tests/test_embedding.py` dùng embedder giả, không gọi mạng.

Đo trên cùng 33 câu `eval/questions.json` (chi tiết ở `docs/EVALUATION.md` mục 1):

| Retrieval | Ngưỡng tốt nhất | Accuracy |
| --- | --- | ---: |
| Từ khoá + IDF (chốt) | 0.2 | 91% (30/33) |
| Embedding thuần | 0.45 | 70% (23/33) |
| Kết hợp 0.7 từ khoá + 0.3 embedding (chỉ thử bằng script) | 0.25 | 88% (29/33) |

Embedding kém hơn vì hai lý do đo được: câu không dấu ("diem thuong toi da la bao nhieu") bị xếp
nhầm, và câu ngoài phạm vi có cosine tới 0.53, cao hơn câu trong phạm vi thấp nhất (0.35), nên
không có ngưỡng nào tách sạch. Heading của KB đã được làm giàu từ đồng nghĩa ở CP3, nên từ khoá
không còn yếu ở chỗ embedding vốn mạnh. Giữ `KB_RETRIEVAL=keyword` làm mặc định.

## 5. Failure policy

| Tình huống | Hành vi mong muốn | Đã kiểm tra? |
| --- | --- | --- |
| Câu hỏi ngoài tài liệu | Từ chối lịch sự, gợi ý chủ đề khác | ✅ CP4: "giá vàng" bị từ chối ở 4/4 phiên; "hướng dẫn đạt điểm tối đa" → `found=false` → câu từ chối cố định kèm gợi ý; "grounding gồm những phần gì" → nói rõ tài liệu chỉ ghi 25 điểm, không bịa chi tiết |
| STT nghe sai / câu mơ hồ | Hỏi lại một câu ngắn | ✅ CP4 #0: STT ra câu tiếng Thái và chuỗi vô nghĩa → bot "Bạn vui lòng nói lại câu hỏi rõ hơn" rồi xác nhận "Bạn hỏi về việc… đúng không?" |
| Người dùng ngắt lời | Bot dừng phát ngay và nghe câu mới (`ALLOW_INTERRUPTIONS=true`; cần tai nghe, nếu không thì đặt `false`) | ✅ CP4: 14 lượt bot có `interrupted=true`, mỗi lần bot dừng và trả lời câu mới (ví dụ phiên #0: bị ngắt ở giây 51.8, trả lời câu mới ở 55.2) |
| Provider lỗi 401/429/timeout | 401/429 bị `voice-agent check --online` chặn trước khi chạy. Timeout lúc chạy: Pipecat ghi `ErrorFrame` không fatal, pipeline vẫn chạy, lượt sau thử lại | ✅ Key sai → `✗ openai: key bị từ chối (HTTP 401)`. Timeout mở kết nối TTS gặp ở 2 phiên CP1 và phiên CP4 #2: câu chào phát chậm hoặc lặp lại, các lượt sau vẫn nói được. 429 chưa gặp thật |
| Người dùng im lặng lâu | Bot im lặng chờ và giữ kết nối; chưa tự hỏi lại hay kết thúc (bài nâng cao D chưa làm) | ✅ Quan sát: phiên CP4 #2 im lặng khoảng 20 s sau câu trả lời cuối, bot không nói gì, kết nối vẫn mở cho đến khi bấm Disconnect |

## 6. Reproducibility

| Mục | Giá trị |
| --- | --- |
| Python | 3.12.13 (CPython do uv cài; README khuyên dùng 3.11–3.13 vì `onnxruntime`) |
| Thư viện chính | `pipecat-ai` 1.18.0 (extras `openai, anthropic, aws, deepgram, cartesia, runner, silero, webrtc`), `onnxruntime` 1.32.0 |
| Model | STT `gpt-4o-transcribe`; TTS `gpt-realtime-2.1-mini`; LLM Claude Haiku 4.5 qua Bedrock (`global.anthropic.claude-haiku-4-5-20251001-v1:0`, region `ap-southeast-2`) hoặc OpenAI `gpt-4.1-mini` |
| Máy đo | Laptop AMD Ryzen 5 5500U, 8 GB RAM, Windows 11 Pro, Wi-Fi; Chrome tại `localhost:7860/client`, loa và micro laptop, không tai nghe |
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
