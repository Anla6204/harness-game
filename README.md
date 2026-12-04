# Harness Game

Bộ hướng dẫn làm game cho agent có quyền đọc và chạy lệnh trong project. Harness giúp brainstorm, lập kế hoạch, xác minh công cụ, triển khai và lưu tiến độ để tiếp tục qua nhiều phiên.

## Phân việc cho subagent

Agent chính có thể giao các task độc lập trong cùng giai đoạn cho subagent của client. Mỗi task có phạm vi file, tài nguyên cần dùng và tiêu chí nghiệm thu. Bảng task trong project giúp ngăn hai worker cùng nhận một việc, cho biết task nào đang chờ, và lưu kết quả để bàn giao giữa các phiên. Agent chính kiểm tra kết quả rồi tiếp tục công việc. Bạn review bản tổng hợp ở cuối giai đoạn.

Trong project đã cài harness, có thể giao việc bằng câu sau.

> Đọc lại harness-game và tiến độ hiện tại. Chuyển các việc còn lại của giai đoạn đã chốt vào bảng task. Cho phép dùng tối đa hai subagent cùng lúc khi công việc độc lập. Agent chính giữ scene Unity và ngân sách provider, kiểm tra kết quả rồi làm tiếp đến mốc review.

Nếu phiên có công cụ giao việc, agent chính dùng công cụ đó. Phiên chỉ có một agent vẫn có thể làm tuần tự trên cùng bảng. Với CLI cục bộ đã được phép dùng, bộ chạy đi kèm có thể khởi chạy một worker cho mỗi lệnh. [Hướng dẫn chia việc, nhận kết quả và đổi agent](docs/task-agents.md).

Với asset đã nhập vào Unity, có thể chạy bộ kiểm tra trong Editor và đính kèm báo cáo JSON vào task. [Cách kiểm tra asset Unity](docs/unity-asset-checks.md).

## Tìm và kiểm tra quyền asset

Mỗi task asset ưu tiên tìm mẫu có sẵn trên các nguồn phù hợp. Agent kiểm tra quyền tải, chỉnh sửa, phát hành và bàn giao trước khi dùng. Nếu có vấn đề, ưu tiên xác minh hoặc xin quyền, đáp ứng điều kiện giấy phép, rồi sửa riêng phần vướng nếu được phép. Thay toàn bộ chỉ khi các phương án giữ asset không đáp ứng. Khi thiếu mẫu phù hợp, dùng Tripo, chỉnh qua Blender nếu cần rồi mới cân nhắc dựng mới bằng Blender. [Quy trình và hồ sơ quyền asset](skills/harness-game/references/asset-sourcing.md).

## Ảnh, 3D và âm thanh qua provider

Harness có CLI tạo media độc lập: OpenAI cho ảnh/chỉnh ảnh, Tripo v3 cho 3D,
ElevenLabs cho SFX/thoại/nhạc; cũng ghi nhận đầu ra từ MCP/CLI/plugin sẵn có của
agent. Không cần cài OhMyGame. Harness vẫn điều phối game, Unity/Blender và kiểm
tra chất lượng trong engine.

Mỗi asset lưu recipe, hash tham chiếu, provider/model, mã job, file nguồn và bằng
chứng review để chuyển agent mà không tạo lại. Có giới hạn số lần tạo theo giai
đoạn đã được cho phép; mặc định chưa cho phép gọi API trả phí. File được tạo xong
vẫn phải xem/nghe và kiểm tra trong game mới được ghi nhận chất lượng.

Xem [hướng dẫn provider, cài đặt, budget và phục hồi job](docs/media-providers.md).
Các adapter đã kiểm thử bằng phản hồi giả lập; cần xác minh bằng tài khoản và
công cụ thực tế trước khi sản xuất. API key/credits độc lập với gói coding agent.

## Cài vào project game

Chuẩn bị Git, Python 3.10+ và client agent bạn muốn dùng. Bộ cài dùng thư viện chuẩn Python. Trên Windows, nếu máy dùng Python Launcher, thay `python` bằng `py -3`.

Ví dụ trên Windows trong PowerShell hoặc CMD. Chạy lệnh clone một lần. Nếu đã có repo tại đường dẫn này, chuyển tới phần cập nhật.

```powershell
git clone https://github.com/Anla6204/harness-game.git "D:\Games\harness-game"
```

Chọn **một lệnh** tương ứng với client. Thay `D:\Games\MyGame` bằng thư mục gốc project mà agent sẽ mở.

| Client | Lệnh cài | Skill và hướng dẫn trong project |
|---|---|---|
| Codex Desktop (project local), CLI hoặc IDE | `python "D:\Games\harness-game\install.py" --project "D:\Games\MyGame" --client codex` | `.agents/skills/harness-game/`, `AGENTS.md` |
| Claude Code | `python "D:\Games\harness-game\install.py" --project "D:\Games\MyGame" --client claude` | `.claude/skills/harness-game/`, `CLAUDE.md` |
| Google Antigravity IDE (Gemini) | `python "D:\Games\harness-game\install.py" --project "D:\Games\MyGame" --client antigravity` | `.agents/skills/harness-game/`, `AGENTS.md` |
| Gemini CLI | `python "D:\Games\harness-game\install.py" --project "D:\Games\MyGame" --client gemini` | `.gemini/skills/harness-game/`, `GEMINI.md` |
| OpenCode, kể cả khi chạy model DeepSeek | `python "D:\Games\harness-game\install.py" --project "D:\Games\MyGame" --client opencode` | `.opencode/skills/harness-game/`, `AGENTS.md` |

