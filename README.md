# Harness Game

Bản nền CLI cho workflow tạo game có ngữ cảnh độc lập với model. Python 3.10+, dùng thư viện chuẩn.

## Bắt đầu

```sh
python game_harness.py --project /path/to/game init --idea "Game khám phá văn hóa Đồng Tháp"
python game_harness.py --project /path/to/game doctor
python game_harness.py --project /path/to/game context --role discovery --task "Hoàn thiện ý tưởng"
python game_harness.py --project /path/to/game decision "Người dùng chốt góc nhìn thứ ba"
python game_harness.py --project /path/to/game checkpoint --task NPC "Đã dựng NPC. Còn hội thoại. Chưa chạy game."
python game_harness.py --project /path/to/game context --task NPC
```

Đưa context cho Codex, Claude, Gemini hoặc DeepSeek trong client đang dùng. Lệnh run có thể gọi CLI nhận prompt qua stdin, ví dụ sau khi kiểm tra CLI đã cài:

```sh
python game_harness.py --project /path/to/game run --task NPC -- codex exec -
```

CLI do người dùng cấu hình thực thi với quyền hiện tại trên máy. Mỗi lượt ghi run_started trước khi gọi agent và run_finished khi kết thúc. Mã thoát thành công chỉ thể hiện tiến trình thành công.

## Quy trình

Discovery → gameplay/narrative → architecture/assets → implementation → verification.
Chọn skill bằng --role. Agent hỏi tối đa ba vấn đề quan trọng mỗi lượt và phân biệt đề xuất với quyết định được người dùng chốt.

Brief ở .game/brief.md. Quyết định và checkpoint lưu bằng SQLite transaction trong .game/state.sqlite3. Sao lưu cả thư mục .game khi chuyển máy. Ngữ cảnh gửi gồm brief, quyết định và checkpoint mới nhất của task; lịch sử sự kiện vẫn được giữ. Khi đổi model, dùng cùng project và task, đối chiếu Git diff.

## Tình trạng triển khai

Đã có CLI, lưu trạng thái, bảy vai trò, gói bàn giao và runner lệnh tùy chỉnh. Hỗ trợ model hiện tại qua bàn giao văn bản hoặc CLI nhận stdin. Chưa có adapter API riêng, tự chuyển provider khi hết quota, tokenizer theo model hoặc đo tiết kiệm token.

Doctor tìm executable trên PATH. Unity/Unreal/Blender cần cấu hình đường dẫn cục bộ nếu chưa ở PATH. MCP, Meshy và Tripo chưa được kết nối tự động. Adapter tương lai phải lưu job ID, khả năng, chi phí và kết quả kiểm tra thật.

## Kiểm thử

```sh
python -m unittest discover -s tests -v
```


## Cài bộ skill vào project game

Python 3.10+ được dùng cho bộ cài và trạng thái. Từ repo harness-game đã tải, chạy một lệnh phù hợp với client đang sử dụng.

```sh
python install.py --project "D:/Games/MyGame" --client codex
python install.py --project "D:/Games/MyGame" --client claude
python install.py --project "D:/Games/MyGame" --client gemini
python install.py --project "D:/Games/MyGame" --client opencode
```

Mỗi lệnh cài skill router và các tài liệu chuyên môn vào thư mục skill của client, chép runtime vào `.harness-game`, thêm hướng dẫn vào AGENTS.md, CLAUDE.md hoặc GEMINI.md. Nội dung hướng dẫn có sẵn được giữ. Cài lại cùng phiên bản là idempotent. Nếu tệp đích đã khác, bộ cài dừng trước khi ghi; sao lưu thay đổi rồi xóa các tệp harness cần nâng cấp và cài lại.

Mở project đó bằng client và yêu cầu “Dùng harness-game giúp tôi hoàn thiện ý tưởng game Đồng Tháp”. Agent đọc router, chọn workflow, thảo luận và lưu trạng thái. Có thể dùng yêu cầu tự nhiên liên quan game để kích hoạt theo mô tả skill và hướng dẫn project. Việc kích hoạt thực tế phụ thuộc phiên bản, quyền và cơ chế nạp skill của client.

DeepSeek sử dụng bộ cài opencode khi chạy qua OpenCode. Bộ này không đăng ký skill vào website trò chuyện của nhà cung cấp model. Chuyển agent bằng cách cài thêm client tương ứng vào cùng project và giữ `.game` khi chuyển máy. Agent tự chạy các lệnh checkpoint theo hướng dẫn; chưa có hook cưỡng chế lưu khi process bị kill.

Workflow chuyên môn gồm discovery, gameplay/narrative, thiết lập công cụ và asset, triển khai/debug, kiểm chứng. Chỉ đọc tài liệu liên quan mỗi lượt. Chưa đo mức tiết kiệm token. Các hướng dẫn tool hỗ trợ khám phá và xác minh công cụ đã có; chưa kèm binary engine, MCP server hoặc adapter dịch vụ tạo 3D.

Tham chiếu cấu trúc skill của client

- https://learn.chatgpt.com/docs/customization/overview
- https://code.claude.com/docs/en/skills
- https://geminicli.com/docs/cli/tutorials/skills-getting-started/
- https://opencode.ai/docs/skills/


## Cập nhật workflow và công cụ

Từ thư mục repo sau khi git pull, chạy:

```sh
python install.py --project "D:/Games/MyGame" --client codex --update
```

--update sao lưu các file harness khác nội dung vào .harness-game/backups trước khi thay thế. Tài liệu thiết kế và cơ sở dữ liệu trong .game được giữ. Chạy tương tự với từng client đã cài. Yêu cầu agent đọc lại skill sau cập nhật.

Workflow hiện có Discovery → Design → Setup → Preproduction → Production → Delivery. “Tiếp tục” tiếp tục giai đoạn đang làm. “Bắt đầu” xử lý các điều kiện còn thiếu trước khi triển khai. Agent cần chủ động đề xuất và hỏi tiếp khi brainstorming còn thiếu quyết định quan trọng. Trạng thái giai đoạn và các việc chờ lưu trong .game/status.md theo hướng dẫn skill.

Setup yêu cầu xác minh công cụ phù hợp với task. Khi thiếu, agent cung cấp hướng dẫn cài/kết nối theo OS và shell, xác minh tài liệu chính thức, chạy probe thực tế. Đổi engine, nền tảng hoặc mốc chất lượng cần theo quyết định người dùng. Preproduction bổ sung task dependencies, asset budgets, scene plan và mục tiêu hiệu năng. Verification phân biệt kiểm thử logic, build, chơi thử, hình ảnh và hiệu năng.

Các quy tắc giai đoạn được thực hiện bằng hướng dẫn cho agent. Chưa có cơ chế bắt buộc chặn mọi thao tác của client. Chưa kiểm thử end-to-end trên Codex Windows hoặc engine thật. Kiểm thử tự động bao phủ runtime và installer; đã kiểm tra nâng cấp có sao lưu và giữ thiết kế project.
