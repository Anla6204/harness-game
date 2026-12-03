# Tạo ảnh, 3D và âm thanh qua provider

Harness Game điều phối thiết kế, task, engine và kiểm tra chất lượng. Provider chỉ
tạo asset. Không cần cài hoặc chạy OhMyGame. Phần này học cách tách provider,
lưu recipe và tiếp tục job của OhMyGame; xem [nguồn tham khảo](../THIRD_PARTY_NOTICES.md).

## Các kết nối đã triển khai

| Kết nối | Khả năng trực tiếp | Điều kiện |
|---|---|---|
| OpenAI API | Tạo ảnh, chỉnh ảnh theo ảnh tham chiếu; xuất PNG | `OPENAI_API_KEY`, model GPT Image có quyền truy cập |
| Tripo API v3 | Text/image → 3D GLB, texture/PBR theo model, tiếp tục job bằng ID | `TRIPO_API_KEY`, credits và model phù hợp |
| ElevenLabs API | Hiệu ứng âm thanh, lời thoại, nhạc; xuất MP3 | `ELEVENLABS_API_KEY`, quyền model/voice tương ứng |
| Công cụ sẵn có của agent | Ghi nhận kết quả từ native tool, MCP, CLI hoặc plugin | Agent tự gọi công cụ đã kết nối rồi nhập kết quả vào ledger |

Model lập trình (Codex/Claude/Gemini/DeepSeek) độc lập với provider tạo media.
Đăng nhập Codex không tự cung cấp OpenAI API key. Nếu client đã có công cụ tạo
ảnh/Tripo dùng được, agent có thể dùng nhánh `external`; không bắt buộc mua API
khác. Meshy, Gemini image, ComfyUI… thuộc nhánh external, chưa có adapter HTTP
riêng. Multiview, rigging và retexture cũng cần công cụ ngoài đã được xác minh.

## Cập nhật vào project

PowerShell **hoặc** CMD:
```powershell
git -C "D:\Games\harness-game" pull --ff-only
python "D:\Games\harness-game\install.py" --project "D:\Games\MyGame" --client codex --update
```
Thay client nếu dùng Claude/Gemini/Antigravity/OpenCode như README. Bộ cài đưa
CLI, adapter, recipe mẫu và hướng dẫn vào project, giữ nguyên `.game/` hiện có.

Yêu cầu agent:
> Đọc lại harness-game. Dùng provider media để hoàn thiện giai đoạn đã chốt.
> Kiểm tra các công cụ đã kết nối trước; chốt art direction, âm thanh, tiêu chí
> chất lượng và ngân sách nếu còn thiếu. Tạo concept rồi 3D, sửa bằng Blender,
> đưa vào Unity và kiểm tra ảnh/âm thanh trong game. Lưu job để đổi agent không
> tạo lại. Tiếp tục các task khả thi và tổng hợp review ở cuối giai đoạn.

## Cấu hình và kiểm tra

Chạy trong thư mục project:
```powershell
python .harness-game/media_harness.py doctor
python .harness-game/media_harness.py doctor --probe
```
`doctor` không gọi dịch vụ. `--probe` chỉ kiểm tra xác thực bằng API đọc, không tạo
asset; kết nối thành công chưa chứng minh model được cấp quyền hoặc đầu ra đẹp.

Lưu key trong cấu hình secret của client hoặc biến môi trường của tiến trình
chạy CLI. Không ghi key vào recipe, `.game`, Git hoặc chat. Với PowerShell, có
thể nhập kín cho terminal hiện tại (ví dụ Tripo; thay tên biến cho provider khác):
```powershell
$mediaKey = Read-Host "Tripo API key" -AsSecureString
$env:TRIPO_API_KEY = [System.Net.NetworkCredential]::new('', $mediaKey).Password
Remove-Variable mediaKey
python .harness-game/media_harness.py doctor --probe
```
Đây là cú pháp PowerShell, không dùng trong CMD. Biến trên chỉ có hiệu lực với
terminal này và tiến trình con; Codex Desktop đang chạy ở nơi khác không tự nhận
biến đó. Nếu dùng native/MCP/plugin, dùng cách xác thực của công cụ đó.

## Chạy một asset

Agent thường thực hiện các bước này; không cần người dùng tự chạy từng lệnh.

1. Tạo `.game/art-direction.md`, `.game/audio-direction.md` theo thiết kế đã chốt.
2. Chép mẫu từ `.harness-game/examples/media/` sang `.game/recipes/`, sửa model,
   prompt, tham chiếu, tiêu chí và nguồn/quyền sử dụng. Model mẫu là ví dụ đã
   tham khảo tài liệu, không bảo đảm tài khoản có quyền gọi. Kiểm tra giới hạn
   model trước khi gửi. Với lời thoại phải chọn `voice_id` thật.
