# Luraph tools

## Luraph 14.9 v17

- [Tải ZIP tool](luraph-deobf-14.9-v17.zip) · [SHA-256](luraph-deobf-14.9-v17.zip.sha256)
- [Tải output deobf 54 mẫu](luraph-14.9-deobf-output-v17.zip) · [SHA-256](luraph-14.9-deobf-output-v17.zip.sha256)
- [Source và hướng dẫn](luraph-deobf/README.md)
- [Kết quả kiểm chứng và giới hạn](luraph-deobf/VALIDATION.md)

Bản v17 đối chiếu bốn repo upstream và gom **54 mẫu 14.9** riêng biệt
(SixZensED 51, Zain20m 3, Xyraniz 0). Runtime tích hợp từ commit
`a4515263ca78f0c7a188a5735a5af4150de009ef` của `QuocHoa789/kikikiki`.
Thêm `--clean` để chạy AST hooking → mô phỏng → REPL giải mã → CFG/SSA →
polish/naming, xuất `runtime/clean.luau` và `clean_report.json`.
**221 regression** đã chạy qua từ gói giải nén sạch.

Gói output kèm theo chứa kết quả deobf của 54 mẫu (`corpus/`, không gồm file
`.bin` đầu vào) cùng hai output clean thật cho mẫu inline và compression.
Đây là hành vi đã quan sát và listing phân tích một phần; **chưa khôi phục
đầy đủ source gốc hay SSA** (`complete_source_recovery: false`).

```bash
cd luraph-deobf
python3 luraph_deobf.py protected.lua out/ --clean --runtime-timeout 90
# out/protected/runtime/clean.luau và clean_report.json

# Bản loader giữ VM tự chứa, có thể xuất thêm khi cần:
python3 luraph_deobf.py protected.lua out/ --clean --native
```
