# Luraph v14.9 Deobfuscator

Tool phân tích/deobfuscate **Luraph Obfuscator v14.9** (Lua/Luau, Roblox).
Bản **v17** tiếp tục từ v16 và gói 14.9-v3 của `QuocHoa789/kikiki`, giữ các sửa đổi v5/v6 và tích hợp runtime
từ `QuocHoa789/kikikiki`. Các commit và SHA-256 nằm trong `UPSTREAM.json`.
Bộ kiểm chứng static trước đây có 49 sample; điều này không đồng nghĩa với việc
runtime khôi phục hoàn chỉnh 49 script. **Chưa khôi phục đầy đủ source gốc/SSA.**

## Cập nhật v17

- Đã đối chiếu bốn repo upstream: SixZensED có **51** mẫu 14.9, Zain20m có
  **3** (kể cả sample 2 ghép nhiều đoạn), Xyraniz không có mẫu 14.9. Tổng **54**
  nội dung riêng biệt. `tools/collect_samples.py` tạo corpus có manifest gồm
  commit, đường dẫn gốc và SHA-256. Sample không nằm trong gói source.
- Runtime từ commit `a4515263ca78f0c7a188a5735a5af4150de009ef` của
  `QuocHoa789/kikikiki` đã được đối chiếu; ZIP và năm module đang tích hợp
  không đổi nội dung so với upstream.
- Thêm `--clean` để chạy AST hooking → mô phỏng → REPL giải mã → CFG/SSA →
  polish/naming → xuất `runtime/clean.luau` sau khi parser Luau chấp nhận.
  `runtime/report.json` ghi đủ sáu bước; `clean_report.json` ghi hash, trạng thái
  thực thi và phạm vi **hành vi đã quan sát**. Đây chưa phải source gốc gỡ VM đầy đủ.
- Bỏ marker nội bộ bằng scanner token: giữ nguyên dòng `--@...` bên trong string
  nhiều dòng. Rerun bị lỗi không giữ lại `clean.luau` cũ như kết quả mới.
- `tools/validate_samples.py` kiểm tra hash, unpack và tùy chọn xuất/compile native
  loader trên toàn corpus mà không chạy protected script.
- **221 regression qua** từ gói được giải nén sạch. Hai output clean thật
  (inline và compression) đều qua `luau-compile --null`; cả hai lần chạy chỉ
  phục hồi một phần và vẫn báo `complete_source_recovery: false`.

```bash
python3 luraph_deobf.py protected.lua output/ --clean --runtime-timeout 90
# output/protected/runtime/clean.luau và clean_report.json

# Bản loader giữ VM tự chứa, có thể xuất thêm khi cần:
python3 luraph_deobf.py protected.lua output/ --clean --native

# Các checkout cần có sẵn; --sixzens/--zain20m/--xyraniz nhận đường dẫn khác.
python3 tools/collect_samples.py samples-14.9
python3 tools/validate_samples.py samples-14.9 validation-corpus --native
# Tiếp tục sau khi ngắt, giữ các kết quả unpack/export đã có:
python3 tools/validate_samples.py samples-14.9 validation-corpus --native --resume
```

## Cập nhật v16

- Peel prologue guard dùng chung của biến thể compression
  (`if s_N[27]==s_N[15] ...`) trước khi parse phần thân, nhưng chỉ nhận khi phần
  còn lại đã có lowering chứng minh hoặc là body cân bằng. Guard được render
  nguyên văn, giữ đúng thứ tự đọc/ghi shared state.
- Thêm `GUARDED_RAW` và `CONTEXT_OPAQUE`: handler chưa chuyên biệt hóa vẫn được
  giữ trong listing với call/loop/shared-state thay vì bị bỏ mất. Chúng được
  đếm riêng là `opaque`; `complete`, `complete_handler_lowering` và
  `complete_control_flow` đều yêu cầu `opaque == 0`.
- Render opaque body bằng token tách khoảng trắng để `while s_x`, `then return`
  không bị ghép thành identifier sai; constant là table/function giữ identity
  qua `vm_arrays[...]` thay vì bịa literal. CFG vẫn phân tích các handler opaque
  để không mất cạnh điều khiển.
