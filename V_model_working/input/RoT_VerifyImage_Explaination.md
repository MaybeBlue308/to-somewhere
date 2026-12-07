#  Sơ đồ luồng hoạt động của RoT trong quá trình verify image

---

## Mục lục

1. [Bức tranh tổng thể](#1-bức-tranh-tổng-thể)
2. [Cấu trúc một image](#2-cấu-trúc-một-image)
3. [Năm nguyên tắc](#3-năm-nguyên-tắc)
4. [Với NPU/LPU/DSP/RPU](#4-với-npulpudsprpu)
5. [Khi RoT từ chối](#5-khi-rot-từ-chối)
6. [Câu hỏi thường gặp](#6-câu-hỏi-thường-gặp)

---

## 1. Bức tranh tổng thể

```
        Phía SoC (APU/RPU/NPU/LPU/DSP)
   ┌──────────────────────────────────────────────────────────────────┐
   │                                                                  │
   │   [1] nạp image vào DRAM/OCM       [6] PASS → chạy firmware      │
   │          │                                   ▲                   │
   │          ▼                                   │                   │
   │   ┌──────────────┐                           │                   │
   │   │  DRAM / OCM  │◄─── [4] RoT khóa vùng     │                   │
   │   └──────────────┘     nhớ, kiểm tra chữ ký  │                   │
   │          │                                   │ [5] trả kết quả   │
   │       [2] nhờ RoT kiểm tra                   │  + release core   │
   └──────────┼───────────────────────────────────┼───────────────────┘
              ▼                                   │
        ┌─────┴───────────────────────────────────┴─────┐
        │ RoT mailbox                                   │
        ├───────────────────────────────────────────────┤
        │ [3] RoT: đọc public key, rollback counter     │
        │     trong efuse, kiểm tra độ hợp lệ của       │
        │     image                                     │
        └───────────────────────────────────────────────┘
```

Khi bật nguồn, mọi core phía SoC đều bị giữ reset. RoT tự kiểm tra và nạp phần mềm đầu tiên là FSBL, rồi nhả reset cho APU. FSBL chịu trách nhiệm nạp các bootloader tiếp theo cho đến Linux.

Sau đó, khi muốn khởi động một core khác trong hệ thống, Linux nạp image của core đó vào OCM, rồi dùng Boot Service của RoT để kiểm tra image. RoT chỉ thả reset cho core khi kiểm tra thành công.

RoT hoàn toàn tách biệt với SoC. Public key, bộ đếm chống rollback, thứ tự boot và quyền thả reset đều nằm trong quyền kiểm soát của RoT.

---

## 2. Cấu trúc một image

### 2.1 Bốn phần của image

Một image đã ký gồm bốn phần, nối tiếp nhau theo thứ tự:

```
┌────────────────────┐ ◄── đầu file image
│ Header             │  64 byte: mô tả image (mục 2.2)
├────────────────────┤
│ Public key         │  chỉ có khi khóa được đính kèm; độ dài theo thuật toán
├────────────────────┤
│ Signature          │  chữ ký trên header + public key + hash(payload)
├────────────────────┤
│ Payload            │  code / firmware thật sự sẽ chạy
└────────────────────┘
```

- **Header** cho RoT biết image là gì, nằm ở đâu, chạy từ đâu, phiên bản bao nhiêu và được ký bằng khóa nào.
- **Public key** là tùy chọn:
  - *Không đính kèm*: RoT lấy public key từ efuse.
  - *Đính kèm*: khóa nằm ngay sau header, còn efuse chỉ giữ hash của khóa. RoT hash khóa đính kèm rồi so với hash trong efuse.
- **Signature** phủ cả header, nên không ai sửa được địa chỉ, loại image hay phiên bản mà chữ ký vẫn đúng.
- **Payload** là phần sẽ chạy trên core.

Ký theo công thức:

```
signature = Sign( header ‖ public key (nếu đính kèm) ‖ hash(payload) )
```

**Payload có thể nằm riêng tại `load_address`, không cần phải nằm sát với header trong OCM.** Bạn chép payload tới đúng địa chỉ ghi trong header, và đưa cho RoT địa chỉ của phần header + public key + signature. RoT tự tìm payload tại `load_address` và kiểm tra ngay tại đó, tức là đúng những byte sẽ chạy.

```
Địa chỉ đưa cho RoT ─►  Header │ Public key │ Signature

load_address        ─►  Payload
```

**ROT ĐÃ RELEASE TOOL TẠO RA IMAGE HỢP LỆ TỪ PAYLOAD NÊN CÁC TEAM KHÁC KHÔNG CẦN TẠO IMAGE BẰNG TAY**

Xem (`tools/sign_image.py`) của software RoT đã commit trên sandbox.

### 2.2 Các trường trong header

Header dài 64 byte (`0x40`), mọi trường đều là little-endian.

| Offset | Trường | Ý nghĩa |
|---|---|---|
| `0x00` | `magic` | Dấu nhận dạng image của dự án |
| `0x04` | `manifest_version` | Phiên bản định dạng header |
| `0x06` | `header_size` | Luôn là `0x40` |
| `0x08` | `image_size` | Kích thước payload (byte) |
| `0x0C` | `image_crc32` | CRC của payload, chỉ để tham khảo; RoT không dùng |
| `0x10` | `load_address` | Nơi payload phải nằm khi RoT kiểm tra |
| `0x18` | `entry_address` | Điểm bắt đầu chạy, phải nằm trong payload |
| `0x20` | `flags` | Chưa dùng, bằng 0 |
| `0x24` | `monotonic_version` | Phiên bản chống rollback; không được nhỏ hơn bộ đếm trong efuse |
| `0x28` | `platform_id` | Image dành cho nền tảng nào |
| `0x2C` | `image_type` | Loại image (FSBL, U-Boot, OpenSBI, NPU_FW…); RoT so với bước boot đang chờ |
| `0x2E` | reserved | Bằng 0 |
| `0x30` | `header_crc32` | CRC của 48 byte đầu header, để phát hiện header hỏng trước khi kiểm chữ ký |
| `0x34` | `signature_algorithm` | Thuật toán ký (hiện tại: Ed25519) |
| `0x36` | `key_slot` | Slot khóa trong efuse dùng để kiểm tra |
| `0x38` | `attach_public_key` | 0: khóa trong efuse; khác 0: khóa đính kèm sau header |
| `0x39` | `key_digest_alg` | Thuật toán hash khóa đính kèm (0 nếu không đính kèm) |
| `0x3A` | `public_key_size` | Độ dài khóa đính kèm (0 nếu không đính kèm) |
| `0x3C` | reserved | Bằng 0 |

Các trường RoT dựa vào để ra quyết định:

- **`image_type`** quyết định image có đúng bước boot không, và có hợp với core không.
- **`load_address`, `image_size`, `entry_address`** quyết định vùng nhớ nào bị khóa và core bắt đầu chạy ở đâu.
- **`monotonic_version`** chặn các image cũ đã bị thu hồi.
- **`key_slot`, `attach_public_key`** chọn khóa dùng để kiểm chữ ký.

Quy định chi tiết của từng trường, và mã lỗi khi trường sai: [HDSD_RoT_BootService.md](HDSD_RoT_BootService.md) mục 3.4.

---

## 3. Năm nguyên tắc

**Linux nạp firmware, RoT kiểm.**
RoT không nạp U-Boot, OpenSBI, Linux kernel hay driver vào bộ nhớ. Với firmware của các core khác, Linux đặt image vào đúng chỗ, rồi RoT kiểm tra đúng những byte đó. Chỉ FSBL và firmware BMU là do RoT tự lấy từ flash riêng và nạp vào OCM / BMU RAM.

**Chưa qua kiểm tra thì không chạy.**
Nếu RoT trả về lỗi, dù là lỗi gì, thì không được chạy firmware đó, và cũng không được chuyển sang một firmware dự phòng khác. Đây gọi là *fail-closed*. Dựa vào mã lỗi RoT trả về, bạn biết được nguyên nhân firmware bị từ chối (thường gặp nhất là sai header hoặc sai chữ ký).

**Thứ tự boot do RoT quy định.**
RoT giữ một *boot profile*, ví dụ FSBL → U-Boot → OpenSBI → kernel. Bạn không cần khai báo mình là ai, nhưng loại image ghi trong header đã ký phải đúng là bước RoT đang chờ. Gửi sai thứ tự thì bị từ chối. RoT theo dõi tiến trình bằng *boot state*, chỉ đi tiến, không lùi. Mỗi bước chỉ PASS được một lần trong một chu kỳ boot.

**Đã kiểm thì bị khóa.**
Từ lúc RoT bắt đầu kiểm tra, vùng nhớ chứa firmware bị khóa ghi, để không ai tráo được firmware giữa lúc kiểm tra và lúc chạy.

**RoT không biết bạn là ai.**
RoT chỉ thấy yêu cầu nào đến, qua kênh nào, ở thời điểm nào. Mọi quyết định dựa vào boot state và nội dung đã ký, không dựa vào lời khai của bên gọi.

---

## 4. Với NPU/LPU/DSP

Chỉ RoT có quyền thả reset cho một core và ghi địa chỉ reset vector của core đó. Vì vậy không core nào chạy được code mà RoT chưa kiểm tra.

Có ba tình huống:

**Khởi động một core lần đầu.** Gửi `VERIFY_IMAGE` cho firmware của core đó, kèm cờ `START`. Nếu firmware PASS, RoT nhả reset cho core.
- Cờ `START` là yêu cầu, không phải quyền. RoT vẫn kiểm tra core có trong danh sách không, loại firmware có hợp với core không, và có được phép chạy ở giai đoạn hiện tại không (ví dụ DSP không bao giờ khởi động trước RPU/APU).
- Địa chỉ bắt đầu luôn lấy từ cấu hình của RoT, không bao giờ lấy từ request.
- Nếu firmware hợp lệ nhưng core không khởi động được (lỗi phần cứng), RoT báo rõ là firmware đã được xác thực nhưng core không chạy được.

**Khởi động lại core với firmware cũ.** Gọi về Linux (core APU), linux sẽ gửi request `CORE_HOLD` rồi `CORE_RELEASE` (xem HDSD)đến RoT. Trong toàn bộ quá trình, firmware vẫn bị khóa và vẫn được coi là đã xác thực, nên không cần kiểm tra lại.
- Chỉ dùng được với core được đánh dấu *holdable*. Boot core (như APU/RPU), tùy theo hệ thống định nghĩa, có thể sẽ không được phép khởi động lại với firmware cũ.
- Ngay khi nhận được request, RoT sẽ đưa core về reset ngay lập tức, không chờ. Phần mềm điều khiển core phải kết thúc các hoạt động giao dịch bus đang dang dở (bởi lệnh fence) để tránh trường hợp core bị treo hoặc mất dữ liệu.

**Cập nhật firmware accelerator lúc runtime.**
1. Nạp firmware mới vào OCM, flush cache.
2. Gửi request `CORE_HOLD` với cờ cập nhật firmware đến RoT. RoT mở khóa vùng firmware cũ, core trở về trạng thái chưa xác thực firmware.
3. Gửi request `VERIFY_IMAGE` kèm cờ `START`.
   - PASS: core chạy firmware mới.
   - FAIL: core tiếp tục bị giữ reset.

Cách này chỉ dành cho firmware accelerator (NPU/LPU/DSP), boot core như APU/RPU có thể sẽ cần thảo luận thêm về cơ chế update firmware runtime.

---

## 5. Khi RoT từ chối

Mỗi kết quả lỗi gồm một **nhóm lỗi**, để biết hướng xử lý, và một **mã chi tiết**, để chẩn đoán (HDSD mục 7). Các nhóm lỗi chia làm ba loại theo nguyên nhân:

| Loại | Nhóm lỗi | Ý nghĩa | Làm gì |
|---|---|---|---|
| **Firmware có vấn đề** | `MANIFEST` · `SIGNATURE` · `ROLLBACK` | Header sai định dạng, chữ ký hoặc khóa ký sai, phiên bản cũ đã bị thu hồi | Build và ký lại firmware đúng cách, đúng khóa, đúng phiên bản |
| **Cách gọi có vấn đề** | `RANGE` · `STATE` · `DENIED` · `REQUEST` · `UNSUPPORTED` · `LIFECYCLE` | Sai địa chỉ, sai thứ tự bước, không được phép, sai giao thức, tính năng không có, chip không cho phép | Hỏi `GET_BOOT_STATE` / `GET_VERSION`, đối chiếu với boot profile và bố cục bộ nhớ |
| **Phía RoT có vấn đề** | `WORK_BOUND` · `INTERNAL` · `CORE_START` | Quá thời gian, lỗi nội bộ, core không khởi động được | Báo team RoT hoặc integration |

Dù là loại nào, cũng **dừng lại, không chạy firmware đó**. Có thử lại hay không là quyết định của sản phẩm, nhưng mọi lần thử đều phải đi qua RoT.

Mã lỗi cố tình chỉ ở mức thô, không nói chính xác chữ ký sai ở đâu hay địa chỉ thuộc vùng nào, vì thông tin chi tiết giúp kẻ tấn công dò hệ thống. Bản RoT-FW development có log chi tiết hơn.

---

## 6. Câu hỏi thường gặp

**Giao tiếp với RoT như thế nào (thanh ghi, lệnh, mã lỗi)?**
Xem [HDSD_RoT_BootService.md](HDSD_RoT_BootService.md).

**Kiểm tra thất bại, có thử lại được không?**
Được. Boot state không đổi và RoT đã mở khóa. Nạp lại rồi gọi lại `VERIFY_IMAGE`.

**Đã PASS, gọi lại được không?**
Không, với các bước boot: mỗi bước chỉ PASS một lần trong một chu kỳ boot. Firmware accelerator thì được (mục 4).

**Không biết RoT đang chờ bước nào?**
Gọi `GET_BOOT_STATE`. Lệnh này hợp lệ ở mọi thời điểm, gọi bao nhiêu lần cũng được.

**Ghi vào vùng nhớ của mình bị lỗi bus?**
Vùng đó đang bị khóa, vì RoT đang kiểm tra nó, hoặc vì firmware đã PASS và bị khóa theo chính sách của loại image (HDSD Phụ lục A.3).

**RoT báo PASS nhưng core chạy code khác?**
Gần như chắc chắn là cache chưa được flush trước khi gọi.

**Interrupt hay polling?**
Cả hai đều được. Dấu hiệu hoàn tất luôn là `RSP_READY`. Khác biệt giữa hai cách: xem [HDSD_RoT_BootService.md](HDSD_RoT_BootService.md) mục 4.4.

**Giai đoạn development có sign image không?**
Để thuận tiện cho việc phát triển các firmware khác, RoT ở giai đoạn firmware DEV: khi chữ ký sai, khóa ký sai hoặc phiên bản cũ, RoT báo lỗi qua UART rồi vẫn cho firmware chạy. Bản PRODUCTION không còn ngoại lệ này.

Lưu ý: image vẫn phải có header và vùng chữ ký đúng định dạng, vì bản DEV chỉ bỏ qua *kết quả* kiểm tra chữ ký, khóa và phiên bản, mọi kiểm tra khác vẫn áp dụng. Nên ký bằng khóa development ngay từ đầu, để khi sang production chỉ cần đổi khóa.
