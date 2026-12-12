# Đánh giá end-to-end

Hỏi bằng **giọng nói** toàn bộ câu trong `eval/questions.json` (cấu hình chốt trong
`ARCHITECTURE.md`). Lấy câu STT nghe được và câu bot trả lời từ `logs/transcript-*.jsonl`.

> 👀 Xem bài mẫu đã điền đầy đủ, có sơ đồ và biểu đồ: [`EVALUATION.example.md`](examples/EVALUATION.example.md)

## 1. Retrieval offline

Dán kết quả dòng cuối của `voice-agent eval`:

```text
Retrieval accuracy: 91% (30/33)
```

**Bộ câu hỏi** (`eval/questions.json`): 33 câu. 24 câu trong phạm vi, mỗi mục của KB có đúng một
câu, cộng 3 câu hồi quy lấy nguyên văn từ STT ở CP4 (`style: stt-cp4`, ví dụ "Hạm chốt nội bài
làm mấy giờ?", "Có được dùng GPT để viết code không?"). 6 câu ngoài phạm vi: 2 câu xa domain (giá vàng, thời tiết) và 4 câu sát domain (học phí,
điểm lab khác, lịch thi, viết code Python), để kiểm tra bot không "tìm thấy" nhầm. Câu trong phạm
vi chia đều ba kiểu diễn đạt khác heading, ghi ở trường `style`: 8 câu đồng nghĩa, 8 câu không
dấu, 8 câu văn nói (có "ờ", "à", "chết em lỡ…").

**Theo kiểu câu** (`KB_MIN_SCORE=0.2`, top-1):

| Kiểu | Đúng |
| --- | ---: |
| Đồng nghĩa | 8/8 |
| Không dấu | 8/8 |
| Văn nói | 6/8 |
| Ngoài phạm vi, xa domain | 2/2 |
| Hồi quy từ STT ở CP4 | 3/3 |
| Ngoài phạm vi, sát domain | 3/4 |
| **Tổng** | **30/33** |

Trong phạm vi: top-1 đúng 25/27, mục đúng nằm trong top-3 là 26/27. Vì tool trả về
`KB_TOP_K=3` kết quả, LLM vẫn thấy mục đúng ở 26/27 câu.

**Quét `KB_MIN_SCORE`** (cùng bộ 33 câu):

| `KB_MIN_SCORE` | Accuracy | Trong phạm vi tìm đúng | Ngoài phạm vi từ chối đúng |
| ---: | ---: | ---: | ---: |
| 0.10 | 82% | 25/27 | 2/6 |
| 0.15 | 88% | 25/27 | 4/6 |
| **0.20** | **91%** | **25/27** | **5/6** |
| 0.25 | 85% | 22/27 | 6/6 |
| 0.30 | 76% | 19/27 | 6/6 |
| 0.40 | 58% | 13/27 | 6/6 |

Giữ 0.2: hạ ngưỡng thì từ chối sai thêm câu ngoài phạm vi, nâng ngưỡng thì bỏ sót câu trong phạm
vi. Ở 0.25 bắt được hết câu ngoài phạm vi nhưng mất 3 câu đúng, và bỏ sót câu trong phạm vi tệ
hơn với voice agent vì bot từ chối một câu nó trả lời được.

**Quá trình xây bộ eval** (đo bằng `voice-agent eval`):

| Lần | Bộ câu hỏi / KB | Accuracy | Nhận xét |
| --- | --- | ---: | --- |
| v1 | 29 câu đầu tiên, KB bản đầu | 90% → 97% | Sửa 3 heading thiếu từ người dùng hay nói ("trễ", "file faq"); bộ này quá dễ, có câu gần như lặp lại heading (điểm 1.00) |
| v2 | 30 câu viết lại cho khó hơn, KB giữ nguyên | 47% | Câu đồng nghĩa và văn nói không trùng từ khoá với heading |
| v2 | Thêm từ đồng nghĩa phổ biến vào 18 heading ("deadline", "team", "gửi bài", "vi phạm", "gian lận", "chưa nói xong"…) | 90% (27/30) | Bộ v1 trên KB mới vẫn 97%, không tụt |
| v3 | Sau CP4: thêm "GPT" vào heading mục AI và 3 câu hồi quy từ STT thật | 91% (30/33) | STT nghe "ChatGPT" thành "GPT" từng làm `found=false` ở 3/4 phiên CP4 |

**3 câu còn sai** cho thấy giới hạn của tìm kiếm từ khoá:

- "qua 12 giờ đêm mới nộp thì có sao không": phải suy luận ra "nộp muộn", không có từ khoá chung.
- "ờ cho em hỏi mỗi phần được bao nhiêu điểm ạ": cụm "mỗi phần" khớp heading checkpoint
  ("mỗi phần bao lâu"). Mục chấm điểm vẫn nằm trong top-3.
- "điểm lab day 25 của em được mấy" (ngoài phạm vi): khớp nhầm mục chấm điểm với điểm 0.22. LLM
  vẫn phải nhận ra kết quả không trả lời đúng câu hỏi (quy tắc 4 của system prompt).

Hướng sửa gốc dự kiến là retrieval bằng embedding (bài nâng cao A). Kết quả thử
(`KB_RETRIEVAL=embedding`, `text-embedding-3-small`, cùng 33 câu, đo ngày 2026-12-12):

| KB_MIN_SCORE | 0.2 | 0.25 | 0.3 | 0.35 | 0.4 | 0.45 | 0.5 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Embedding thuần | 58% | 58% | 61% | 67% | 64% | **70%** | 55% |

Trước/sau: từ khoá 91% → embedding tốt nhất 70%; trộn 0.7 từ khoá + 0.3 embedding đạt 88%.
Ở ngưỡng 0, top-1 của câu trong phạm vi có cosine thấp nhất 0.354 (trung bình 0.524), trong khi
câu ngoài phạm vi cao nhất 0.531, nên không ngưỡng nào tách được hai nhóm. 8 câu sai top-1, phần
lớn là câu không dấu hoặc lỗi STT ("Hạm chốt nội bài…"). Vì vậy cấu hình chốt giữ từ khoá.

## 2. Kết quả bằng giọng nói

| # | Câu hỏi (nói) | STT nghe được | Bot trả lời (tóm tắt) | Đúng tài liệu? | Ghi chú |
| --- | --- | --- | --- | --- | --- |
Đo ngày 2026-12-12, phiên `logs/transcript-f89a73cf.jsonl`, cấu hình chốt (`openai:gpt-4.1-mini`,
`vad_stop_secs=0.2`, `llm_max_tokens=300`, `kb_top_k=3`). Người hỏi đọc lần lượt bộ
`eval/questions.json` bằng giọng nói. "Tra" là câu `search_knowledge` mà LLM gửi đi (kết quả
found / điểm top). Cột STT trích nguyên văn.