Trên macOS/Linux, dùng đường dẫn của máy bạn. Ví dụ cho Claude Code:

```sh
git clone https://github.com/Anla6204/harness-game.git "$HOME/harness-game"
python3 "$HOME/harness-game/install.py" --project "$HOME/Games/MyGame" --client claude
```

Bộ cài thêm hướng dẫn vào file dự án hiện có và chép CLI vào `.harness-game/game_harness.py`. Muốn dùng nhiều client, chạy bộ cài cho từng client trên **cùng thư mục project**. Model DeepSeek chọn theo cấu hình OpenCode. Các website chat độc lập nằm ngoài phạm vi bộ cài.

## Dùng với Gemini trong Antigravity IDE

Mở thư mục gốc của project game trong Antigravity IDE. Trong bảng Agent, mở **… → Customizations → Skills** để kiểm tra `harness-game`, sau đó gửi “Dùng harness-game để đọc trạng thái project và tiếp tục task hiện tại”. Codex và Antigravity dùng chung skill và hướng dẫn trong workspace. Nếu đã cài bằng `--client codex`, Antigravity có thể dùng ngay các tệp đó. Để nâng cấp từ repo mới nhất, dùng `--client antigravity --update` theo phần cập nhật bên dưới.

[Tài liệu skill của Antigravity IDE](https://antigravity.google/docs/ide/skills)

## Mở agent và chạy thử

1. Mở **project game** trong client đã chọn và bắt đầu phiên mới để client đọc hướng dẫn project. Với Codex Desktop, chọn thư mục project local.
2. Gửi yêu cầu: “Dùng harness-game để đọc trạng thái project, xác định giai đoạn hiện tại và kiểm tra những công cụ cần cho việc tiếp theo.”
3. Kiểm tra agent đọc `SKILL.md` trong thư mục tương ứng ở bảng trên. Nếu agent bỏ qua skill, yêu cầu mở trực tiếp file đó và làm theo workflow.

Ví dụ giao việc dài: “Hoàn thành giai đoạn chơi thử đã chốt. Sau mỗi task, kiểm tra và lưu checkpoint rồi làm task khả thi tiếp theo. Gửi bản build tổng hợp để tôi review ở cuối giai đoạn.”

Workflow đi từ ý tưởng → thiết kế → setup → tiền sản xuất → triển khai → nghiệm thu. Unity, Blender, Tripo và MCP được quản lý riêng theo công cụ và client. Harness hướng dẫn xác minh chúng theo từng task. Quyền chạy lệnh và khả năng đọc quota phụ thuộc client. Ngưỡng dừng dưới 5% áp dụng khi có số liệu thực. Các quy tắc chạy liên tục là hướng dẫn trong phiên agent, còn tự mở lượt mới chưa được hỗ trợ.

## Cập nhật bản đã cài

Windows, dùng được từ bất kỳ thư mục nào trong PowerShell hoặc CMD:

```powershell
git -C "D:\Games\harness-game" pull --ff-only
python "D:\Games\harness-game\install.py" --project "D:\Games\MyGame" --client codex --update
```

macOS/Linux:

```sh
git -C "$HOME/harness-game" pull --ff-only
python3 "$HOME/harness-game/install.py" --project "$HOME/Games/MyGame" --client claude --update
```

Nếu pull thất bại, xử lý lỗi Git trước khi chạy bộ cài. Lặp lại lệnh Python với từng client đã cài. `--update` sao lưu các file harness khác nội dung vào `.harness-game/backups/`. Thiết kế, quyết định và checkpoint nằm trong `.game/`, bộ cài chỉ cập nhật các tệp do harness cung cấp. Yêu cầu agent đọc lại skill hoặc mở phiên mới nếu agent vẫn dùng hướng dẫn cũ.

## CLI và trạng thái project

Các lệnh dưới đây là tùy chọn cho người muốn kiểm tra hoặc bàn giao thủ công. Chạy tại thư mục project sau khi cài. Chỉ dùng `init` khi chưa có trạng thái.

```sh
python .harness-game/game_harness.py doctor
python .harness-game/game_harness.py init --idea "Game khám phá văn hóa Đồng Tháp"
python .harness-game/game_harness.py decision "Người dùng chốt góc nhìn thứ ba"
python .harness-game/game_harness.py checkpoint --task NPC "Đã dựng NPC. Còn hội thoại."
python .harness-game/game_harness.py context --task NPC --role discovery
```

`doctor` dò executable trên PATH. `run --task NPC -- codex exec -` là ví dụ runner tùy chọn cho CLI nhận prompt qua stdin. `.game/brief.md` lưu ý tưởng và `.game/state.sqlite3` lưu quyết định, checkpoint và sự kiện chạy. Khi chuyển máy, mang theo cả `.game/` cùng project.

Mã bộ cài nằm ở [install.py](install.py), runtime nằm ở [game_harness.py](game_harness.py) và workflow bắt đầu từ [SKILL.md](skills/harness-game/SKILL.md).

Chạy kiểm thử từ repo nguồn:

```sh
python -m unittest discover -s tests -v
```
