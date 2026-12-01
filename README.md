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