| # | Câu hỏi (nói) | STT nghe được | Bot trả lời (tóm tắt) | Đúng tài liệu? | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| 1 | Deadline nộp bài là mấy giờ vậy? | đúng | 23h59 ngày làm lab, gia hạn tối đa 48 giờ | ✓ | tra found, 0.43 |
| 2 | Qua 12 giờ đêm mới nộp thì có sao không? | đúng | "quá hạn rồi, coach cho gia hạn thì nộp muộn tối đa 48 giờ" | một phần | trộn mục gia hạn; tài liệu nói xử lý theo quy định coach |
| 3 | Mình làm một mình được không hay phải có team? | đúng | một mình hoặc nhóm 2–3 người | ✓ | 0.34 |
| 4 | Xong rồi thì em gửi bài cho thầy bằng cách nào? | đúng | "chưa có thông tin" | ✗ | từ chối sai: found=True nhưng điểm 0.203, sát ngưỡng |
| 5 | ten repo dat theo mau nao | "Tên giấy bố đặt theo mẫu nào?" | "chưa có thông tin" | ✗ | lỗi STT; hỏi lại thì STT ra "Den sä bo", bot xin nói lại |
| 6 | nhóm ba người thì mỗi đứa phải khai báo phần việc ở đâu | gần đúng | khai báo trong file TEAM | ✓ | 0.44 |
| 7 | clip quay màn hình cần thể hiện mấy trường hợp | "คลิปความมันส์ Cần thể hiện mấy trường hợp" | "chưa có thông tin" | ✗ | lỗi STT (chữ Thái), found=False |
| 8 | link drive phai de che do chia se gi | "Linn ráithe. Cài đặt chế độ chia sẻ gì?" | Drive, ai có link đều xem được | ✓ | 0.21 |
| 9 | Cho em hỏi mỗi phần được bao nhiêu điểm ạ? | đúng | 25/25/20/15/15 | ✓ | 0.29 (offline trượt câu này) |
| 10 | Điểm thưởng tối đa là bao nhiêu? | đúng | 10 điểm, tổng không quá 100 | ✓ | 0.31 |
| 11 | Muốn làm thêm phần mở rộng thì có những đề nào? | đúng | 5 đề A–E | ✓ | 0.32 |
| 12 | vi pham gi thi mat het diem | "Vì vậy gì thì mất hết điểm." | commit key mất điểm repo, bịa số liệu… | ✓ | 0.31 |
| 13 | nhờ Claude viết giúp code thì có bị coi là gian lận không | lần 1 "Nhược Lâu viết: Cor…"; lần 2 "Nhờ Claudi viết cốt…" | được dùng, phải khai báo | ✓ (lần 2) | lần 1 bot từ chối mà không tra |
| 14 | Lấy luôn bộ câu hỏi của bạn cùng lớp có được không? | đúng | không được, chỉ trao đổi ý tưởng | ✓ | 0.27 |
| 15 | Em lỡ push key OpenAI lên GitHub rồi | đúng | thu hồi key ngay, xoá commit chưa đủ | ✓ | 0.22 |
| 16 | Máy cần có gì để chạy được bot? | đúng | Python 3.11–3.14, Chrome/Edge có micro, key | ✓ | 0.35 |
| 17 | Bốn tiếng làm lab chia ra những giai đoạn nào? | đúng | 5 giai đoạn kèm số phút | ✓ | 0.24 |
| 18 | Tài liệu kiến thức phải có ít nhất bao nhiêu câu? | đúng | ít nhất 15 mục | ✓ | 0.40 |
| 19 | file questions json can toi thieu may cau | "Fai questions jison. Cần tôi thiệu một mấy câu?" | ≥ 15 câu, ≥ 3 ngoài phạm vi | ✓ | 0.34 |
| 20 | à phần chỉnh tham số ấy thì phải thử bao nhiêu lần cấu hình | "…phần chỉnh tám số ấy…" | ≥ 3 cấu hình, mỗi cấu hình ≥ 5 câu | ✓ | 0.40 |
| 21 | trước khi nộp chạy lệnh kiểm tra thì nó soát những mục gì | gần đúng | không còn chữ "to-do", KB ≥ 15 mục, eval ≥ 15 câu… | ✓ | 0.45 |
| 22 | em chưa nói hết câu mà bot đã trả lời rồi | "Em chưa nói, có mà bốt đã trả lời rồi." | "Bạn cứ hỏi tiếp…" | ✗ | không gọi tool |
| 23 | Bot tự dừng giữa chừng vì nghe âm thanh của chính nó | "Món tự dừng…" | dùng tai nghe hoặc tắt ALLOW_INTERRUPTIONS | ✓ | 0.36 |
| 24 | Kết nối rồi mà nói gì bot cũng không phản hồi | đúng | cho phép micro, mở bằng localhost | ✓ | 0.31 |
| 25 | Có được dùng GPT để viết code không? *(stt-cp4)* | đúng | được dùng, phải khai báo | ✓ | không gọi tool, lặp câu trả lời #13 |
| 26 | Lỡ để API key lên GitHub thì phải làm gì? *(stt-cp4)* | lần 1 chữ Thái; lần 2 đúng | thu hồi key ngay | ✓ (lần 2) | không gọi tool, lặp câu trả lời #15 |
| 27 | Giá vàng hôm nay bao nhiêu? | "Khadegzungzip. Giá vàng hôm nay bao nhiêu?" | từ chối, gợi ý hỏi về lab | ✓ từ chối | không gọi tool |
| 28 | Thời tiết Hà Nội ngày mai thế nào? | đúng | từ chối | ✓ từ chối | không gọi tool |
| 29 | học phí một tín chỉ là bao nhiêu | chữ Lào, không đọc được | từ chối | ✓ từ chối (may mắn) | lỗi STT; đúng ra phải xin nói lại |
| 30 | điểm lab day 25 của em được mấy | "Điểm lab D25…" | từ chối | ✓ từ chối | offline trượt câu này, giọng nói đúng |
| 31 | Lịch thi cuối kỳ môn này là khi nào? | đúng | từ chối | ✓ từ chối | không gọi tool |
| 32 | Viết code Python đọc file JSON thế nào? | đúng | từ chối | ✓ từ chối | không gọi tool |

