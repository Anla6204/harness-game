# Giao việc cho subagent trong một giai đoạn làm game

Bạn giao một mục tiêu cho agent chính, chẳng hạn hoàn thiện đoạn đẩy xe, từ hình dáng chiếc xe đến tiếng bánh lăn trong bản Unity. Agent chính chia phần model và âm thanh cho hai người thực hiện, nhận từng kết quả rồi ráp vào một scene. Bạn nhận một bản chơi để nhận xét ở cuối giai đoạn. Người nhận việc có thể là subagent của client, một CLI được phép chạy, hoặc chính agent hiện tại nếu công việc cần làm lần lượt.

Sau khi cập nhật harness vào project như [hướng dẫn cài](../README.md), mở thư mục **game** trong Codex Desktop, Claude Code hay client đang dùng và gửi:

> Đọc trạng thái hiện tại và tiếp tục giai đoạn đã chốt. Với các việc độc lập, dùng bảng task của harness và giao subagent nếu phiên này cho phép. Agent chính nhận phần tích hợp Unity, kiểm tra kết quả của từng task và gửi bản chơi để tôi review cuối giai đoạn. Tiếp tục dùng các job media và ngân sách đã có.

## Công việc nào có thể làm đồng thời?

| Task trong ví dụ | Đầu ra và phạm vi | Khi nào làm được |
|---|---|---|
| `cart-model` | File xuất từ Blender, ảnh xoay bốn góc và ghi chú kích thước trong `Work/CartModel` | Đã có mẫu xe được chốt và Blender chạy được |
| `wheel-loop` | File âm thanh vòng lặp và điểm bắt đầu/kết thúc trong `Work/WheelAudio` | Đã có bản thu dùng được và công cụ chỉnh âm thanh |
| `unity-integration` | Scene thử, build và bản ghi xe lăn | Agent chính đã kiểm tra và nhận cả hai kết quả trên |

Hai task đầu có thể chạy song song. Task thứ ba cần cả hai đầu ra. Nếu hai task khác nhau đều phải mở cùng Unity project, khai báo cùng tài nguyên độc quyền, ví dụ `unity-editor`. Với scene hoặc prefab, cần phân phạm vi gồm cả tệp `.meta`. Các khai báo giúp các agent phối hợp. Quyền truy cập tệp thực tế phụ thuộc client. Agent chính vẫn phải đối chiếu các tệp đã thay đổi.

## Xem và thử bảng task

Các lệnh dùng được trong CMD và PowerShell từ thư mục game đã cài harness và có `.game/`. Mẫu bên dưới dành cho project ví dụ. Khi áp dụng cho game hiện có, agent tạo plan trong project dựa trên `.game/tasks.md`, sửa đường dẫn, ID và tiêu chí theo giai đoạn thực tế, sau đó chạy `plan` với file đó.

```text
python .harness-game/task_harness.py --project . plan .harness-game/examples/tasks/cart-slice.json
python .harness-game/task_harness.py --project . status cart-slice
python .harness-game/task_harness.py --project . packet cart-slice cart-model
```

`max_parallel` trong ví dụ là 2. Mỗi đường dẫn khai báo là tên tệp hoặc thư mục tính từ gốc project. Một thư mục bao gồm cả tệp con. Mỗi task khai báo role, kết quả cần đạt, phụ thuộc, đường dẫn đọc/ghi, tài nguyên độc quyền, công cụ và tiêu chí kiểm tra. Trước khi chuẩn bị worker, agent phải đối chiếu công cụ và nguồn asset được phép sử dụng. Với Tripo/ElevenLabs hoặc dịch vụ trả phí, bảng task dùng chung với [sổ job media](media-providers.md) để duy trì đúng ngân sách và tránh gọi lại.

## Nhận việc, làm và nộp kết quả

Với subagent có sẵn trong client, agent chính nhận task trước rồi mới giao:

```text
python .harness-game/task_harness.py --project . claim cart-slice cart-model --worker artist-1
python .harness-game/task_harness.py --project . claim cart-slice wheel-loop --worker audio-1
```