- Mẫu compression thật (`zain_sample3`): **unresolved 1.866 → 0**, opaque
  **4.722/6.663**, 128 proto, SSA verified, `complete=false`.
  Mẫu inline (`sixzens 14.9/8`): **unresolved 8 → 0**, opaque **8/8.569**,
  24 proto, SSA verified, `complete=false`. Đây là độ phủ phân tích, **không
  phải** khôi phục source gốc: 4.722 handler vẫn chưa được chuyên biệt hóa.
- **210 regression qua** trong workspace; bổ sung test cho guard peel,
  `GUARDED_RAW`, `CONTEXT_OPAQUE`, opaque accounting và identity của table
  constant.

## Cập nhật v15

- Publisher không còn cần token khi `--dry-run`; lỗi API khác 404 không bị hiểu
  nhầm thành release chưa tồn tại. Tên repo được kiểm tra trước khi gọi API và
  tên asset được URL-encode.
- Asset trùng tên nhưng khác nội dung mặc định bị từ chối, không xoá bản cũ.
  Chỉ thay khi truyền `--replace-existing`; nếu SHA-256 trùng metadata GitHub,
  publisher nhận diện lần chạy lại và không upload trùng.
- Token trong ví dụ được nhập ẩn bằng `read -s`, không viết thẳng vào lệnh để
  tránh lưu trong history. **207 regression qua**; 10 kiểm thử mới phủ lỗi API,
  repo không hợp lệ, asset trùng, checksum filename và URL encoding.

## Cập nhật v14

- Thêm `tools/publish_release.py`: tạo GitHub Release và upload gói ZIP, chỉ đọc
  token từ biến môi trường (không nhận token qua tham số dòng lệnh), kiểm tra
  SHA-256 với file `.sha256` trước khi upload, thay asset cũ khi chạy lại.
- 8 regression mới phủ checksum sai/thiếu, chế độ `--dry-run`, tạo release,
  dùng lại release và thay asset, cùng xử lý lỗi HTTP. `tools/` được đưa vào gói
  phát hành.
- **197 regression qua**. Công cụ chỉ đăng tải artifact đã kiểm chứng; không
  thay đổi phạm vi phục hồi source.

## Cập nhật v13

- Báo cáo `complete` chỉ đúng khi cả handler đều được hạ **và** CFG không có
  cạnh/đích chưa biết. Hai trạng thái được ghi riêng thành
  `complete_handler_lowering` và `complete_control_flow`, ở từng proto lẫn báo
  cáo tổng. `complete_source_recovery` vẫn luôn `false`.
- **189 regression qua** trong workspace. Regression xác nhận snapshot bị cắt
  không thể bị báo nhầm là hoàn chỉnh.

## Cập nhật v12

- Đồng bộ gói phát hành với mã lifter/CFG hiện tại. Jump thường và iterator có
  đích ngoài snapshot vẫn giữ handler đã nhận diện; CFG ghi cạnh thiếu và
  `complete: false`, không tự bịa instruction đích.
- **187 regression qua** trong workspace và gói giải nén sạch. Phạm vi phục hồi
  source không tăng; xem `VALIDATION.md` để biết giới hạn và kiểm chứng.

## Cập nhật v11

- Đích nhảy nằm ngoài snapshot được giữ lại dưới dạng cạnh CFG bị thiếu; handler
  có ngữ nghĩa đã nhận diện không còn bị tính nhầm là `UNRESOLVED`. Áp dụng cho
  cả jump thông thường lẫn handler iterator có jump. CFG vẫn đánh dấu
  `complete: false` và ghi `missing_edges`; không tự tạo instruction hoặc label
  để giả vờ snapshot đầy đủ.
- **184 regression qua**. Đây là cải tiến phân loại giữa độ phủ ngữ nghĩa và
  tính đầy đủ CFG, không làm tăng độ phủ source recovery.

## Cập nhật v10

- Phân tích luồng PC bằng AST cho handler có guard động: giữ cả hai nhánh khi
  chưa biết trạng thái, giữ nhánh return/break/continue và bước tăng PC thật.
  Lệnh còn chưa lower về register vẫn có thể có cạnh CFG đã xác định trong mô
  hình snapshot. Số `unresolved` không bị đổi thành thành công giả.
