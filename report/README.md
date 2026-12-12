# Báo cáo nộp bài

## Người nộp

- Họ tên và MSSV (hoặc tên nhóm): Vo Tran Cong — 2A202604026
- Lớp (L3A / L3B): L3B
- Domain đã chọn: Trợ giảng Lab 26, hỏi đáp quy định, cách làm và cách nộp bài lab Day 26 (nguồn: tài liệu của repo lab)

## Video demo

Dài 1–2 phút, có đủ: một câu trả lời đúng, một câu ngoài phạm vi bị từ chối, một lần ngắt lời bot.
Đặt quyền *Bất kỳ ai có đường liên kết đều xem được*.

Link video: https://drive.google.com/file/d/1yXL7pKoEtT5c1qjFqiRbEdGn48FacMiM/view?usp=sharing

## Khai báo sử dụng AI

| Công cụ | Dùng cho phần nào |
| --- | --- |
| Claude Code (Claude Opus 5.5) | Cài môi trường; viết code provider Bedrock, bonus C (observer latency, lệnh `voice-agent latency`), bonus A (retrieval embedding và quét ngưỡng), sửa lỗi UTF-8 của `voice-agent run`, cùng các test tương ứng |
| Claude Code (Claude Opus 5.5) | Viết lại `knowledge/faq.md` từ tài liệu của repo lab; viết bộ `eval/questions.json`; sửa system prompt và mô tả tool để buộc gọi `search_knowledge` |
| Claude Code (Claude Opus 5.5) | Đọc transcript và log thật trong `logs/`, tính thống kê; soạn `ARCHITECTURE.md`, `docs/EVALUATION.md` từ các số đo đó |

Phần tự làm: chọn hướng đi, chạy bot và hỏi bằng giọng nói ở mọi lần đo (CP1, CP4, CP5), quay
video demo. Mọi số latency, transcript và kết quả đánh giá đều lấy từ các lần chạy thật đó, không
do AI tạo ra.

Không dùng AI thì ghi "Không sử dụng".