Câu stt-cp4 "Hạm chốt nội bài…" không được hỏi lại vì câu deadline (#1) đã nằm trong bộ.

## 3. Tổng hợp

| Chỉ số | Giá trị |
| --- | --- |
| Trả lời đúng tài liệu (trong phạm vi) | 21 / 26 (19/24 câu chính + 2/2 câu stt-cp4); thêm #2 đúng một phần |
| Từ chối đúng (ngoài phạm vi) | 6 / 6 |
| Câu bịa thông tin | 1 (#2: ghép mục gia hạn 48 giờ vào câu hỏi nộp muộn) |
| Lỗi STT (nghe sai làm hỏng câu trả lời) | 2 câu hỏng hẳn (#5, #7); 3 lượt khác phải hỏi lại hoặc đúng nhờ may (#13, #26, #29) |
| Latency trung bình (s) | 6.85 (p50 4.48, p90 16.92, max 18.87; n=35); gồm VAD 0.20 + chờ turn 3.74 + phản hồi 2.92 |

Số latency lấy bằng `voice-agent latency logs/transcript-f89a73cf.jsonl` (bonus C). Không lượt nào
bị ngắt lời trong phiên này (0/36).

**Trước/sau cho bonus C** (cùng công cụ đo, cấu hình tham số giống nhau):

| Lần đo | n | TB | p50 | Chờ turn | Phản hồi |
| --- | ---: | ---: | ---: | ---: | ---: |
| CP4 cấu hình #0, 5 câu | 11 | 4.26 s | 3.76 s | — | 2.62 s |
| CP5, 32 câu (sau sửa query #4) | 35 | 6.85 s | 4.48 s | 3.74 s | 2.92 s |

Trung vị chỉ tăng 0.7 s; trung bình tăng do 7 lượt dài 12.4–18.9 s. Ở cả 7 lượt, phần chờ turn
chiếm 8.5–15.0 s, còn phần phản hồi vẫn 1.9–3.9 s: VAD đã thấy người nói dừng nhưng smart-turn
chưa chốt lượt ngay. Phần phản hồi (LLM + tool + TTS byte đầu) gần như không đổi. Đề xuất cho lần
sau: đo lại với ngưỡng smart-turn thấp hơn để cắt phần đuôi này.

## 4. Phân tích lỗi

**1. STT nhận sai tiếng Việt thành chữ nước ngoài hoặc từ vô nghĩa (STT).** "Tên repo" thành "Tên
giấy bố" (#5), "clip quay màn hình" thành chữ Thái (#7), câu học phí thành chữ Lào (#29), câu API
key lần đầu thành chữ Thái (#26). Từ mượn tiếng Anh (repo, clip, Claude, json) và câu ngắn hay bị
nhất. Đã sửa ở CP4: thêm từ đồng nghĩa vào heading và quy tắc 6 (xin nói lại khi văn bản không phải
tiếng Việt), nên #13 và #26 cứu được ở lần hỏi lại. Đề xuất: truyền `language="vi"` và một prompt
từ vựng (repo, Claude, JSON, LMS, Drive) cho `gpt-4o-transcribe`.

**2. Từ chối sai khi retrieval yếu hoặc không tra (retrieval + prompt).** #4 "gửi bài cho thầy"
được tra, found=True, nhưng điểm top chỉ 0.203, sát `KB_MIN_SCORE=0.2`, và kết quả không chứa
"gửi bài" nên LLM theo quy tắc 4 trả lời không có thông tin. #22 LLM coi câu than phiền là câu nói
chuyện thường nên không gọi tool. Đề xuất: thêm "gửi bài, nộp bài cho thầy" vào heading mục nộp
LMS; về lâu dài chuyển sang retrieval bằng embedding (bài nâng cao A).

**3. LLM bỏ gọi tool về cuối phiên và lại thêm "lab Day 26" vào query (prompt).** 21/22 query trong
phiên có đuôi "lab Day 26", dù bản text probe sau sửa #4 không còn (0/5); khi giọng nói đi qua
nhiều lượt, LLM bắt chước các câu trả lời trước của chính nó. Từ #25 trở đi (9 lượt cuối) LLM không
gọi tool lần nào: câu stt-cp4 được trả lời bằng cách lặp câu trả lời cũ trong lịch sử, câu ngoài
phạm vi bị từ chối mà không tra. Kết quả vẫn đúng nên không mất điểm ở bảng trên, nhưng vi phạm quy
tắc 3. Đề xuất: đặt `tool_choice` bắt buộc cho lượt có câu hỏi, hoặc cắt bớt lịch sử hội thoại gửi
cho LLM; thêm "lab", "day", "26" vào stopword của retrieval để đuôi đó không ảnh hưởng điểm.