- Xuất thêm `contextual_handlers.luau`, giữ toàn bộ guard, helper, shared cell,
  vararg và giao thức return của dispatch đã chọn. Module cần **VM context sống**;
  không thể dùng bảng dump thay thế các cell thật. Muốn loader tự chứa, dùng
  `--native` như trước. Hai đường dùng chung bộ renderer đã kiểm chứng.
- Dùng AST chọn dispatch chính khi có bootstrap, và lấy trọn body đến bước tăng
  PC cuối cùng; lệnh tăng PC nằm giữa handler không còn cắt mất phần body sau đó.
- Mảng bị phát hiện sửa, gán lại hoặc thoát qua alias/helper trong dispatch không
  được dùng để đoán PC từ snapshot. Thay đổi từ bên ngoài mô hình capture vẫn
  chưa được giải quyết đầy đủ. PC bị closure khác sửa và vòng lặp đổi PC giữ cạnh động. Điều kiện
  `repeat` được xét cả khi hoàn tất body và khi `continue`.
- Trên capture nén 80 proto cũ, SSA đi được qua **2.751/5.483 lệnh**, thay vì
  80 ở v9. Đây là độ phủ của mô hình CFG/SSA, **không phải tỷ lệ phục hồi source**:
  vẫn còn 4.445 lệnh chưa lower. Module contextual đã qua parser Luau.
- **182 regression qua**. Đối chiếu loader nén mới giữ khớp 5.599 sự kiện lệnh
  và 23.880 scalar, cùng dừng ở lỗi môi trường giả lập. Xem `VALIDATION.md`.

## Cập nhật v9

- Lifter tự xuất `ssa_pN.json`: SSA register có dominator, dominance frontier,
  phi đã lọc bằng liveness, hỗ trợ vòng lặp và vòng có nhiều lối vào. Entry tổng
  hợp giữ giá trị cell đầu vào chưa biết khi có cạnh quay về lệnh đầu tiên.
- Bộ kiểm tra SSA phát hiện định nghĩa trùng, giá trị dùng trước định nghĩa,
  giá trị không chi phối nơi dùng và phi thiếu đầu vào từ predecessor.
- Call, table access và phép toán có thể gọi metamethod tạo phiên bản register
  mới cho các cell stack có thể bị sửa. Kết quả call được ghi vào đích sau
  tác dụng phụ. Handler shared-state/closure chưa phân tích được có effect
  `opaque`; token `memory` giữ thứ tự tác động đến heap, stack và VM context.
- CFG ghi `missing_edges` và không coi chỗ kết thúc dump là return đã chứng minh.
  Listing không truyền literal qua khoảng PC bị thiếu. SSA chỉ đi theo cạnh đã
  biết; các block chưa chứng minh tới được nằm trong `excluded_blocks`.
- Báo cáo runtime có trạng thái SSA, số phi và số handler opaque. Đây là
  **SSA phân tích trên snapshot đã capture**, chưa phải SSA đầy đủ của VM tự
  sửa bytecode hoặc source Luau độc lập. Xem `VALIDATION.md` để biết kết quả.
- Điều kiện ghép có thể đọc register sau khi gọi metamethod giữ effect opaque;
  tool không coi mọi operand là cùng một snapshot trước phép so sánh.
- **156 regression qua** trong workspace, gồm kiểm tra SSA theo các đường chạy
  nhánh/vòng lặp và runtime Luau thật. Chưa khôi phục đầy đủ source gốc.

## Cập nhật v8

- Runtime mặc định dùng `--runtime-capture-makers auto`: AST chứng minh binding
  của closure và proto trước khi chèn capture ngay sau lệnh tạo hàm. Các khai
  báo bị che khuất, binding bị gán lại và scope không còn nhìn thấy được không
  bị gộp theo tên. Layout chưa chứng minh được giữ đường capture tại dispatch,
  kèm lý do trong manifest. `on` yêu cầu có ít nhất một maker đã chứng minh;
  `off` giữ chế độ capture cũ.
