# Trợ giảng Lab Day 26 — quy định, cách làm và cách nộp bài

Nguồn: README.md, RULES.md, RUBRIC.md, SUBMISSION.md và CHECKPOINTS.md của repo lab Day 26
(Track 3, Voice Agent hỏi đáp). Mỗi mục bắt đầu bằng "## Câu hỏi"; câu trả lời viết để đọc
thành tiếng: câu ngắn, không bảng, không ký hiệu.

## Hạn chót, deadline nộp bài là mấy giờ?
Hạn nộp là 23 giờ 59 phút ngày làm lab, theo giờ Việt Nam. Coach có thể gia hạn, nhưng tối đa 48 giờ.

## Nộp bài muộn, trễ hạn hay quá hạn thì bị xử lý thế nào?
Bài nộp sau hạn chót, kể cả sau thời gian đã được gia hạn, sẽ được xử lý theo quy định của coach và của chương trình.

## Bài lab làm cá nhân một mình hay làm nhóm, làm team?
Bạn được làm cá nhân hoặc làm nhóm từ 2 đến 3 người. Thời lượng bài lab là 4 giờ.

## Nộp bài, gửi bài ở đâu và cần nộp những gì?
Mỗi cá nhân tự nộp link repo GitHub lên LMS, kể cả khi làm nhóm. Repo cần có CI màu xanh và link video demo trong file report README. Ai không nộp link trên LMS thì bị tính là chưa nộp bài.

## Đặt tên repo GitHub như thế nào cho đúng?
Bài cá nhân đặt tên theo mẫu K5, lớp L3A hoặc L3B, Track3, Day26, họ tên, mã số sinh viên, rồi VoiceAgent, các phần nối bằng dấu gạch ngang. Bài nhóm thay họ tên và mã số sinh viên bằng tên nhóm. Họ tên viết không dấu, không khoảng trắng; đặt sai tên bị trừ 5 điểm.

## Làm nhóm thì khai báo thành viên, phần việc gì trong file TEAM?
Nhóm chỉ dùng một repo của trưởng nhóm. Trong file TEAM, ghi tên nhóm, lớp, danh sách thành viên, và mỗi thành viên tự viết một mục riêng về phần việc đã làm, commit chính và điều học được.

## Video demo cần quay những gì, gồm mấy tình huống?
Video dài từ 1 đến 2 phút, quay màn hình có tiếng. Video phải có đủ ba tình huống: một câu được trả lời đúng theo tài liệu, một câu ngoài phạm vi bị từ chối, và một lần ngắt lời bot.

## Tải video demo lên đâu và chia sẻ thế nào?
Tải video lên Google Drive, đặt quyền bất kỳ ai có đường liên kết đều xem được, rồi dán link chia sẻ file vào report README. Nên mở thử link bằng cửa sổ ẩn danh. Không commit file video hay file ghi âm vào repo.

## Bài lab được chấm điểm như thế nào, mỗi tiêu chí bao nhiêu điểm?
Thang điểm 100. Demo chạy end-to-end được 25 điểm, grounding được 25 điểm, tuning có số liệu được 20 điểm, tài liệu ARCHITECTURE và EVALUATION được 15 điểm, chất lượng repo được 15 điểm.

## Điểm cộng, điểm thưởng bonus được tính ra sao?
Bonus tối đa 10 điểm, nhưng tổng điểm sau khi cộng không quá 100. Muốn có bonus, bạn làm ít nhất một bài nâng cao, có code, có test mới và có số liệu trước và sau.

## Có những bài nâng cao, phần mở rộng nào để lấy điểm bonus?
Có năm bài: retrieval bằng embedding, thêm tool thứ hai, đo latency tự động, xử lý im lặng và kết thúc hội thoại, và thay bằng mô hình speech-to-speech. Chọn ít nhất một bài.

## Những lỗi vi phạm nào bị trừ điểm, mất điểm nặng?
Commit API key hoặc file env thì mất toàn bộ điểm chất lượng repo. Số liệu hoặc transcript bịa đặt thì mất điểm các mục dùng số liệu đó. Đặt sai tên repo bị trừ 5 điểm. Không có link video hoặc link không mở được thì mất điểm demo.

