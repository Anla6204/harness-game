# Kiểm tra asset sau khi Unity import

Agent giữ quyền tích hợp chạy bước này trên prefab hoặc model đã import thành GameObject. Các ngưỡng trong mẫu chỉ minh họa cho xe đẩy. Thay đường dẫn và ngưỡng theo hướng mỹ thuật, góc nhìn và ngân sách của project trước khi sử dụng. Chạy một lần cho cả nhóm asset của giai đoạn.

## Kích hoạt trong project Unity

Sau khi cập nhật harness, file C# nằm ở `.harness-game/unity/`. Để bật cho project Unity mà bạn chọn, dùng **PowerShell**. Điền đường dẫn Unity Editor đúng phiên bản ghi trong `ProjectSettings/ProjectVersion.txt`. Ví dụ dưới giả định game gốc và project Unity nằm ở hai thư mục khác nhau như project Nguyễn Huệ.

```powershell
$game = 'D:\Games\MyGame'
$project = Join-Path $game 'unity\NguyenHue'
$editor = Read-Host 'Nhập đường dẫn đầy đủ tới Unity.exe'
$installed = Join-Path $game '.harness-game\unity'
$editorDir = Join-Path $project 'Assets\Editor\HarnessGame'
$spec = Join-Path $game '.game\asset-checks.json'
$evidence = Join-Path $game '.game\evidence'
New-Item -ItemType Directory -Force -Path $editorDir, $evidence | Out-Null
Copy-Item -LiteralPath (Join-Path $installed 'HarnessAssetAudit.cs') -Destination $editorDir
if (!(Test-Path -LiteralPath $spec)) {
    Copy-Item -LiteralPath (Join-Path $installed 'asset-check.example.json') -Destination $spec
}
notepad $spec
```

Chọn đường dẫn bắt đầu bằng `Assets/` **tính từ thư mục Unity**. Ghi kích thước X/Y/Z theo đơn vị của project, số tam giác tổng, cạnh texture dài nhất và yêu cầu `materials`, `solidCollider` là `required` hoặc `optional`. `expectedBuildTarget` phải khớp mục tiêu đang kiểm tra. Sau khi cập nhật bản checker tại harness, chép lại file C# để project Unity dùng bản mới.

## Chạy một lần cho giai đoạn

Đóng Editor nào đang giữ chính project, hoặc dùng bản làm việc tích hợp riêng đã có asset. Chạy cùng phiên PowerShell trên. Unity thực hiện import và có thể cập nhật cache hoặc metadata. Chỉ agent điều phối chạy công đoạn này sau khi các thay đổi cần thiết đã có trong project.

```powershell
$run = [guid]::NewGuid().ToString('N')
$report = Join-Path $evidence "unity-assets-$run.json"
$log = Join-Path $evidence "unity-assets-$run.log"
$unityArgs = @('-batchmode', '-nographics', '-buildTarget', 'Win64',
    '-projectPath', ('"' + $project + '"'),
    '-executeMethod', 'HarnessGame.Editor.AssetAudit.Run',
    '-harnessSpec', ('"' + $spec + '"'),
    '-harnessReport', ('"' + $report + '"'),
    '-logFile', ('"' + $log + '"'))
$p = Start-Process -FilePath $editor -ArgumentList $unityArgs -PassThru -Wait
if (!(Test-Path -LiteralPath $report)) { throw "Unity chưa xuất báo cáo (mã $($p.ExitCode)). Xem $log" }
$result = Get-Content -Raw -LiteralPath $report | ConvertFrom-Json
$result.assets | Select-Object asset, measuredSize, triangles, largestTextureDimension, solidColliders, failures
if ($p.ExitCode -ne 0 -or $result.result -ne 'pass') { throw "Kiểm tra chưa đạt. Xem $report" }
```

Mã 0 và báo cáo mới có `result=pass` xác nhận các tiêu chí kỹ thuật trong spec. Mã 1 kèm báo cáo ghi các asset có lỗi. Lỗi cấu hình, compile, license, import hoặc khởi động có thể khiến Editor thoát mà chưa xuất được báo cáo. Dùng log và giữ trạng thái kiểm tra là pending khi thiếu bằng chứng. Tên file theo từng lượt giúp tránh nhầm báo cáo cũ. Ghi đường dẫn spec, báo cáo và log vào kết quả task để agent chính kiểm tra; tài liệu/hình chụp review media vẫn ghi riêng.

## Số liệu và cách đọc

| Trường | Phạm vi kiểm tra |
|---|---|
| `measuredSize` | Hộp bao theo trục XYZ ở tư thế import, gồm scale và phép xoay trong cây prefab. Bounds của skinned mesh dùng phạm vi culling đã khai báo. |
| `triangles` | Tổng tam giác của các MeshRenderer và SkinnedMeshRenderer, kể cả mesh dùng lại trên nhiều renderer, object tắt và các LOD. Một quad tính hai tam giác. Đây là ngân sách của toàn asset. |
| `materials`, `largestTextureDimension` | Kiểm tra slot vật liệu so với submesh, shader bị thiếu/lỗi, chiều dài cạnh texture lớn nhất được material tham chiếu trong Editor theo build target đang chọn. Vật liệu tạo bằng script lúc chạy cần kiểm tra trong game. |
| `solidColliders` | Đếm collider 3D enabled, không phải trigger, có mesh nếu dùng MeshCollider và nằm trong nhánh active của prefab. Độ khít và cảm giác va chạm cần chơi thử. |
| `dependencyHash`, `unityVersion`, `buildTarget` | Nhận diện phiên bản asset cùng dependency và môi trường Editor đã kiểm tra. `applicationVersion` là giá trị trong Player Settings. |
| `runtimePerformance`, `visualQuality` | Giá trị pending. Đính kèm đo frame time từ bản chơi trên máy mục tiêu và ảnh gameplay để nghiệm thu các mục tương ứng. |

Unity batch mode và API dùng trong checker được mô tả tại [Unity command line](https://docs.unity3d.com/6000.0/Documentation/Manual/EditorCommandLineArguments.html) và [Mesh.GetIndexCount](https://docs.unity3d.com/6000.0/Documentation/ScriptReference/Mesh.GetIndexCount.html).