- Ghi quan hệ function → proto bằng object VM thật; nhiều closure chung proto
  vẫn giữ tham chiếu upvalue riêng cho từng hàm. Tham số phụ/scratch không còn
  khiến mất toàn bộ quan hệ function/proto. Nếu chưa xác định được tham số
  upvalue, report ghi `upvalues_identified: false` thay vì chọn tùy tiện.
- `runtime/closure_graph.json` liên kết danh tính function, proto và bảng
  upvalue với `vm_dump.json`. Các cell chỉ số 0 và table reference được giữ
  nguyên. `execution_observed` chỉ nói proto xuất hiện trong trace đã giữ;
  `false` không chứng minh hàm chưa chạy khi trace bị cắt.
- Với compression có đúng một source và một buffer đã giải nén, CLI chạy
  trực tiếp loader đó bằng giao thức `F(buffer)(...)`. Buffer nhúng nguyên byte,
  có SHA-256, và report ghi `input_scope: extracted-loader-with-external-buffer`.
  Đây là phân tích loader đã trích; wrapper nén bên ngoài không được chạy lại.
- Source/chunk chứa string không phải UTF-8 và CR/CRLF được nhúng lossless.
  Capture hỗn hợp giữ cả bootstrap dispatch và maker của VM chính. Lifter lọc
  các bản ghi maker theo SHA-256 source; bootstrap hoặc chunk khác nằm trong
  `excluded_protos`, tránh dùng handler của VM này cho VM khác.
- **138 regression qua** trong workspace. Chi tiết corpus, kiểm chứng release,
  các lần chạy thật và giới hạn tiếp tục được ghi trong `VALIDATION.md`.
  Các thay đổi này chưa phải SSA hoặc phục hồi đầy đủ source gốc.

## Cập nhật v7

- Có `--native` để xuất `native_loader.luau` tự chứa: chuyên biệt dispatch theo
  opcode bằng AST, giữ bytecode, helper và các cell/upvalue của VM thật trong
  chính file đầu ra. Đây là loader VM đã biến đổi, **chưa phải source gốc đã gỡ VM**.
- Hỗ trợ cả VM trực tiếp, loader nhúng và compression wrapper. Với compression,
  buffer gốc được nhúng dưới dạng escape byte và entrypoint được gọi đúng.
- Getter/setter giữ các biến và global sống; giao thức return giữ số lượng giá trị,
  `nil` cuối danh sách, vararg, `break` và `continue`. Opcode ngoài khoảng chuyên
  biệt dùng nguyên dispatch dự phòng; guard động và opcode tự sửa không bị đoán.
- File có nhiều interpreter dùng dispatch có số so sánh opcode lớn nhất duy
  nhất làm mục tiêu chuyên biệt; các vòng bootstrap còn lại giữ nguyên. Report
  liệt kê mọi ứng viên và vòng được chọn; nếu hòa, tool từ chối chọn tùy tiện.
  Kiểm chứng được neo vào đúng dispatch đã xuất, kể cả khi có bootstrap ở trước.
- Sửa biên token ở code minify, nhánh `elseif` nằm dưới guard động và scope của
  nhánh được chọn. Trường hợp local bị chuyển ra khỏi scope của điều kiện
  `repeat` được từ chối rõ ràng thay vì xuất code sai.
- Parser AST/hook đọc được đủ 256 giá trị byte trong string. Source giải nén được
  lưu nguyên byte; metadata chỉ rõ source và buffer dùng cho native export.
- `--native-validate` đối chiếu thứ tự `proto:pc:opcode`, các operand scalar theo
  cả hai chiều, giá trị trả về/lỗi và đối số `print` scalar. Mất trace, timeout,
  kết quả khác hoặc giá trị chưa so sánh được không được chứng nhận khớp.
- CLI giữ thư mục con và tách file trùng stem, đồng thời bỏ qua cây output khi
  chạy lại. Có `native_status.json` và mã thoát khác 0 khi xuất/kiểm chứng lỗi.
