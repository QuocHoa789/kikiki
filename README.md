# Luraph tools

## Luraph 14.9 v13

- [Tải ZIP](luraph-deobf-14.9-v13.zip) · [SHA-256](luraph-deobf-14.9-v13.zip.sha256)
- [Source và hướng dẫn](luraph-deobf/README.md)
- [Kết quả kiểm chứng và giới hạn](luraph-deobf/VALIDATION.md)

Bản v13 tiếp tục từ v12 và gói 14.9-v3 của `QuocHoa789/kikiki`, giữ các sửa
đổi v5/v6 và tích hợp runtime từ `QuocHoa789/kikikiki`. Báo cáo `complete`
chỉ đúng khi cả handler đều được hạ **và** CFG không có cạnh/đích chưa biết;
hai trạng thái được ghi riêng thành `complete_handler_lowering` và
`complete_control_flow`. **189 regression** đã chạy qua.

Tool hiện phục hồi hành vi đã quan sát và listing phân tích một phần;
chưa khôi phục đầy đủ source gốc hay SSA.

```bash
cd luraph-deobf
python3 luraph_deobf.py script.lua out/
# Runtime yêu cầu luau và luau-ast trong PATH:
python3 luraph_deobf.py script.lua out/ --runtime --runtime-timeout 60
```
