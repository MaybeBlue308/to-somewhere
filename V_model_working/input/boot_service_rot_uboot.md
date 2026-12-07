# Boot Service RoT: phần U-Boot cần sử dụng

> Tài liệu rút gọn từ `boot_service_rot.md`, chỉ giữ contract mà U-Boot cần để
> viết client mailbox và dùng Boot Service.
>
> Những phần bị loại bỏ có chủ ý: code cấu hình BootROM, nội bộ crypto/RoT,
> chi tiết firmware Ibex, provisioning OTP, bảng core đầy đủ và các command
> không được giao cho U-Boot trong product.
>
> Trạng thái: **draft integration guide**. Các giá trị `PROPOSE/OPEN` ở cuối
> tài liệu phải được chốt trước khi freeze driver.

## 1. U-Boot cần làm gì

U-Boot cần một mailbox client thực hiện đúng năm việc:

1. báo U-Boot đã nhận handoff bằng `REPORT_STAGE_COMPLETE` nếu boot profile yêu
   cầu;
2. tùy chọn đọc `GET_VERSION` và `GET_BOOT_STATE` để kiểm tra capability/state;
3. clean cache cho signed header và image;
4. gọi `VERIFY_IMAGE` cho next stage/kernel/runtime firmware được profile giao;
5. chỉ handoff hoặc release core sau response pass; mọi lỗi đều fail closed.

Trong demo `demo_csu/SPEC.md`, mục tiêu chính là kiểm chứng đường giao tiếp
U-Boot -> custom mailbox RTL -> CSU stub, không phải chứng minh thuật toán chữ
ký production. Vì vậy driver vẫn phải xử lý protocol nghiêm ngặt dù CSU stub có
thể trả kết quả mô phỏng.

## 2. Những input U-Boot phải nhận từ platform

Không hard-code hoặc tự suy đoán các giá trị sau:

| Input | U-Boot dùng để làm gì |
|---|---|
| `APP_ROT_BASE` | Tính base boot mailbox: `APP_ROT_BASE + 0 * 0x1000`. |
| Boot profile ID và U-Boot step | Biết U-Boot phải report step nào và verify image nào tiếp theo. |
| Allowed image/header addresses | Validate trước khi clean cache và submit. |
| Timeout chính thức | Chờ command và verify lâu hơn worst-case RoT nhưng vẫn hữu hạn. |
| Interrupt route, nếu dùng | Set `IRQ_EN`, đăng ký handler và clear interrupt đúng cách. |
| Next-stage handoff policy | U-Boot tự jump hay yêu cầu RoT release một core khác. |

Precondition từ BootROM/platform:

- boot mailbox `n=0` đã được cấu hình, enable và lock;
- chỉ cần access 32-bit single-beat;
- RoT-FW đã sẵn sàng;
- U-Boot có quyền MMIO và truy cập buffer image tương ứng.

U-Boot không cấu hình lại `BUF_CFG`, `CHAN_EN` hoặc `CFG_LOCK` trong normal
flow.

## 3. Register U-Boot sử dụng

```c
#define ROT_MBX_BASE(app_rot_base) ((app_rot_base) + 0x0000u)

#define ROT_MBX_CMD       0x00u
#define ROT_MBX_PARAM     0x04u
#define ROT_MBX_ADDR1_LO  0x08u
#define ROT_MBX_ADDR1_HI  0x0cu
#define ROT_MBX_ADDR2_LO  0x10u
#define ROT_MBX_ADDR2_HI  0x14u
#define ROT_MBX_CTRL      0x18u
#define ROT_MBX_STATUS    0x1cu
#define ROT_MBX_RDATA     0x24u
```

`WDATA` ở offset `0x20` không dùng cho Boot Service.

### 3.1 Bit U-Boot cần biết

```c
/* CMD */
#define ROT_PROTO_VER             1u
#define ROT_CMD_PROTO_SHIFT       16u
#define ROT_CMD_IRQ_EN            (1u << 31)

/* CTRL */
#define ROT_CTRL_ABORT            (1u << 0)
#define ROT_CTRL_RSP_ACK          (1u << 1)

/* STATUS */
#define ROT_ST_BUSY               (1u << 0)
#define ROT_ST_RSP_READY          (1u << 1)
#define ROT_ST_ERROR              (1u << 2)
#define ROT_ST_ABORT_PEND         (1u << 3)
#define ROT_ST_WR_REJECT          (1u << 4)
#define ROT_ST_ERR_CAT(v)         (((v) >> 8) & 0xfu)
#define ROT_ST_RSP_LEN(v)         ((v) >> 16) /* bytes */
```

Mọi bit reserved trong `CMD`, `PARAM` và các address không dùng phải bằng 0.

## 4. Quy trình submit bắt buộc