- **109 test qua** trên workspace và gói giải nén sạch; **49/49 sample** xuất và
  biên dịch native loader thành công, gồm 10 file có nhiều interpreter. Ba mẫu
  chạy đối chiếu đều khớp phần đã quan sát nhưng vẫn dừng ở lỗi môi trường giả
  lập. Chi tiết và giới hạn nằm trong `VALIDATION.md`; v6 dưới đây là lịch sử.

## Cập nhật v6

- Bổ sung handler closure theo hai đường factory/cached, giữ danh tính cell của
  upvalue mở, chỉ số capture bắt đầu từ 0 và thứ tự gọi factory thật.
- Bổ sung vararg, khởi tạo/thực thi iterator coroutine, ghi bảng qua upvalue,
  tham chiếu stack/operand array và lời gọi helper giữ nguyên hàm VM gốc.
- Sửa chuẩn hóa dấu ngoặc làm hỏng đối số trong `helpers[index](value)`.
- Tokenizer đọc đúng số mũ và `...`. Dispatch bị bao bởi guard được chuyên biệt
  theo opcode; các guard động, tác dụng phụ và scope local vẫn được giữ.
- Đường dump dự phòng cho compression wrapper gọi hàm entry được loader trả về.
  Trên sample nén số 3, đường này đã capture được 80 proto thay vì dump rỗng.
- Scanner phân biệt payload thật với string/comment minh họa và tách loader VM
  nhúng trong file ghép. Sample số 2 của Zain20m được nhận đúng là loader nhúng;
  `.entry.lua` giữ code chạy, còn `.stage2.lua` là bản phân tích bỏ payload.
- `lift_report.json` có `context_dependencies`, `requires_vm_context` và
  `complete_source_recovery`. `complete` chỉ nói các handler trong dump đã được
  lower hết hay chưa; không phải chứng nhận source gốc đã được phục hồi.
- Có bộ đóng gói tái lập với manifest SHA-256 cho từng file và checksum archive.
  83 regression qua trên cả workspace và gói đã giải nén; bộ 49 sample đều
  unpack được source tầng 2 và dữ liệu. Đây không phải khôi phục source gốc
  hoàn chỉnh. Xem `VALIDATION.md` để biết kết quả và giới hạn của từng sample.

## Cấu trúc file Luraph 14.9

Luraph 14.9 có 2 biến thể đầu ra (cùng dùng chung 1 VM):

### Biến thể 1: VM trực tiếp
```
-- header comment (ghi rõ v14.9)
return({ <60+ hàm VM đã làm rối> }):B()(...);
       └── 1 long-string [[...]] hoặc [==[...]==] chứa bytecode buffer
           (base85-encoded, KHÔNG nén — string.sub bỏ 4 ký tự header "LPH?")
```
Lưu ý: Luraph dùng long-string nhiều cấp (`[[...]]`, `[==[...]==]`) vì
payload base85 có thể chứa `]]` — tool tự nhận biết mọi cấp.

### Biến thể 2: compression wrapper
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
python3 luraph_deobf.py --version

# 1 file
python3 luraph_deobf.py script.lua out/

# cả thư mục
python3 luraph_deobf.py samples/ out/

# Xuất loader Luau tự chứa; cần luau-ast trong PATH, chưa thực thi input
python3 luraph_deobf.py script.lua out/ --native

# Xuất và chạy đối chiếu trong môi trường giả lập; cần cả luau và luau-ast
python3 luraph_deobf.py script.lua out/ --native-validate --native-timeout 20

# Tùy chọn khoảng chuyên biệt; opcode khác vẫn dùng dispatch gốc
python3 luraph_deobf.py script.lua out/ --native --native-max-opcode 255

# AST hooks + môi trường Roblox mô phỏng + REPL live-decode + VM dump/lift
# Yêu cầu luau và luau-ast trong PATH; chế độ này thực thi script đầu vào.
python3 luraph_deobf.py script.lua out/ --runtime --runtime-timeout 60

# Chỉ định công cụ và số vòng giải mã constant (mỗi vòng tối đa 128 slot)
python3 luraph_deobf.py script.lua out/ --runtime \
  --luau /path/to/luau --luau-ast /path/to/luau-ast \
  --runtime-constant-rounds 2