3. Chuẩn bị offline: `python .harness-game/media_harness.py prepare .game/recipes/cart.json`.
4. Sau khi người dùng cho phép một lô, ghi tổng số lần tạo của giai đoạn:
   `python .harness-game/media_harness.py budget --phase visual-slice --max-paid-jobs 6 --authorization "Người dùng cho phép tối đa 6 lần tạo cho giai đoạn visual-slice"`.
   Đây là ví dụ, không phải quyền chi tiêu mặc định. Agent chỉ ghi khi đã có
   sự cho phép thực tế. Dùng lại quyền đã có, không hỏi lại mỗi asset.
5. `python .harness-game/media_harness.py submit JOB_ID` (thay JOB_ID bằng ID từ prepare).
6. Tripo: `python .harness-game/media_harness.py resume JOB_ID`. Mỗi lệnh kiểm tra
   một lần, không tạo lại. Nếu còn running/queued, làm việc khác rồi kiểm tra tiếp.
7. Kiểm tra/sửa và nhập asset vào engine. Điền review theo mẫu rồi chạy:
   `python .harness-game/media_harness.py review JOB_ID --evidence .game/reviews/cart.json`.

Hạn mức là **số lần gửi tạo asset**, không phải USD/credits và không phải token
model. Mỗi job lỗi/không rõ kết quả vẫn giữ một chỗ vì có thể đã bị tính phí.
Muốn chặn tiền cứng cần cấu hình ở provider. CLI không kiểm soát được các lệnh
native/MCP chạy ngoài ledger. Ngưỡng token dưới 5% vẫn chỉ áp dụng khi có số liệu
thật từ client, theo workflow hiện có.

## Dùng công cụ của agent thay API trực tiếp

Chọn mẫu `external.json`, ghi đúng tên tool và model thực tế. Prepare và submit
để giữ chỗ cho một lần tạo; agent gọi tool đó, ghi mã job ngay với
`attach JOB_ID --remote-id MA_JOB_THAT`, tiếp tục job bằng tool, lưu file trong
project rồi `ingest JOB_ID --file assets/incoming/cart.glb`. Nếu công cụ không trả
mã job, ghi bằng chứng gọi trong `.game/assets.md`; không tự đặt mã từ xa giả.

Không cần cài thêm MCP cho CLI này. Nó không tự kết nối MCP của client khác,
không lấy token đăng nhập của Codex và không dùng OhMyGame để tạo game.

## Dữ liệu được lưu và cách phục hồi

| Đường dẫn trong project | Mục đích |
|---|---|
| `.harness-game/media_harness.py`, `media_providers.py` | CLI và kết nối trực tiếp |
| `.harness-game/examples/media/` | Recipe ảnh, chỉnh ảnh, 3D, SFX, thoại, nhạc, external và review |
| `.game/recipes/` | Yêu cầu tạo asset của project |
| `.game/media/jobs.sqlite3` | Recipe, hash input, ngân sách theo giai đoạn, mã job, trạng thái, kết quả review |
| `.game/media/assets/JOB_ID/` | Đầu ra gốc, giữ nguyên để truy nguồn |
| `.game/assets.md` | Liên kết source → bản sửa Blender/audio → bản nhập engine, cấu hình và quyền sử dụng |
| `.game/evidence/`, `.game/reviews/` | Ảnh/video/audio thực tế và nhận xét theo tiêu chí |

`list` tóm tắt, `show JOB_ID` xem chi tiết. Mang theo toàn bộ project và `.game/`
khi đổi agent/máy; không mang key trong Git. Gửi lại cùng recipe sẽ lấy job cũ.
Muốn tạo phiên bản mới có chủ đích, đổi `asset_id` thành revision mới và ghi lý do.

Nếu mất kết nối lúc gửi: đừng gửi lại. Kiểm tra dashboard. Tripo có thể gắn ID
thật còn thiếu bằng `attach` rồi `resume`. OpenAI/ElevenLabs là API trả kết quả
đồng bộ trong adapter này: nếu không lấy lại được file từ lịch sử dịch vụ thì
cần một lần tạo mới có chủ đích. CLI không tự làm điều đó. Khi crash để lại file
`.lock`, xác minh không còn tiến trình dùng job trước khi xóa đúng file lock đó.

## Chất lượng và phạm vi kiểm chứng

File tải về luôn có `quality: pending`. Harness kiểm tra chữ ký/độ dài file,
nhưng đó không phải giải mã đầy đủ hay đánh giá nghệ thuật. Agent phải xem ảnh,
kiểm tra 3D, nghe audio và thử trong engine. Review ghi pass/fail/pending kèm
nhận xét, người/model kiểm tra, build và hash bằng chứng; không tự đánh giá đẹp
từ số polygon, kích thước texture hoặc kết quả compile.

Quy trình gồm concept → chọn mẫu → tạo asset → cleanup → nhập engine → kiểm tra
ở góc nhìn/âm lượng gameplay → sửa lỗi → review cuối giai đoạn. Chưa có khả năng
xem/nghe thì ghi pending và tiếp tục việc độc lập. Không hứa mọi provider/model
sẽ cho chất lượng đồ họa cao như nhau.

Kiểm thử trong repo dùng HTTP giả lập và file fixture, không dùng credits thật.
Cần smoke test có ngân sách trên tài khoản người dùng để xác minh end-to-end
với model, network và Unity/Blender thực tế.
