# Luraph v14.9 Deobfuscator

Tool phân tích/deobfuscate **Luraph Obfuscator v14.9** (Lua/Luau, Roblox).
Bản **v5** tiếp tục từ gói 14.9-v3 của `QuocHoa789/kikiki` và tích hợp runtime
từ `QuocHoa789/kikikiki`. Các commit và SHA-256 nằm trong `UPSTREAM.json`.
Bộ kiểm chứng static trước đây có 49 sample; điều này không đồng nghĩa với việc
runtime khôi phục hoàn chỉnh 49 script. **Chưa khôi phục đầy đủ source gốc/SSA.**

## Cấu trúc file Luraph 14.9

Luraph 14.9 có 2 biến thể đầu ra (cùng dùng chung 1 VM):

### Biến thể 1: VM trực tiếp (37/49 sample)
```
-- header comment (ghi rõ v14.9)
return({ <60+ hàm VM đã làm rối> }):B()(...);
       └── 1 long-string [[...]] hoặc [==[...]==] chứa bytecode buffer
           (base85-encoded, KHÔNG nén — string.sub bỏ 4 ký tự header "LPH?")
```
Lưu ý: Luraph dùng long-string nhiều cấp (`[[...]]`, `[==[...]==]`) vì
payload base85 có thể chứa `]]` — tool tự nhận biết mọi cấp.

### Biến thể 2: compression wrapper (12/49 sample)
```
return(function()
  -- base85 decoder (gsub 5 ký tự -> string.pack("<I4", ...))
  -- LZ77 + adaptive arithmetic DEcompressor (port của LZMA-lite)
  local U = g(h)        -- payload 1 -> SOURCE của VM loader tầng 2
  h = g(F)              -- payload 2 -> bytecode VM (nén)
  h = buffer.fromstring(h)
  g,F = pcall(loadstring, U, "Luraph   ")
  return F(h)           -- chạy VM loader với bytecode buffer
end)()(...)
```

## Pipeline của tool

```
file.lua
  │ 1. detect (header comment / heuristics)
  │ 2. phân biệt biến thể:
  │    - vm-variant: file = loader source trực tiếp, payload = bytecode buffer
  │    - compression-variant: payload nén bằng LZ77 + arithmetic
  │ 3. base85 decode (bỏ 4 ký tự header, 'z' -> '!!!!!',
  │    mỗi nhóm 5 ký tự -> 4 byte little-endian)
  │ 4. (compression) LZ77 + adaptive arithmetic decode (range coder 11-bit,
  │    literal tree 8 ngữ cảnh, matched literal, match/rep distances,
  │    state machine 12 trạng thái)  ← port y hệt Lua gốc, đã đối chiếu
  ▼
stage-2 loader source (Lua/Luau)  +  bytecode VM (buffer)
  │ 5. beautify tầng source:
  │    - chuẩn hoá số: 0X19_ / 0B10_1 / 0x1__2 -> decimal
  │    - decode string escape (\101, \x69, \z, \u{...})
  │    - gỡ opaque predicate hằng (if <số> then / for <range> unroll)
  │    - unflatten state machine while-true (nếu state là hằng số)
  │    - tách bảng loader thành từng function, thụt lề đúng
  │    - anonymous function -> multi-line
  ▼
stage2.clean.lua  (VM loader đọc được)  +  bytecode.bin + bytecode.strings.txt
```

## Cách dùng

```bash
# 1 file
python3 luraph_deobf.py script.lua out/

# cả thư mục
python3 luraph_deobf.py samples/ out/

# AST hooks + môi trường Roblox mô phỏng + REPL live-decode + VM dump/lift
# Yêu cầu luau và luau-ast trong PATH; chế độ này thực thi script đầu vào.
python3 luraph_deobf.py script.lua out/ --runtime --runtime-timeout 60

# Chỉ định công cụ và số vòng giải mã constant (mỗi vòng tối đa 128 slot)
python3 luraph_deobf.py script.lua out/ --runtime \
  --luau /path/to/luau --luau-ast /path/to/luau-ast \
  --runtime-constant-rounds 2

# Chạy runtime một lần, không giữ REPL
python3 luraph_deobf.py script.lua out/ --runtime --runtime-one-shot
```