# Chạy runtime một lần, không giữ REPL
python3 luraph_deobf.py script.lua out/ --runtime --runtime-one-shot

# Yêu cầu capture closure maker; trả lỗi nếu không chứng minh được maker nào
python3 luraph_deobf.py script.lua out/ --runtime --runtime-capture-makers on

# Tắt maker capture để so sánh với đường capture tại dispatch
python3 luraph_deobf.py script.lua out/ --runtime --runtime-capture-makers off

# Chạy một loader/buffer đã được trích trước đó
python3 runtime_deobf.py loader.stage2.lua runtime-out/ 60 --bytecode loader.out1.bin

# Lifter: tắt riêng module contextual/CFG có guard, giữ đường phân tích cũ
python3 src/lift.py script.lua dump_dir/ lifted/ --no-contextual

# Chỉ định parser AST cho lifter
python3 src/lift.py script.lua dump_dir/ lifted/ --luau-ast /path/to/luau-ast
```

Output trong `out/<tên file>/`:
- `static_report.json` — kết quả unpack, lỗi từng payload và scope `file`/`embedded-loader`
- `<tên>.entry.lua` — loader VM có payload được tách từ file ghép, nếu có
- `<tên>.payloadN.bin` — blob sau base85
- `<tên>.bytecodeN.bin` — bytecode VM buffer (vm-variant, không nén)
- `<tên>.bytecodeN.strings.txt` — chuỗi trích từ bytecode
- `<tên>.outN.bin` — dữ liệu sau giải nén (compression-variant)
- `<tên>.stage2.lua` — source VM loader khôi phục (raw)
- `<tên>.stage2.clean.lua` — source đã beautify (đọc được)
- `native/native_loader.luau` — loader Luau tự chứa, giữ helper/bytecode/context VM
- `native/native_handlers.luau` — module handler chuyên biệt dùng trong loader
- `native/native_report.json` — hash source/buffer, binding, khoảng opcode và kết quả parse
- `native/native_status.json` — trạng thái lần xuất/kiểm chứng mới nhất qua CLI chính
- `native/native_validation.json`, `native/validation/` — đối chiếu và log nếu có yêu cầu
- `runtime/source.luau` — source hành vi đã quan sát, bỏ marker nội bộ và kiểm tra cú pháp
- `runtime/run.log`, `runtime/report.json` — log, trạng thái thật và tiến độ từng bước
- `runtime/combined.hooks.json` — vị trí loop/dispatch được hook bằng AST
- `runtime/vm_dump.json` — đồ thị VM gốc từ runtime, giữ string dạng hex và table references
- `runtime/protos.json`, `runtime/vm_trace.json` — dữ liệu cho lifter và trace có giới hạn
- `runtime/closure_graph.json` — quan hệ closure/proto/upvalue; table ID tham chiếu `vm_dump.json`
- `runtime/lifted/` — listing từng proto, `cfg_pN.json`, `lift_report.json`
- `runtime/lifted/ssa_pN.json` — SSA register trên CFG đã biết, phi, memory barrier và kết quả kiểm tra
- `runtime/lifted/contextual_handlers.luau` — module dispatch giữ guard, cần VM context sống; không phải source độc lập
- `runtime/fallback-vm/` — dump dự phòng nếu runtime chưa capture được proto

`native_validation.json` tách `passed` (các quan sát so sánh được khớp nhau) khỏi
`execution_completed` (cả hai VM thực thi thành công). Hai VM cùng dừng ở một lỗi
có thể có `passed: true` và `execution_completed: false`. Điều đó chỉ kiểm chứng
phần chạy đã quan sát, không chứng minh các nhánh chưa chạy hoặc phục hồi source
hoàn chỉnh. Giá trị trả về/đối số `print` là table, function hoặc userdata chưa
được so sánh cấu trúc nên không được đánh dấu kiểm chứng thành công. Mã thoát 0
của `--native` chỉ nói xuất thành công; của `--native-validate` nói các quan sát
khớp nhau. Lỗi xuất/đối chiếu trả 2. Chế độ validate có thực thi script đầu vào,
với cùng giới hạn môi trường giả lập như các đường runtime khác.

Chỉ beautify riêng:
```bash
python3 beautify.py stage2.lua > stage2_clean.lua
```

## Phát hành lên GitHub

`tools/publish_release.py` tạo GitHub Release và upload file ZIP. Token chỉ được
đọc từ biến môi trường, không truyền qua đối số:

```bash
# Kiểm tra archive/checksum, không gọi mạng hoặc cần token
python3 tools/publish_release.py --repo owner/repo --dry-run