## Có được dùng AI như ChatGPT, GPT hay Claude để làm bài không, có bị tính là gian lận không?
Được dùng AI để viết code và tài liệu, nhưng phải khai báo công cụ nào, dùng cho phần nào trong report README, và phải giải thích được mọi phần mình nộp. Số liệu latency, transcript và kết quả đánh giá bắt buộc phải đo thật.

## Có được chép, copy bài mẫu hoặc bài của bạn cùng lớp, nhóm khác không?
Không. Được trao đổi ý tưởng và cách gỡ lỗi, nhưng không được chép knowledge base, bộ câu hỏi eval, số liệu, tài liệu hay video của người khác. Bài mẫu trong thư mục examples chỉ để tham khảo, không được nộp lại.

## Lỡ commit API key lên GitHub thì phải làm gì?
Thu hồi key đó ngay trên trang của nhà cung cấp, vì chỉ xoá commit là chưa đủ. Từ đầu, API key chỉ được để trong file env, và không bao giờ commit file này.

## Cần cài đặt những gì, máy cần có gì để chạy được voice agent?
Cần Python từ 3.11 đến 3.14, trình duyệt Chrome hoặc Edge có micro, và một OpenAI API key. Nếu cài onnxruntime bị lỗi thì dùng Python 3.11 đến 3.13.

## Lab gồm những checkpoint, giai đoạn nào và mỗi phần bao lâu?
Có năm checkpoint trong 4 giờ. CP1 cài đặt và chạy baseline 30 phút, CP2 viết knowledge base 60 phút, CP3 viết bộ đánh giá 40 phút, CP4 tuning 60 phút, CP5 đánh giá bằng giọng nói và nộp bài 50 phút.

## Knowledge base, tài liệu kiến thức file faq cần tối thiểu bao nhiêu mục?
Knowledge base cần ít nhất 15 mục, lấy từ tài liệu thật của một domain. Mỗi mục bắt đầu bằng một heading câu hỏi, nên chứa từ khoá người dùng hay nói, và trả lời ngắn từ 1 đến 3 câu.

## Bộ câu hỏi đánh giá eval, file questions json cần bao nhiêu câu?
Cần ít nhất 15 câu, trong đó ít nhất 3 câu ngoài phạm vi. Câu hỏi phải diễn đạt khác heading, ví dụ dùng từ đồng nghĩa, viết không dấu hoặc văn nói. Lệnh voice agent eval phải đạt từ 80 phần trăm trở lên.

## Phần tuning cần thử bao nhiêu cấu hình?
Thử ít nhất 3 cấu hình như VAD, model, giọng đọc hay số token tối đa, mỗi cấu hình hỏi cùng ít nhất 5 câu. Đo latency và chất lượng thật, ghi vào mục 4 của ARCHITECTURE kèm kết luận chọn cấu hình nào.

## Lệnh submission check kiểm tra những gì trước khi nộp?
Lệnh này kiểm tra ARCHITECTURE và EVALUATION không còn chữ TODO, knowledge base đủ 15 mục, eval đủ 15 câu với 3 câu ngoài phạm vi, retrieval đạt 80 phần trăm, report README có link video Google Drive, và file env không bị commit.

## Bot hay cắt lời, trả lời khi tôi chưa nói xong hoặc đang ngập ngừng thì sửa thế nào?
Tăng tham số VAD stop secs dần từ mặc định 0 phẩy 2 giây lên khoảng 0 phẩy 6 đến 1 giây. Giá trị lớn hơn giúp bot chờ bạn nói xong, đổi lại phản hồi chậm hơn một chút.

## Bot tự ngắt lời vì nghe thấy tiếng loa của chính nó thì làm sao?
Hãy dùng tai nghe để micro không thu tiếng loa. Nếu không có tai nghe, đặt ALLOW INTERRUPTIONS bằng false để mic bị bỏ qua trong lúc bot đang nói.

## Mở trang web, kết nối được nhưng bot không nghe thấy gì, không phản hồi thì làm sao?
Hãy cho phép trình duyệt dùng micro, và mở bằng địa chỉ localhost cổng 7860 thay vì địa chỉ IP, vì WebRTC cần secure context.
