# Luraph tools

## Luraph 14.9 v5

- [Tải ZIP](luraph-deobf-14.9-v5.zip) · [SHA-256](luraph-deobf-14.9-v5.zip.sha256)
- [Source và hướng dẫn](luraph-deobf/README.md)
- [Kết quả kiểm chứng và giới hạn](luraph-deobf/VALIDATION.md)

Bản v5 tích hợp runtime, AST hooks, live constant decoding, VM dump và lifter
bảo thủ. Cập nhật scratch handler giữ thứ tự đọc bảng và dùng chung register
storage. Bộ 37 regression tests chạy qua; dump mẫu 14.9 có 6.519/7.010
instruction được lower, còn 491 unresolved.

Tool hiện phục hồi hành vi đã quan sát và listing phân tích một phần;
chưa khôi phục đầy đủ source gốc hay SSA.

```bash
cd luraph-deobf
python3 luraph_deobf.py script.lua out/
# Runtime yêu cầu luau và luau-ast trong PATH:
python3 luraph_deobf.py script.lua out/ --runtime --runtime-timeout 60
```