```text
1. Poll STATUS.BUSY == 0, có timeout
2. Ghi PARAM
3. Ghi ADDR1_LO, ADDR1_HI
4. Ghi ADDR2_LO, ADDR2_HI
5. Memory write barrier
6. Ghi CMD sau cùng
7. Poll STATUS.RSP_READY == 1, có timeout
8. Đọc STATUS đúng một snapshot
9. Validate RSP_LEN
10. Đọc RSP_LEN / 4 word từ RDATA
11. Kiểm tra ERROR + ERR_CAT + info word 0
12. Ghi CTRL.RSP_ACK kể cả khi response lỗi
```

Không được:

- ghi request register sau khi đã ghi `CMD`;
- dùng burst access;
- đọc `RDATA` trước `RSP_READY`;
- dùng `RSP_LEN != 0` làm completion signal;
- gửi command mới trước khi kênh về `BUSY=0`;
- quên `RSP_ACK` khi response báo lỗi.

### 4.1 Pseudocode fail-closed

```c
int rot_submit(u16 opcode, u32 param, u64 addr1, u64 addr2,
               u32 *rsp, size_t rsp_capacity_words,
               size_t *rsp_words, ulong timeout_ms)
{
    if (wait_busy_clear(timeout_ms))
        return -ETIMEDOUT;

    writel(param,              mbx + ROT_MBX_PARAM);
    writel(lower_32_bits(addr1), mbx + ROT_MBX_ADDR1_LO);
    writel(upper_32_bits(addr1), mbx + ROT_MBX_ADDR1_HI);
    writel(lower_32_bits(addr2), mbx + ROT_MBX_ADDR2_LO);
    writel(upper_32_bits(addr2), mbx + ROT_MBX_ADDR2_HI);
    mb();

    writel(opcode | (ROT_PROTO_VER << ROT_CMD_PROTO_SHIFT),
           mbx + ROT_MBX_CMD);

    if (wait_rsp_ready(timeout_ms)) {
        writel(ROT_CTRL_ABORT, mbx + ROT_MBX_CTRL);
        if (wait_busy_clear(timeout_ms))
            return -EIO;
        return -ETIMEDOUT;
    }

    u32 st = readl(mbx + ROT_MBX_STATUS);
    size_t bytes = ROT_ST_RSP_LEN(st);
    int rc = 0;

    if (bytes < 4 || (bytes & 3) || bytes / 4 > rsp_capacity_words) {
        rc = -EMSGSIZE;
    } else {
        for (size_t i = 0; i < bytes / 4; ++i)
            rsp[i] = readl(mbx + ROT_MBX_RDATA);
        *rsp_words = bytes / 4;

        if ((st & ROT_ST_ERROR) || ROT_ST_ERR_CAT(st) != 0 || rsp[0] != 0)
            rc = -EACCES;
        if (st & ROT_ST_WR_REJECT)
            rc = -EPROTO;
    }

    writel(ROT_CTRL_RSP_ACK, mbx + ROT_MBX_CTRL);
    return rc;
}
```

Đây là skeleton, không phải patch U-Boot hoàn chỉnh. Các helper timeout, barrier,
cache và error mapping phải dùng API đúng của checkout U-Boot mục tiêu.

## 5. Command U-Boot dùng trực tiếp

### 5.1 `REPORT_STAGE_COMPLETE` (`0x0105`)

Theo draft, đây phải là transaction mailbox đầu tiên của stage mới.

```text
PARAM[7:0] = step của U-Boot trong boot profile
ADDR1      = 0
ADDR2      = 0
RSP_LEN    = 4
```

U-Boot phải dừng boot nếu command này bắt buộc theo profile nhưng thất bại. Sau
khi pass, RoT có thể mở khóa vùng “until handoff” của stage trước.

Hệ quả: U-Boot không được gọi `GET_VERSION` hoặc `GET_BOOT_STATE` trước
`REPORT_STAGE_COMPLETE` nếu rule “transaction đầu tiên” được giữ trong ABI
chính thức.

### 5.2 `GET_VERSION` (`0x0501`)

```text
PARAM = ADDR1 = ADDR2 = 0
RSP_LEN = 20 bytes = 5 words
word 0: info
word 1: RoT-FW version
word 2: protocol version
word 3..4: capabilities u64, little-endian
```

U-Boot nên kiểm tra protocol và capability trước khi dùng feature tùy chọn.
Các capability theo draft:

| Bit | Ý nghĩa |
|---:|---|
| 0 | `VERIFY_IMAGE` |
| 1 | `STREAM_*` |
| 2 | Anti-rollback đang áp dụng |
| 3 | `CORE_RELEASE` |
| 4 | FIT bundle |

### 5.3 `GET_BOOT_STATE` (`0x0102`)