Output trong `out/<tên file>/`:
- `<tên>.payloadN.bin` — blob sau base85
- `<tên>.bytecodeN.bin` — bytecode VM buffer (vm-variant, không nén)
- `<tên>.bytecodeN.strings.txt` — chuỗi trích từ bytecode
- `<tên>.outN.bin` — dữ liệu sau giải nén (compression-variant)
- `<tên>.stage2.lua` — source VM loader khôi phục (raw)
- `<tên>.stage2.clean.lua` — source đã beautify (đọc được)
- `runtime/source.luau` — source hành vi đã quan sát, bỏ marker nội bộ và kiểm tra cú pháp
- `runtime/run.log`, `runtime/report.json` — log, trạng thái thật và tiến độ từng bước
- `runtime/combined.hooks.json` — vị trí loop/dispatch được hook bằng AST
- `runtime/vm_dump.json` — đồ thị VM gốc từ runtime, giữ string dạng hex và table references
- `runtime/protos.json`, `runtime/vm_trace.json` — dữ liệu cho lifter và trace có giới hạn
- `runtime/lifted/` — listing từng proto, `cfg_pN.json`, `lift_report.json`
- `runtime/fallback-vm/` — dump dự phòng nếu runtime chưa capture được proto

Chỉ beautify riêng:
```bash
python3 beautify.py stage2.lua > stage2_clean.lua
```

## Những gì đã được deobfuscate

✅ Toàn bộ lớp nén (base85 + range coder) — khôi phục nguyên vẹn
✅ Source VM loader tầng 2 — dạng Lua/Luau đọc được, có tên method,
   hằng số đã gỡ rối, opaque predicate đã gỡ
✅ Trích chuỗi/hằng số từ bytecode (tagged encoding: 0xe7=str, 0x00/32/33/34=num)
✅ Đường dump VM: instrumented runner chạy trong luau CLI → dump
   VM state/proto đã chạm tới, disassembly có tên opcode khi nhận diện được
✅ **Lifter bảo thủ** (`src/lift.py`): chỉ lower handler nhận diện trọn vẹn,
    truyền literal trong basic block, giữ alias scratch state đơn giản và kết
    quả call/table allocation trong register, sửa chiều conditional và cộng
    bước tăng PC vào đích nhảy.
   Chạy: `python3 src/lift.py script.lua dump_dir/ outdir/`.
   Output là **listing phân tích**, dùng label/goto kiểu Lua 5.2, không phải
   executable Luau. Handler chưa hỗ trợ được giữ rõ với `UNRESOLVED` và source
   handler trong report; không lặng lẽ bỏ qua closure, return hoặc shared state.
   Dùng `--strict` để trả mã 2 nếu còn bất kỳ instruction chưa lower.

✅ **Runtime tích hợp cho đường phân tích 14.9**:
   1. `runtime_hooks.py` dùng AST thật của `luau-ast`, chèn loop guard và capture
      các array tại dispatch; giữ nguyên string/comment và xử lý byte offsets.
   2. Runtime upstream chạy trong môi trường Roblox mô phỏng; adapter cục bộ
      `runtime/capture14.luau` nối các capture với `CHAIN.dumpProtos`.
   3. REPL giữ phiên; driver yêu cầu các lazy slot còn thiếu qua `CHAIN.fetch`.
      Giải mã có giới hạn số slot, số vòng và thời gian. Có test lấy constant
      từ `__index` của VM mô phỏng trong cùng phiên Luau.
   4. Dump chuyển sang input lifter; CFG dựng basic blocks, cạnh và predecessors.
    Handler chưa biết là ranh giới chưa xác định; **chưa có SSA hoàn chỉnh**.
    Các handler chỉ gán alias/chains vào scratch local được hạ bảo thủ, còn
    handler có call, loop hoặc control flow vẫn được đánh dấu unresolved.
   5. Runtime dựng source từ API/thao tác đã quan sát, đặt tên theo ngữ cảnh;
      driver bỏ marker nội bộ và kiểm tra cú pháp bằng parser Luau.

   Compression wrapper dùng stage-2 source đã giải nén để hook chunk được
   `loadstring` nạp; chunk mới được lưu và có tối đa một lần chạy lại có hook.
   Nếu chưa capture được proto, driver thử đường dump VM dự phòng trong phần
   ngân sách thời gian còn lại và lưu riêng kết quả.

