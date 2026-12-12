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

Hướng sửa gốc là retrieval bằng embedding (bài nâng cao A).

## 2. Kết quả bằng giọng nói

| # | Câu hỏi (nói) | STT nghe được | Bot trả lời (tóm tắt) | Đúng tài liệu? | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| 1 | TODO | TODO | TODO | TODO | TODO |

Thêm dòng cho đủ bộ câu hỏi.

## 3. Tổng hợp

| Chỉ số | Giá trị |
| --- | --- |
| Trả lời đúng tài liệu (trong phạm vi) | TODO / TODO |
| Từ chối đúng (ngoài phạm vi) | TODO / TODO |
| Câu bịa thông tin | TODO |
| Lỗi STT (nghe sai làm hỏng câu trả lời) | TODO |
| Latency trung bình (s) | TODO |

## 4. Phân tích lỗi

TODO: 3 lỗi đáng chú ý nhất, nguyên nhân (STT / retrieval / prompt / TTS) và cách đã sửa
hoặc đề xuất sửa.