```text
PARAM = ADDR1 = ADDR2 = 0
RSP_LEN = 20 bytes = 5 words
word 0: info
word 1: boot state
word 2: profile ID
word 3: next step
word 4: lifecycle
```

Không bắt buộc trong happy path nếu profile đã cố định, nhưng rất hữu ích để:

- xác minh U-Boot đang chạy trong profile mong đợi;
- log state trước `VERIFY_IMAGE`;
- phân biệt lỗi sai state với lỗi chữ ký.

### 5.4 `VERIFY_IMAGE` (`0x0101`)

```text
PARAM[0]    START
PARAM[15:8] core_id
ADDR1       physical address của header + signature
ADDR2       0
RSP_LEN     4 bytes
```

Quy tắc U-Boot:

1. Header/signature phải liền nhau và `ADDR1` align 8.
2. Payload đã được nạp tại `load_address` trong signed header.
3. Clean cache header/signature và toàn payload, rồi barrier.
4. Với U-Boot tự jump trên core hiện tại: dùng `START=0`, `core_id=0xFF`.
5. Với U-Boot yêu cầu RoT release core khác: chỉ dùng `START=1` khi platform
   giao trách nhiệm này và cung cấp `core_id` hợp lệ.
6. Chỉ `STATUS` sạch và info 0 mới là pass.
7. Không fallback sang image chưa xác thực.

Response không trả load/entry metadata; U-Boot phải có handoff address từ boot
contract đã được review. Không dùng field chưa xác thực từ nguồn ngoài để chọn
địa chỉ jump.

### 5.5 `CORE_HOLD`/`CORE_RELEASE`: chỉ khi U-Boot quản lý core khác

Normal boot của chính core U-Boot không cần hai command này. Chỉ implement nếu
product giao U-Boot quản lý accelerator/secondary core.

- Reboot không update: `CORE_HOLD(RUNTIME_FWUPD=0)` rồi `CORE_RELEASE`.
- Update firmware: hold với `RUNTIME_FWUPD=1`, nạp firmware, clean cache,
  `VERIFY_IMAGE`, rồi release.
- Không gọi hold lên core đang thực thi U-Boot.

### 5.6 `STREAM_*`: bỏ khỏi U-Boot nếu product không giao

Chỉ cần nếu U-Boot chịu trách nhiệm xác thực bitstream/object theo chunk. Nếu
không có requirement này, không đưa `STREAM_*` vào driver boot path.

## 6. U-Boot flow theo boot profile

### 6.1 Profile 1 trong tài liệu nguồn

```mermaid
sequenceDiagram
    participant F as FSBL
    participant U as U-Boot
    participant R as RoT
    participant O as OpenSBI

    F->>R: VERIFY_IMAGE(U-Boot)
    R-->>F: PASS
    F->>U: handoff
    U->>R: REPORT_STAGE_COMPLETE(step=2), first transaction
    R-->>U: PASS
    U->>R: VERIFY_IMAGE(OpenSBI, START=0)
    R-->>U: PASS
    U->>O: jump only after PASS
```

Profile này yêu cầu U-Boot chạy trước OpenSBI. Nếu platform thực tế là
OpenSBI -> U-Boot thì không dùng profile này nguyên trạng; cần profile khác đã
được RoT team chốt.

### 6.2 Profile 2 trong tài liệu nguồn

```mermaid
sequenceDiagram
    participant F as FSBL
    participant R as RoT
    participant B as FIT bundle
    participant U as U-Boot
    participant K as Kernel

    F->>R: VERIFY_IMAGE(FIT bundle)
    R-->>F: PASS
    F->>B: handoff
    B->>R: REPORT_STAGE_COMPLETE(step=2)
    U->>R: VERIFY_IMAGE(Kernel / next signed object)
    R-->>U: PASS
    U->>K: boot only after PASS
```

Ai trong bundle được report step 2 vẫn là open issue. Không hard-code U-Boot
halt khi report trùng cho đến khi rule ownership/idempotency được chốt.

## 7. Cache, ordering và buffer lifetime

U-Boot phải đảm bảo:

- dùng physical address mà RoT DMA nhìn thấy;
- clean cache đúng range của header/signature và payload;
- barrier trước `CMD`;
- không sửa hoặc tái sử dụng buffer khi request còn busy;
- sau timeout, không tái sử dụng buffer cho đến khi abort được xác nhận bằng
  `BUSY=0` hoặc platform reset/recovery đã hoàn tất.

Nếu RoT lock vùng payload sau pass, U-Boot không được relocate, patch DTB hoặc
ghi đè vùng đó trái với lock policy. Đặc biệt cần chốt riêng DTB vì U-Boot
thường sửa DTB trước Linux handoff.

## 8. Error policy trong U-Boot

### 8.1 Giá trị nào được boot tiếp

Chỉ boot tiếp khi:

```text
RSP_READY = 1
ERROR = 0
ERR_CAT = NONE
RSP_LEN đúng với command
RDATA word 0 = 0
WR_REJECT = 0
```

Mọi trường hợp khác đều không handoff và không release core.

### 8.2 Log tối thiểu

Không in dữ liệu bí mật. Log nên có:

- opcode;
- raw `STATUS`;
- `ERR_CAT`;
- info word 0;
- response length;
- timeout/abort result;
- profile ID, boot state và next step nếu đã đọc được.

### 8.3 Timeout

- Timeout phía U-Boot không phải RoT error code.
- Sau timeout, ghi `ABORT` rồi chờ `BUSY=0`.
- Không retry hoặc fallback tự động khi kết quả verify không xác định.
- Nếu abort không hoàn tất, dừng boot hoặc dùng platform reset/recovery đã được
  kiến trúc phê duyệt.

## 9. Những phần không cần đưa vào U-Boot driver

- code BootROM cấu hình `BUF_CFG`, `CHAN_EN`, `CFG_LOCK`;
- triển khai hash/signature hoặc đọc OTP key;
- policy nội bộ xác định trust anchor/lifecycle;
- core table đầy đủ nếu U-Boot không quản lý core khác;
- `STREAM_*` nếu U-Boot không xử lý bitstream;
- chi tiết Ibex firmware;
- giả lập rằng host build hoặc CSU stub pass là bằng chứng boot trên board.

## 10. Các quyết định phải chốt trước khi code freeze

| ID | Câu hỏi cần RoT/SoC trả lời | Ảnh hưởng U-Boot |
|---|---|---|
| U-01 | `APP_ROT_BASE` chính thức là gì? | Không thể map mailbox nếu thiếu. |
| U-02 | Boot profile và step của U-Boot là gì? | Quyết định command đầu tiên và next image. |
| U-03 | U-Boot chạy trước hay sau OpenSBI? | Profile 1 hiện giả định U-Boot trước OpenSBI. |
| U-04 | `VERIFY_IMAGE` response 4 hay 32 byte? | Quyết định buffer/parser ABI. |
| U-05 | Timeout worst-case của từng command? | Quyết định polling/abort timer. |
| U-06 | Abort có response không, xử lý race thế nào? | Tránh mailbox kẹt và stale response. |
| U-07 | Interrupt line và clear semantics? | Nếu chưa chốt, U-Boot chỉ dùng polling. |
| U-08 | Bảng error/category đã frozen chưa? | Quyết định enum/log/retry policy. |
| U-09 | Ai report step khi FIT có OpenSBI và U-Boot? | Tránh report trùng rồi halt. |
| U-10 | DTB/kernel bị lock hay chỉ measure? | Tránh U-Boot sửa vùng đã bị write-protect. |
| U-11 | Kết thúc profile/`OS_RUNNING` khi kernel không gọi mailbox? | Tránh boot watchdog timeout. |

## 11. Test checklist cho U-Boot

### 11.1 Register protocol

- [ ] Chỉ phát sinh access 32-bit single-beat.
- [ ] `CMD` luôn là register request được ghi cuối cùng.
- [ ] Address 64-bit không bị truncate; `_LO` và `_HI` đều được ghi.
- [ ] Register/address không dùng được zero hóa.
- [ ] Không ghi request register khi `BUSY=1`.
- [ ] Response luôn được ACK, kể cả response lỗi.

### 11.2 Response/error

- [ ] Reject response length `<4`, không chia hết cho 4 hoặc vượt buffer.
- [ ] Reject `ERROR=1`, `ERR_CAT!=NONE`, info khác 0 hoặc `WR_REJECT=1`.
- [ ] Test invalid protocol/opcode/reserved/address/alignment.
- [ ] Test timeout, abort hoàn tất và abort không hoàn tất.
- [ ] Test response đến đồng thời với abort theo rule cuối cùng được chốt.

### 11.3 Cache và boot handoff

- [ ] RoT thấy đúng bytes sau U-Boot cache clean.
- [ ] Payload không bị sửa/tái sử dụng trong lúc busy.
- [ ] Verify fail không jump, không release core, không fallback unsigned.
- [ ] Verify pass mới handoff đúng địa chỉ đã được boot contract chốt.
- [ ] `REPORT_STAGE_COMPLETE` được gọi đúng step và đúng thứ tự.

## 12. Ranh giới bằng chứng

Tài liệu này là hướng dẫn tích hợp từ đặc tả draft. Nó chưa chứng minh U-Boot
driver, mailbox RTL hoặc CSU stub đã build/chạy. Success cần được tách rõ:

1. static review của ABI và code;
2. host/unit test của parser/state machine;
3. RTL simulation giữa Rocket mailbox và Ibex stub;
4. board test với cache/DMA/MMIO thật;
5. reset/autonomous boot và negative test fail-closed.