⚠️ Đây vẫn là **behavioral reconstruction + partial VM lifting**. Nhánh/callback
chưa chạy không được bảo đảm phục hồi. Native runtime có thể dừng ở loop,
anti-tamper hoặc timeout. `report.json` luôn ghi trạng thái thật; có file output
không đồng nghĩa với khôi phục thành công đầy đủ. Runtime chỉ chạy với `--runtime`;
môi trường mô phỏng này không phải OS-level sandbox.

Mã thoát runtime: `0` = phiên mô phỏng kết thúc, `2` = lỗi công cụ/build,
`3` = chạy một phần/script error/abort, `124` = timeout. `0` không chứng minh
source gốc đã được phục hồi đầy đủ. CLI chính truyền mã lỗi runtime ra ngoài.

⏳ Lớp VM bytecode (instructions) — pipeline đầy đủ đã có (xem `src/`):
   - `make_runner.py` — build instrumented Luau runner (thay `buffer` bằng
     logging wrapper, fake env Roblox bằng stub, dump VM state)
   - chạy bằng `luau` CLI (đã cài trong Termux) → VM thực thi thật,
     dump 14 proto + trace lệnh thực hiện + bảng hằng số
   - `luraph_deobf.py` (src) — recover ~163 opcode handler từ dispatch tree,
     phân loại (ADD/SUB/MUL/MOD/LE/EQ/CALL/SETTABLE/GETGLOBAL/CLOSURE...),
     disassembly + pseudo-source với hằng số/chuỗi inline
   - `lift.py` — listing bảo thủ và CFG theo role thực tế từng file
   - `decompile.py` — legacy pseudo-Lua với layout cố định; không còn được gọi
     tự động cho các layout khác

Cách chạy pipeline VM đầy đủ:
```bash
python3 src/luraph_deobf.py script_obfuscated.lua out_vm/
# out_vm/: vm_state.json, protos.json, disasm.lst, disasm_pN.lst,
#          opcode_names.json, run.log, lifted/lifted_pN.lua,
#          lifted/cfg_pN.json, lifted/lift_report.json

# Bộ regression, bao gồm kiểm thử thật bằng Luau CLI và live REPL
python3 -m unittest discover -s tests -v
```

## File

| file | vai trò |
|---|---|
| `luraph_deobf.py` | pipeline chính (detect → base85 → decompress → beautify) |
| `luatoken.py` | tokenizer Lua/Luau (0x/0b/underscore, \z \x \u) |
| `luaparse.py` | parser + chuẩn hoá số/chuỗi |
| `beautify.py` | transform passes + renderer |
| `decompress_ref.py` | bản decompress tham chiếu (chậm, để đối chiếu) |
| `reftrace.py` | trace từng op để debug format |
| `getmethod.py` | trích 1 method từ loader source |
| `runtime_hooks.py` | hook loop/dispatch bằng AST Luau |
| `runtime_bridge.py` | REPL, live constant requests, chuyển dump giữ nguyên bytes |
| `runtime_deobf.py` | điều phối runtime, giới hạn, kiểm tra output và báo lỗi |
| `src/lift_semantics.py` | nhận diện handler trọn vẹn, tránh nhầm identifier |
| `src/control_flow.py` | CFG basic blocks trên các cạnh đã chứng minh |
| `src/dump_log.py` | parse section, JSON byte strings, không làm lẫn bảng |

## Credit

Sample từ: Zain20m/Samples, Xyraniz/Obfuscator-Samples,
SixZensED/luau-obfuscator-samples. Credit gốc: numberonebayernfan (air),
etl_c (Cdaily). Tool phục vụ nghiên cứu/deobfuscation, giữ nguyên credit
sample khi chia sẻ.