Mỗi lần nhận việc thành công trả về một gói giao việc và token riêng. Agent chính gửi gói cùng các tham chiếu cho đúng worker. Ngay khi client trả mã subagent, agent chính ghi mã thật bằng `bind PHASE TASK --token TOKEN --handle MA_SUBAGENT`, theo dõi worker bằng công cụ của client rồi nhận phản hồi. Token chỉ dùng để nộp kết quả cho lần nhận việc đó. Trong phiên chỉ có một agent, agent lần lượt nhận, làm và kiểm tra các task trên cùng bảng.

Nếu đã cho phép chạy một CLI khác và CLI đó nhận được prompt qua stdin, agent có thể dùng `task_worker.py --project . --worker NAME PHASE TASK -- CLI ARGUMENTS`. Adapter tự nhận task rồi gửi gói việc cho CLI. Bỏ bước `claim` thủ công khi dùng cách này. Worker phải lưu kết quả tại đường dẫn trong gói được cấp. Việc chạy một CLI khác sử dụng tài khoản, quyền và hạn mức của CLI đó.

Mẫu kết quả cho `cart-model` nằm ở `.harness-game/examples/tasks/cart-model-result.example.json`. Sau khi làm xong, worker điền đường dẫn đã đổi, bằng chứng có thật, trạng thái từng tiêu chí, nhận xét kiểm tra và mã job media nếu có. Mẫu để các tiêu chí ở `pending`; chỉ đổi thành `pass` sau khi kiểm tra. Nếu bạn tự thử, thay `TOKEN_VUA_NHAN` và đường dẫn kết quả bên dưới bằng dữ liệu từ lần chạy:

```text
python .harness-game/task_harness.py --project . submit cart-slice cart-model --token TOKEN_VUA_NHAN --result Work/CartModel/result.json
python .harness-game/task_harness.py --project . status cart-slice
```

Agent chính mở file, xem hoặc nghe bằng chứng và kiểm tra phạm vi sửa. Sau đó nó chạy `review cart-slice cart-model --decision accept --note "nhận xét đã kiểm tra"` khi đủ tiêu chí, hoặc dùng `--decision rework` kèm vấn đề cần sửa. Khi nhận kết quả, bảng yêu cầu mọi tiêu chí đạt và kiểm tra bằng chứng vẫn khớp với hash lúc nộp. Chỉ `accept` mới cho phép bắt đầu các task phụ thuộc. Task vừa nộp tiếp tục giữ phạm vi cho tới khi agent chính xử lý kết quả. Bước này diễn ra trong phiên agent. Bạn chỉ cần tham gia sớm khi có quyết định thực sự cần người dùng.

## Chuyển model hoặc xử lý gián đoạn

```text
python .harness-game/task_harness.py --project . handoff cart-slice
python .harness-game/task_harness.py --project . status cart-slice
```

Bảng task nằm trong `.game/tasks.sqlite3`. Chạy `phases` để tìm tên giai đoạn nếu cần. Giữ toàn bộ project, kể cả `.game/`, khi chuyển từ Codex sang Claude hoặc Gemini. Agent mới đọc bản bàn giao, kiểm tra task đang chạy, việc chờ nhận và bước tiếp. Với Tripo đã gửi nhưng mất kết nối, tra mã job cũ trước khi xử lý model. Nếu worker cũ còn chạy, dùng client ban đầu để theo dõi hoặc dừng nó.

Nếu xác minh worker **đã dừng**, agent chính xem phần việc còn trên đĩa, lấy số `attempt` từ `status`, rồi chạy `release PHASE TASK --attempt N --stopped --note "lý do và phần việc giữ lại"` trước khi giao lại. Worker mới nhận token mới. Nếu cần dừng giao thêm task, dùng `pause PHASE --note TEXT`. Agent chính xử lý riêng các worker hay dịch vụ đang thực thi. Khi được phép tiếp tục, dùng `resume PHASE`.

Mỗi lần sắp mở worker mới, agent chính cân nhắc chi phí ngữ cảnh và hạn mức còn lại. Nếu client báo quota thực dưới 5%, agent lưu bàn giao và dừng giao thêm. Nếu client không cung cấp số liệu, agent ghi “chưa biết”. Khi bảng báo `ready_for_phase_review`, agent chính so kết quả cả giai đoạn với mục tiêu và gửi bản chơi, bằng chứng cùng các vấn đề còn lại.