# Tạo release v<phiên bản> và upload package/luraph-deobf-<phiên bản>.zip
read -rsp 'GitHub token: ' GITHUB_TOKEN; echo
export GITHUB_TOKEN
python3 tools/publish_release.py --repo owner/repo
unset GITHUB_TOKEN
```

Script từ chối upload nếu SHA-256 không khớp file `.sha256`. Nếu release/tag đã
có asset cùng tên khác nội dung, mặc định script từ chối và giữ nguyên asset.
Chỉ dùng `--replace-existing` sau khi kiểm tra release hiện có. Dùng token
fine-grained chỉ cho repo đích với quyền **Contents: write**; thu hồi token ngay
nếu đã từng bị dán vào chat hoặc log.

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

    Closure và tham chiếu array có thể xuất hiện dưới dạng `vm_arrays["b"][pc]`.
    Đây là tham chiếu đến bảng VM thật; tool không dựng lại một bảng mới từ dump
    bị rút gọn rồi coi hai bảng là cùng một đối tượng. Các helper và `scratch_*`
    cũng cần interpreter context. Vì vậy ngay cả proto không còn `UNRESOLVED`
    vẫn có thể cần VM gốc để thực thi; listing không phải source Luau độc lập.

✅ **Runtime tích hợp cho đường phân tích 14.9**:
   1. `runtime_hooks.py` dùng AST thật của `luau-ast`, chèn loop guard và capture
      maker khi chứng minh được, hoặc array tại dispatch; giữ nguyên string/comment
      và xử lý byte offsets.
   2. Runtime upstream chạy trong môi trường Roblox mô phỏng; adapter cục bộ
      `runtime/capture14.luau` nối các capture với `CHAIN.dumpProtos`.
   3. REPL giữ phiên; driver yêu cầu các lazy slot còn thiếu qua `CHAIN.fetch`.
      Giải mã có giới hạn số slot, số vòng và thời gian. Có test lấy constant
      từ `__index` của VM mô phỏng trong cùng phiên Luau.
    4. Dump chuyển sang input lifter; CFG dựng basic blocks, cạnh và predecessors.
     SSA register dùng phi để nối giá trị tại nhánh/vòng lặp. Handler chưa biết
     là ranh giới chưa xác định; shared-state chưa phân tích là opaque effect.
     **Chưa có SSA đầy đủ cho closure, VM context và bytecode tự sửa**.
    Các handler chỉ gán alias/chains vào scratch local được hạ bảo thủ, còn
    handler có call, loop hoặc control flow vẫn được đánh dấu unresolved.
   5. Runtime dựng source từ API/thao tác đã quan sát, đặt tên theo ngữ cảnh;
      driver bỏ marker nội bộ và kiểm tra cú pháp bằng parser Luau.

   Compression wrapper có một source/một buffer đã giải nén dùng trực tiếp
   loader được bind buffer, có phạm vi phân tích ghi rõ trong report. Các chunk
   `loadstring` khác vẫn được lưu và có tối đa một lần chạy lại có hook. Nếu chưa
   capture được proto, driver thử đường dump VM dự phòng trong phần ngân sách
   thời gian còn lại và lưu riêng kết quả.

⚠️ Đây vẫn là **behavioral reconstruction + partial VM lifting**. Nhánh/callback
chưa chạy không được bảo đảm phục hồi. Native runtime có thể dừng ở loop,
anti-tamper hoặc timeout. `report.json` luôn ghi trạng thái thật; có file output
không đồng nghĩa với khôi phục thành công đầy đủ. Runtime chỉ chạy với `--runtime`;
môi trường mô phỏng này không phải OS-level sandbox.

Mã thoát runtime: `0` = phiên mô phỏng kết thúc, `2` = lỗi công cụ/build,
`3` = chạy một phần/script error/abort, `124` = timeout. `0` không chứng minh
source gốc đã được phục hồi đầy đủ. CLI chính truyền mã lỗi runtime ra ngoài.
Unpack static trả mã `1` nếu không thu được payload/source cần thiết hoặc có
lỗi decode/decompress; không còn báo thành công chỉ vì đã tạo thư mục output.

⏳ Lớp VM bytecode (instructions) — pipeline đầy đủ đã có (xem `src/`):
   - `make_runner.py` — build instrumented Luau runner (thay `buffer` bằng
     logging wrapper, fake env Roblox bằng stub, dump VM state)
   - chạy bằng `luau` CLI (đã cài trong Termux) → VM thực thi thật,
     dump 14 proto + trace lệnh thực hiện + bảng hằng số
   - `luraph_deobf.py` (src) — recover ~163 opcode handler từ dispatch tree,
     phân loại (ADD/SUB/MUL/MOD/LE/EQ/CALL/SETTABLE/GETGLOBAL/CLOSURE...),
     disassembly + pseudo-source với hằng số/chuỗi inline
    - `lift.py` — listing bảo thủ, CFG và SSA register theo role thực tế từng file
    - `register_ir.py`, `ssa.py` — effect register/memory, dominator, phi và kiểm tra SSA
   - `decompile.py` — legacy pseudo-Lua với layout cố định; không còn được gọi
     tự động cho các layout khác

Cách chạy pipeline VM đầy đủ:
```bash
python3 src/luraph_deobf.py script_obfuscated.lua out_vm/
# out_vm/: vm_state.json, protos.json, disasm.lst, disasm_pN.lst,
#          opcode_names.json, run.log, lifted/lifted_pN.lua,
#          lifted/cfg_pN.json, lifted/ssa_pN.json, lifted/lift_report.json

# Bộ regression, bao gồm kiểm thử thật bằng Luau CLI và live REPL
python3 -m unittest discover -s tests -v

# Gói source/runtime/tests hiện tại, không kèm sample hoặc output phân tích
python3 package_release.py
# -> package/luraph-deobf-14.9-v17.zip và .zip.sha256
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
| `src/maker_capture.py` | chứng minh binding và capture quan hệ closure/proto/upvalue |
| `runtime_bridge.py` | REPL, live constant requests, chuyển dump giữ nguyên bytes |
| `runtime_deobf.py` | điều phối runtime, giới hạn, kiểm tra output và báo lỗi |
| `src/lift_semantics.py` | nhận diện handler trọn vẹn, tránh nhầm identifier |
| `src/control_flow.py` | CFG basic blocks trên các cạnh đã chứng minh |
| `src/guarded_flow.py` | luồng PC qua guard động, phát hiện array/PC thay đổi và xuất module contextual |
| `src/register_ir.py` | effect register và memory, barrier cho call/metamethod/shared state |
| `src/ssa.py` | SSA register, liveness, dominator, phi và kiểm tra định nghĩa/nơi dùng |
| `src/dump_log.py` | parse section, JSON byte strings, không làm lẫn bảng |
| `src/structured_handlers.py` | handler closure/vararg/iterator được match trọn vẹn |
| `src/specialize_dispatch.py` | chuyên biệt opcode nhưng giữ guard và scope local |
| `src/native_export.py` | xuất loader Luau giữ context và đối chiếu hành vi đã quan sát |
| `package_release.py` | đóng gói source tái lập và xác minh manifest/checksum |
| `tools/publish_release.py` | tạo GitHub Release và upload gói ZIP đã xác minh checksum |
| `source_scan.py` | tách payload/loader nhúng theo biên string và comment |

## Credit

Sample từ: Zain20m/Samples, Xyraniz/Obfuscator-Samples,
SixZensED/luau-obfuscator-samples. Credit gốc: numberonebayernfan (air),
etl_c (Cdaily). Tool phục vụ nghiên cứu/deobfuscation, giữ nguyên credit
sample khi chia sẻ.
