# Document List for U-Boot Design and Verification

| Specification | Mô tả |
|---|---|
| SW_User_Requirement | Đặc tả các nhu cầu, chức năng và tiêu chí chấp nhận U-Boot từ góc nhìn người sử dụng |
| SW_System_Requirement | Đặc tả các yêu cầu kỹ thuật có thể kiểm chứng mà phần mềm U-Boot phải đáp ứng |
| SW_Software_Spec | Đặc tả phần mềm, phân rã module, luồng xử lý và các giao tiếp của U-Boot |
| SW_Software_Detail_Design | Mô tả chi tiết thiết kế từng module, thuật toán, interface, dữ liệu, thanh ghi và cấu hình triển khai |

| Verification | Mô tả |
|---|---|
| SW_Unit_Test | Kiểm thử từng hàm, API hoặc module độc lập nhằm xác nhận logic xử lý, dữ liệu đầu vào/đầu ra và các trường hợp lỗi. Dựa trên SW_Detail_Design. |
| SW_Integration_Test | Kiểm thử khả năng giao tiếp và phối hợp giữa các module, driver và thành phần liên quan, đảm bảo interface và luồng xử lý hoạt động chính xác. Dựa trên SW_Software_Design. |
| SW_System_Test | Kiểm thử U-Boot hoàn chỉnh, bao gồm bootflow, boot source, xác thực image, xử lý lỗi và Linux handoff. Dựa trên SW_System_Requirement. |
| SW_Acceptance_Test | Kiểm thử các kịch bản vận hành thực tế nhằm xác nhận U-Boot đáp ứng nhu cầu sử dụng và đủ điều kiện nghiệm thu, bàn giao. Dựa trên SW_User_Requirement. |

| Specification | Test |
|---|---|
| SW_User_Requirement | SW_Acceptance_Test |
| SW_System_Requirement | SW_System_Test |
| SW_Software_Spec | SW_Integration_Test |
| SW_Software_Detail_Design | SW_Unit_Test |

## Source baseline dùng để lập tài liệu

Bộ tài liệu phải được đối chiếu với working tree U-Boot tại:

`/workspaces-ssd/khoand30/working/u-boot_working`

Các file triển khai chính của profile hiện hành:

- `configs/viettel_sovra_rocket_deconfig`
- `board/viettel/viettel_sovra_rocket/viettel_sovra_rocket.env`
- `board/viettel/viettel_sovra_rocket/viettel_sovra_rocket.c`
- `arch/riscv/dts/viettel-sovra-rocket.dts`
- `common/autoboot.c`
- `env/sf.c`
- `include/configs/viettel_sovra_rocket.h`
- `tools/sovra-sign-fit.py`

## Định nghĩa bảng chi tiết của từng ID

`input/id_table_schema.yaml` là schema chuẩn cho bảng thông tin của **một ID**.
Schema được định nghĩa riêng cho từng tầng UR/SR/SWS/SDD và AT/ST/IT/UT; không
ép một bộ trường chung cho mọi loại tài liệu. Detail của UR gồm `ID, Detail, Loại,
Phát biểu, Ưu tiên`; SR gồm `ID, Detail, Phát biểu, Dẫn xuất từ`;
SWS gồm `ID, Detail, Loại thiết kế, Giao diện cung cấp, Đáp ứng`; SDD gồm
`ID, Detail, Vị trí mã, Khai báo, Tham số, Phát biểu, Giá trị trả về, Ngữ cảnh
gọi, Thuật toán, Hình vẽ (nếu có), Chi tiết hóa`. Các giá trị `TBD` hoặc
`Chưa hoàn thiện` không được tool tự điền bằng suy đoán.

Quy tắc trạng thái:

- Chức năng có trong source/config được mô tả là `implemented in baseline` và phải map tới file/symbol cụ thể.
- Chức năng chỉ có requirement nhưng chưa có source implementation phải ghi `TBD` hoặc `BLOCKED`, không mô tả như chức năng đang chạy.
- Đường boot hiện hành là raw PS-QSPI → DDR → `booti`; FIT signing có host helper nhưng boot policy mặc định chưa gọi `bootm`.
- Environment redundant trên external SPI NOR là implementation hiện tại; layout dùng đúng giá trị trong defconfig và vẫn cần evidence trên phần cứng cho erase/readback/power-loss.

# I. SPECIFICATION

## 1. SW_User_Requirement

UR-001: Khi nguồn boot QSPI được lựa chọn và thiết bị được cấp nguồn hoặc reset, hệ thống phải khởi động Linux từ FIT image đã ký lưu trên PS QSPI Flash, chỉ sau khi image đó được xác thực.

UR-002: Khi nguồn boot eMMC được lựa chọn, hệ thống phải khởi động Linux từ boot artifact lưu trên eMMC.

UR-003: Trong quá trình debug, được phép tải file từ TFTP server vào RAM phục vụ chẩn đoán, phát triển và thử nghiệm nhanh hơn.

UR-004: Trong quá trình phát triển, được phép cập nhật firmware lên các vùng lưu trữ được hỗ trợ và xác định được kết quả cập nhật.

UR-005: Người được cấp quyền phải có khả năng đọc, sửa và lưu các biến môi trường theo chính sách vận hành được phê duyệt.

UR-006: Hệ thống phải xác thực và kiểm tra tính toàn vẹn của các thành phần khởi động, và ngăn thực thi thành phần không được phép.

UR-007: Khi đã thử hết các boot source được phép mà không có image khởi động được, hệ thống phải báo từng nguyên nhân và đi vào phương thức recovery đã phê duyệt.

## 2. SW_System_Requirement

### 2.1. Boot Process Requirements

SR-BOOT-001: Khi OpenSBI bàn giao, U-Boot phải nhận boot hart ID trong a0, con trỏ FDT trong a1 và bắt đầu thực thi ở S-mode; thông tin bàn giao không hợp lệ phải được phát hiện trước khi sử dụng.

SR-BOOT-002: Trước khi đọc boot artifact, U-Boot phải khởi tạo console, Environment và các driver thuộc boot profile được chọn; lỗi khởi tạo bắt buộc phải chặn đường boot phụ thuộc vào thành phần đó.

SR-BOOT-003: Trong profile phát triển raw QSPI, U-Boot phải đọc DTB, Linux Image và initramfs từ các vùng PS QSPI đã định nghĩa; lỗi truy cập hoặc metadata không hợp lệ phải chặn handoff. Profile này không phải bootflow sản phẩm.

SR-BOOT-004: Khi hỗ trợ khởi động từ eMMC, U-Boot phải khởi tạo eMMC controller, truy cập đúng partition và đọc các thành phần cần thiết để khởi động Linux.

SR-BOOT-005: Trong chế độ phát triển, U-Boot phải hỗ trợ tải dữ liệu qua Ethernet phục vụ kiểm thử và gỡ lỗi. Chức năng này không được sử dụng làm nguồn khởi động của sản phẩm.

SR-BOOT-006: U-Boot phải kiểm tra địa chỉ, kích thước và giới hạn vùng nhớ của các thành phần khởi động trước khi sử dụng trong DDR, bảo đảm không xảy ra tràn địa chỉ hoặc chồng lấn với các vùng nhớ được bảo vệ.

SR-BOOT-007: Trước khi chuyển quyền điều khiển cho Linux, U-Boot phải chuẩn bị FDT, bootargs và thông tin initramfs, đồng thời truyền boot hart ID và địa chỉ FDT theo quy ước khởi động RISC-V.

SR-BOOT-008: Trong profile sản phẩm, U-Boot phải khởi động Linux từ FIT image bằng bootm sau khi RoT xác thực toàn bộ file FIT; raw Image bằng booti chỉ dùng trong profile phát triển và không là fallback của profile sản phẩm.

### 2.2. Environment Requirements

SR-ENV-001: U-Boot phải chọn boot source/profile chỉ từ tập giá trị được boot policy cho phép; giá trị Environment ngoài tập cho phép không được làm thay đổi policy.

SR-ENV-002: U-Boot phải đọc và chỉ cho phép cập nhật các biến Environment thuộc danh sách và quyền đã định nghĩa; dữ liệu không hợp lệ phải bị từ chối hoặc thay bằng giá trị mặc định đã duyệt.

SR-ENV-003: Khi lưu Environment, U-Boot phải ghi đúng thiết bị SPI NOR, bus/chip-select, offset và cơ chế redundant đã cấu hình; sau reset phải đọc lại được bản Environment hợp lệ.

SR-ENV-004: Trước khi sử dụng, U-Boot phải kiểm tra CRC, trạng thái và miền giá trị của các biến Environment; dữ liệu không hợp lệ phải bị từ chối hoặc thay bằng giá trị mặc định đã duyệt.

SR-ENV-005: U-Boot chỉ được fallback sang profile hoặc artifact khác khi profile hiện tại thất bại và chính sách boot cho phép rõ ràng; không được tự ý đổi source.

SR-ENV-006: Trong profile phát triển có quyền cập nhật, U-Boot phải kiểm loại image, hash, kích thước và vùng đích trước khi erase/write; sau ghi phải đọc lại và so hash. Lỗi giữa chừng không được đánh dấu bản mới là hợp lệ và phải giữ đường recovery được duyệt.

### 2.3. Hardware Interface Requirements

SR-HW-001: Trong chế độ debug, U-Boot phải xuất boot log qua UART để quan sát tiến trình và chỉ nhận lệnh tương tác khi chế độ/quyền debug cho phép.

SR-HW-002: U-Boot phải giao tiếp được với QSPI để đọc boot artifact từ PS QSPI và lưu/đọc được Environment trên SPI NOR bằng đúng bus/chip-select đã cấu hình.

SR-HW-003: U-Boot phải giao tiếp được với eMMC theo controller, Device Tree, partition và driver được cấu hình.

SR-HW-004: U-Boot phải giao tiếp được với I2C và đọc được MAC address từ EEPROM theo bus, địa chỉ slave và offset đã cấu hình.

SR-HW-005: U-Boot S-mode phải giao tiếp Boot Service RoT qua mailbox 32-bit đơn: đợi BUSY=0, ghi PARAM và ADDR1/ADDR2, barrier, ghi CMD cuối với protocol version 1 và IRQ_EN=0; chờ RSP_READY bằng polling, đọc response và luôn RSP_ACK. Mailbox base và quyền PMP là TBD_HW.

### 2.4. Security Requirements

SR-SEC-001: Trong profile secure boot, sau báo stage hợp lệ và trước Linux handoff, U-Boot phải gửi VERIFY_IMAGE (opcode 0x0101) cho image mà profile RoT đang chờ: ADDR1 là địa chỉ header+signature căn 8 byte, ADDR2=0, START=0, core_id=0xFF. RoT lấy load_address, image_size và thuật toán từ header; request không chứa request ID.

SR-SEC-002: U-Boot chỉ cho phép Linux handoff khi cùng giao dịch VERIFY_IMAGE có RSP_READY=1, ERROR=0, ERR_CAT=0, WR_REJECT=0, RSP_LEN đúng hợp đồng và info word=0; sau đó ACK, kênh về IDLE và buffer được boot vẫn là buffer đã xác thực. Response VERIFY_IMAGE chỉ có verdict 4 byte, không trả địa chỉ image; địa chỉ load_address và entry_address lấy từ header đã ký và phải đối chiếu với vùng image U-Boot dùng để handoff.

SR-SEC-003: Mọi response RoT từ chối image hoặc kết quả kiểm chữ ký/rollback thất bại đều chặn booti/bootm và ghi nguyên nhân từ STATUS, ERR_CAT và info; không dùng verdict cũ hoặc tự thử image khác.

SR-SEC-004: Mỗi giao dịch RoT có timeout hữu hạn theo profile (TBD_PRODUCT). Timeout trước CMD không gửi request; timeout sau CMD thực hiện ABORT, xử lý response đến đồng thời và ACK nếu cần; dù kênh hồi phục, giao dịch đó vẫn thất bại và không handoff.

SR-SEC-005: U-Boot từ chối response nếu RSP_READY chưa đặt, ERROR/ERR_CAT/WR_REJECT khác 0, RSP_LEN nhỏ hơn 4/không chia hết 4/vượt buffer/khác độ dài opcode, hoặc info khác 0; ACK response lỗi và không xem RSP_LEN là cờ hoàn tất. ABI không có request ID.

SR-SEC-006: Trước CMD, U-Boot kiểm ADDR1 căn 8 byte, header+key+signature và payload nằm trong DDR cho phép, không overflow/overlap, và đưa đúng dữ liệu ra DDR để RoT DMA đọc. RoT, không phải U-Boot, kiểm header 0x40 byte, CRC header, chữ ký, key và anti-rollback; image_crc32 tại 0x0C chỉ là thông tin.

SR-SEC-007: Trong secure boot flow, U-Boot không được fallback sang image chưa xác thực.

SR-SEC-008: U-Boot là stage báo hoàn tất step chứa nó trong boot profile RoT (step 3 với profile SOVRA): REPORT_STAGE_COMPLETE (opcode 0x0105, PARAM[7:0]=step, ADDR1=ADDR2=0) là giao dịch mailbox đầu tiên của U-Boot sau handoff, trước GET_VERSION, GET_BOOT_STATE và VERIFY_IMAGE. Sai step, báo trùng, lỗi response hoặc timeout đều chặn đường secure boot.

### 2.5. Error Handling Requirements

SR-ERR-001: U-Boot phải phát hiện lỗi khi không thể truy cập boot source được lựa chọn.

SR-ERR-002: U-Boot phải phát hiện lỗi khi không thể tải hoặc phân tích boot image hợp lệ.

SR-ERR-003: U-Boot phải cung cấp thông tin lỗi qua UART console khi có thể.

SR-ERR-004: U-Boot phải ngăn chặn Linux handoff khi điều kiện boot bắt buộc chưa được đáp ứng.

SR-ERR-005: U-Boot phải xử lý timeout của các giao tiếp quan trọng theo chính sách lỗi đã định nghĩa.

SR-ERR-006: Khi mọi boot source thuộc allowlist đã thất bại, U-Boot phải lưu nguyên nhân theo từng nguồn, báo kết quả tổng hợp và chuyển tới recovery đã duyệt; không tự khởi động image chưa xác thực.

## 3. SW_Software_Spec

AD-001: Chuỗi boot được phân tầng từ Reset đến BootROM và FSBL ở M-mode, OpenSBI ở M-mode, U-Boot ở S-mode rồi Linux ở S-mode; RoT là dịch vụ bảo mật bắt buộc của profile sản phẩm, xác thực từng stage theo boot profile, nhưng không phải stage thực thi thay U-Boot.

AD-002: Kiến trúc logic U-Boot được tách thành Boot Policy, Environment Manager, Driver Layer, Image Loader, Security Gate, Error Handler và Linux Handoff với ranh giới trách nhiệm riêng.

AD-003: Boot Policy điều phối trình tự và chọn duy nhất các source/profile được policy cho phép; driver và loader không được tự thay đổi thứ tự hoặc fallback policy.

AD-004: Environment Manager cung cấp cấu hình runtime cho Boot Policy, kiểm tra dữ liệu redundant và giới hạn cập nhật; Environment không phải nguồn có quyền mở rộng security policy.

AD-005: Driver Layer che giấu chi tiết controller và trả lỗi rõ ràng cho lớp gọi; UART, QSPI, eMMC và I2C/EEPROM phục vụ các chức năng phần cứng tương ứng, còn Ethernet chỉ được dùng cho debug load firmware.

AD-006: Image Loader đọc metadata, kiểm tra cấu trúc/range rồi chuẩn bị Kernel, DTB và initramfs; raw loader và FIT loader là hai đường riêng, dùng chung kiểm tra an toàn bộ nhớ.

AD-007: Security Gate chỉ phát hành quyền handoff khi các kiểm tra bắt buộc của profile trả verdict hợp lệ; lỗi, timeout hoặc thiếu verdict đều là fail-closed.

AD-008: RoT Mailbox Client là adapter MMIO 32-bit, polling RSP_READY, acknowledgement và timeout/abort; mỗi response thuộc duy nhất chu kỳ IDLE-BUSY-RSP_READY-ACK-IDLE. Không có request ID trong ABI và U-Boot không dùng WFI/IRQ.

AD-009: Luồng điều khiển đi từ kiểm tra OpenSBI handoff, khởi tạo tối thiểu, chọn profile, tải và kiểm tra artifact, qua Security Gate rồi mới đến Linux Handoff; mọi lỗi bắt buộc rẽ sang Error Handler.

AD-010: DDR được chia thành các vùng không chồng lấn cho U-Boot, Kernel, DTB, initramfs và buffer; Image Loader phải kiểm tra toàn bộ khoảng địa chỉ trước copy hoặc handoff.

AD-011: Boot artifact nằm trên PS QSPI theo layout sản phẩm, còn redundant Environment nằm trên SPI NOR; hai thiết bị và hai layout không được đồng nhất.

AD-012: Error Handler chuẩn hóa lỗi source, format, range và security; retry/fallback chỉ được yêu cầu từ Boot Policy, còn lỗi bảo mật bắt buộc chặn handoff.

AD-013: UART Console là kênh log và chẩn đoán; quyền nhận lệnh và thay đổi Environment phụ thuộc chế độ vận hành, không mặc nhiên mở trong production.

AD-014: Linux Handoff sở hữu bước chuẩn bị FDT/bootargs/initramfs và thanh ghi RISC-V cuối cùng; nó chỉ được gọi sau khi loader và security policy cùng cho phép.

AD-015: Boot mode, thứ tự source, số lần retry và fallback là dữ liệu policy được duyệt; Ethernet debug load không được đưa vào thứ tự boot sản phẩm và image secure boot lỗi không được fallback sang image chưa xác thực.

AD-016: Boot Service Client cung cấp REPORT_STAGE_COMPLETE và VERIFY_IMAGE trên Mailbox Client; step, image_type và quyền báo cáo lấy từ profile RoT-FW đã duyệt. FIT của U-Boot và FIT_META của RoT là hai định dạng/hợp đồng khác nhau.

## 4. SW_Software_Detail_Design

### 4.1. Boot Process Detailed Design

DD-BOOT-001: Startup lưu và kiểm tra a0/a1 từ OpenSBI, thiết lập trạng thái chạy S-mode rồi khởi tạo console, Environment và driver tối thiểu; a1 không hợp lệ phải dừng trước khi dereference FDT.

DD-BOOT-002: Baseline khai báo QSPI là boot target mặc định và menu gồm QSPI, eMMC chưa khả dụng, console; Environment vẫn cho phép đổi bootcmd/boot_targets tại prompt, chưa có hàm kiểm whitelist runtime. Kiểm quyền sửa policy và fallback là mục tiêu còn TBD.

DD-BOOT-003: Nhánh raw QSPI kiểm tra FDT tại 0xc0500000, Image magic tại 0xc0600038 và metadata initramfs từ FDT, sau đó copy về các địa chỉ DDR cấu hình trước khi gọi booti; baseline chưa kiểm overflow, giới hạn DDR hoặc overlap trước copy.

DD-BOOT-004: Nhánh eMMC phải khởi tạo controller, chọn đúng partition và đọc các thành phần cần thiết theo profile; lỗi controller, partition hoặc đọc block phải dừng nhánh và ghi lỗi.

DD-BOOT-005: Chế độ debug network load phải khởi tạo MAC/PHY, nhận cấu hình mạng và nạp firmware đúng artifact; nhánh này không được thay thế boot source sản phẩm và protocol, quyền debug, timeout giữ TBD_TARGET.

DD-BOOT-006: Baseline `boot_qspi` tính kích thước và thực hiện `cp.b` tới `kernel_addr_r`, `fdt_addr_r` và `ramdisk_addr_r` nhưng chưa có routine kiểm overflow, giới hạn DDR hoặc overlap. Các kiểm tra range/overlap là mục tiêu TBD, không được ghi như hành vi đã có.

DD-BOOT-007: Raw-QSPI handoff dùng Kernel tại `kernel_addr_r=0x81000000`, FDT đầu vào tại `fdt_addr_r=0x82000000` và initramfs tại `ramdisk_addr_r=0x84000000`; `a0` phải là hart ID và `a1` phải trỏ FDT cuối cùng theo quy ước RISC-V, có thể khác 0x82000000 nếu `booti` relocate FDT. Baseline `boot_qspi` không tự sửa `/chosen`; nó gọi `booti` với ba địa chỉ sau khi copy và chạy `boot_fail` nếu chuẩn bị hoặc handoff lỗi. Giá trị a0/a1 cuối chỉ được kết luận từ code handoff hoặc log trên target.

DD-BOOT-008: Baseline raw-QSPI kiểm tra Image magic `0x05435352` tại `qspi_kernel_addr + 0x38` (`0xc0600038`), đọc metadata rồi gọi `booti`; FIT `bootm`/verified boot là profile mục tiêu riêng, dùng `CONFIG_FIT_SIGNATURE`, hash/chữ ký và keyed control-DTB, chưa phải đường mặc định của baseline.

### 4.2. Environment Detailed Design

DD-ENV-001: Environment định nghĩa các biến địa chỉ runtime, địa chỉ QSPI và command của profile; biến điều khiển source/fallback phải có kiểu, miền giá trị và quyền cập nhật rõ ràng.

DD-ENV-002: Environment được đọc/ghi theo cơ chế redundant trên SPI NOR với bus, CS và offset đã cấu hình; sau save phải readback được bản hợp lệ và sau reset phải chọn đúng bản.

DD-ENV-003: Mỗi bản Environment được kiểm tra CRC và trạng thái generation/validity; thuật toán chọn bản chỉ dùng dữ liệu hợp lệ và quay về default đã duyệt khi cả hai bản đều hỏng.

DD-ENV-004: Lệnh cập nhật Environment phải áp whitelist, quyền chế độ và validation trước save; biến có khả năng mở rộng boot/security policy phải bị khóa ngoài chế độ phát triển được cấp quyền.

DD-ENV-005: Thiết kế hàm update_firmware(source, destination, expected_hash) kiểm quyền và layout, ghi vào vùng inactive, đọc lại hash, rồi mới đổi trạng thái chọn bản mới; lỗi erase/write/readback giữ bản cũ và ghi mã lỗi. Symbol và layout thực tế TBD.

### 4.3. Driver Detailed Design

DD-DRV-001: Baseline chọn console uart0 tại serial@10020000 bằng Device Tree với binding sifive,uart0; drivers/serial/serial_sifive.c hiện thực setbrg, probe, putc/getc và board hook checkboard() in nhận diện. putc/getc đợi FIFO bằng vòng lặp; một số lỗi đọc clock trong setbrg hiện trả 0, nên yêu cầu báo lỗi init chưa được chứng minh.

DD-DRV-002: QSPI/SPI driver khởi tạo controller và thực hiện read với kiểm tra bus, chip-select, offset, length và mã lỗi; đường boot artifact và Environment phải dùng đúng controller tương ứng.

DD-DRV-003: eMMC driver phải cung cấp init, block read và truy cập partition theo profile; lỗi init hoặc đọc phải trả về lớp gọi và không handoff sai.

DD-DRV-004: Network debug loader phải khởi tạo MAC/PHY và trả trạng thái link/network stack để nạp firmware; không được gọi loader này như boot source sản phẩm.

DD-DRV-005: I2C driver phải khởi tạo bus, truy cập đúng địa chỉ slave/offset EEPROM và trả về MAC address hợp lệ; lỗi bus hoặc dữ liệu phải được báo cho lớp gọi.

### 4.4. Image and Memory Detailed Design

DD-MEM-001: Baseline đặt Kernel tại 0x81000000, FDT tại 0x82000000 và initramfs tại 0x84000000; các địa chỉ cấu hình nằm trong vùng DDR khai báo, nhưng baseline chưa kiểm kích thước, giới hạn khả dụng hoặc overlap lúc chạy. Phép kiểm runtime thuộc DD-MEM-003 và còn TBD.

DD-MEM-002: PS QSPI chứa boot chain/artifact theo layout sản phẩm; external SPI NOR chứa redundant Environment theo cấu hình hiện hành. Hai layout cần được phê duyệt trước mọi thao tác ghi.

DD-MEM-003: Mục tiêu thiết kế là kiểm alignment, size khác 0, overflow, vùng cho phép và overlap trước read/copy/verify/handoff; baseline hiện chưa có hàm kiểm tra riêng và phải giữ trạng thái TBD/NOT RUN.

DD-IMG-001: FIT parser phải kiểm tra FDT header, bounds, node/property bắt buộc và hash/signature theo policy trước khi trả cấu hình cho bootm.

DD-IMG-002: FIT selector mục tiêu chỉ chọn configuration được profile cho phép, ánh xạ đúng kernel/FDT/initramfs và từ chối tham chiếu thiếu hoặc ngoài bounds trước bootm.

### 4.5. Security and RoT Interface Detailed Design

DD-SEC-001: Thiết kế tiền kiểm buffer RoT: header 0x40 byte, optional public key và signature tại ADDR1; payload tại signed load_address. U-Boot kiểm địa chỉ/căn chỉnh/cache, RoT kiểm header/chữ ký/rollback; image_crc32 chỉ mang thông tin.

DD-SEC-002: Thiết kế accessor mailbox RoT: CMD 0x00, PARAM 0x04, ADDR1 0x08/0x0C, ADDR2 0x10/0x14, CTRL 0x18, STATUS 0x1C, RDATA 0x24; truy cập 32-bit đơn; base/PMP TBD_HW.

DD-SEC-003: Thiết kế submit đồng bộ: đợi mailbox rảnh; ghi PARAM, ADDR1/ADDR2, barrier rồi CMD cuối; protocol version 1, IRQ_EN=0; không ghi request khi BUSY.

DD-SEC-004: Thiết kế request VERIFY_IMAGE cho FIT Linux: một RoT manifest image_type KERNEL phủ toàn bộ file FIT gồm Kernel, DTB và initramfs; opcode 0x0101, START bằng 0, core_id bằng 0xFF, ADDR1 trỏ header+signature căn 8 byte đặt ngay trước FIT, ADDR2 bằng 0; RoT hash FIT tại signed load_address.

DD-SEC-005: Thiết kế parser response: chờ RSP_READY; đọc một STATUS snapshot, kiểm RSP_LEN theo opcode và đọc RDATA FIFO; RSP_ACK cả khi lỗi; PASS đòi ERROR/ERR_CAT/WR_REJECT/info đều 0.

DD-SEC-006: Thiết kế completion bằng polling STATUS.RSP_READY; RSP_LEN khác 0 không phải cờ hoàn tất; U-Boot S-mode không dùng WFI/IRQ.

DD-SEC-007: Thiết kế timeout và abort: timeout trước CMD không gửi; timeout sau CMD ghi ABORT, xử lý race response/abort rồi chờ IDLE; buffer không tái dùng khi BUSY; race cần RoT/HW chốt.

DD-SEC-008: Thiết kế clean cache cả header+signature và payload tại signed load_address trước barrier/CMD; phải chứng minh RoT DMA coherent hoặc có flush thật vì flush_dcache_range baseline là weak no-op.

DD-SEC-009: Security Gate chỉ cấp handoff khi report bắt buộc và verify đều PASS, response thuộc cùng chu kỳ mailbox, buffer không đổi và đúng artifact được boot; mặc định DENY.

DD-SEC-010: Lỗi RoT, timeout, response sai hoặc buffer thay đổi đều fail-closed: không chạy image bị từ chối, không fallback sang image dự phòng hay raw booti; thử lại chỉ khi policy sản phẩm cho phép, bằng cách nạp lại cùng image và gửi lại VERIFY_IMAGE qua RoT.

DD-SEC-011: REPORT_STAGE_COMPLETE 0x0105 là giao dịch mailbox đầu tiên của U-Boot sau handoff; PARAM là step của U-Boot trong profile RoT-FW (step 3 với profile SOVRA), ADDR1=ADDR2=0, response 4 byte; sau đó mới GET_VERSION, GET_BOOT_STATE và VERIFY_IMAGE.

### 4.6. Error Handling Detailed Design

DD-ERR-001: Lỗi probe/read của source được chuẩn hóa kèm source, operation và code; Boot Policy quyết định stop/retry/fallback, không để driver tự chọn source khác.

DD-ERR-002: Lỗi magic, parse, size, range, overlap, hash hoặc signature được phát hiện trước handoff và ánh xạ thành nhóm lỗi không hợp lệ tương ứng.

DD-ERR-003: Baseline dùng biến boot_errmsg chứa token lỗi và boot_fail in token ra console rồi trả false; không có error record gồm stage, source, operation, code. Nhánh copy hoặc đọc kích thước lỗi có thể tới boot_fail khi token còn rỗng; chuẩn hóa bản ghi lỗi và bảo đảm mọi nhánh có token là mục tiêu TBD.

DD-ERR-004: Bảng quyết định lỗi quy định rõ stop, retry hữu hạn hoặc fallback theo từng lớp lỗi; mọi lỗi security và điều kiện bắt buộc chưa đạt đều chặn Linux handoff.

DD-ERR-005: Thiết kế recovery_dispatch(cause_by_source, policy): lưu nguyên nhân theo source, thử đúng thứ tự allowlist; hết nguồn thì chuyển recovery được duyệt và không handoff; recovery target và symbol TBD.

---

# II. TEST

## 5. SW_Acceptance_Test

AT-001: Chứng minh Linux khởi động từ FIT image đã ký trên PS QSPI sau cấp nguồn hoặc reset, chỉ sau khi RoT xác thực toàn bộ file FIT; FIT bị sửa không được handoff.

AT-002: Chứng minh Linux khởi động từ đúng artifact trên eMMC khi chọn nguồn eMMC; nếu driver hoặc layout chưa có thì ghi BLOCKED.

AT-003: Chứng minh người phát triển tải file từ TFTP vào RAM và đọc lại đúng hash, nhưng không thêm TFTP vào boot policy sản phẩm.

AT-004: Chứng minh firmware được cập nhật vào đúng vùng được phép, đọc lại đúng hash và bản cũ được giữ hoặc recovery khi ghi lỗi.

AT-005: Chứng minh người có quyền đọc, sửa và lưu Environment; thay đổi bị cấm và bản CRC sai không được sử dụng.

AT-006: Chứng minh boot chỉ tiếp tục khi RoT trả PASS cho toàn bộ FIT và chữ ký FIT của U-Boot hợp lệ nếu policy giữ; lỗi chữ ký, key hoặc rollback phải dừng.

AT-007: Chứng minh lỗi từng nguồn được báo riêng và sau khi hết nguồn hợp lệ hệ thống vào recovery được phê duyệt.

## 6. SW_System_Test

### 6.1. Boot Process Tests

ST-BOOT-001: Chứng minh SR-BOOT-001: sau khi OpenSBI nhảy tới 0x80200000, U-Boot dùng đúng boot hart trong a0 và FDT trong a1; thông tin handoff không hợp lệ bị phát hiện trước khi boot policy chạy.

ST-BOOT-002: Chứng minh SR-BOOT-002: console, Environment trên SPI NOR và driver QSPI báo khởi tạo thành công trước lần đọc artifact đầu tiên; khi Environment không nạp được thì bước đọc artifact không được thực hiện.

ST-BOOT-003: Chứng minh SR-BOOT-003: ba artifact được đọc đúng tại 0xc0500000, 0xc0600000 và 0xc1a00000 qua PS QSPI aperture; offset sai hoặc image hỏng dừng trước handoff với token lỗi.

ST-BOOT-004: Chứng minh SR-BOOT-004 khi profile eMMC được bật: controller probe được, partition đúng và Kernel, DTB, initramfs được đọc từ eMMC; thiếu thiết bị hoặc đọc lỗi không dẫn tới handoff.

ST-BOOT-005: Chứng minh SR-BOOT-005: ở profile debug có network, U-Boot tải được image qua TFTP để thử; ở profile sản phẩm network không nằm trong boot_targets và không thể trở thành nguồn khởi động.

ST-BOOT-006: Chứng minh SR-BOOT-006: với mỗi artifact khoảng đích là start đến start cộng size; overflow, vượt vùng DDR hoặc giao với vùng đã dùng phải bị từ chối trước `cp.b` và có lỗi ghi ra console.

ST-BOOT-007: Chứng minh SR-BOOT-007: sau khi ba artifact đã ở 0x81000000, 0x82000000 và 0x84000000, `booti` được gọi đúng tham số và Linux khởi động với DTB, initramfs đó; thiếu FDT hợp lệ thì `booti` trả về và U-Boot giữ quyền.

ST-BOOT-008: Chứng minh SR-BOOT-008: trong profile sản phẩm, `bootm` chỉ chạy trên FIT đã được RoT xác thực toàn bộ; raw Image chỉ tới `booti` trong profile phát triển khi magic 0x05435352 và metadata hợp lệ. Phần FIT chưa có RoT client nên giữ NOT RUN.

### 6.2. Environment Tests

ST-ENV-001: Chứng minh SR-ENV-001: boot_targets và bootmenu chỉ dẫn tới nguồn trong allowlist; giá trị Environment ngoài miền hoặc chưa được định nghĩa không tạo ra đường boot mới.

ST-ENV-002: Chứng minh SR-ENV-002: chỉ biến và giá trị thuộc chính sách đã duyệt được sửa trong chế độ có quyền; giá trị hoặc quyền sai bị chặn trước saveenv.

ST-ENV-003: Chứng minh SR-ENV-003: backend dùng primary 0x00700000 và redundant 0x00780000, kích thước 0x20000 trên bus 1 CS 0; dữ liệu `printenv` tìm thấy trong đúng vùng đó và không có ở PS QSPI.

ST-ENV-004: Chứng minh SR-ENV-004: một bản CRC sai thì bản còn lại được dùng; cả hai bản sai thì U-Boot dùng Environment mặc định và in cảnh báo, không dùng dữ liệu CRC sai.

ST-ENV-005: Chứng minh SR-ENV-005: khi QSPI lỗi, U-Boot chỉ chuyển sang mục fallback có trong policy; baseline không có mục fallback nên phải giữ quyền tại prompt với một trạng thái lỗi xác định.

ST-ENV-006: Kiểm bản firmware ghi vào đúng vùng inactive, đọc lại hash đúng; lỗi ghi giữ bản cũ và recovery được duyệt.

### 6.3. Hardware Interface Tests

ST-HW-001: Chứng minh SR-HW-001: console dùng uart0 tại 0x10020000 theo stdout-path, in log nhận dạng board trước boot command; lệnh chỉ được nhận khi vào prompt. Quyền debug theo chế độ sản phẩm là TBD_PRODUCT.

ST-HW-002: Chứng minh SR-HW-002: đọc artifact qua PS QSPI aperture 0xc0000000 và đọc, ghi Environment trên SPI NOR bus 1 CS 0 trả dữ liệu đúng hoặc mã lỗi; không dùng nhầm bus hoặc CS.

ST-HW-003: Chứng minh SR-HW-003: eMMC chỉ được coi khả dụng khi controller probe, partition đọc được và thao tác đọc block thành công; baseline không có implementation nên verdict giữ BLOCKED.

ST-HW-004: Chứng minh SR-HW-004: I2C dùng đúng bus, slave và offset; MAC chỉ được chấp nhận khi đọc đủ 6 byte hợp lệ; lỗi bus, slave hoặc offset trả mã lỗi và MAC không được dùng.

ST-HW-005: Kiểm trên board U-Boot dùng MMIO 32-bit, polling RSP_READY và ACK cho mỗi giao dịch RoT; không dùng WFI/IRQ.

### 6.4. Security Tests

ST-SEC-001: Chứng minh RoT xác thực toàn bộ FIT Linux bằng một VERIFY_IMAGE sau report stage hợp lệ, với RoT manifest bọc ngoài FIT.

ST-SEC-002: Chứng minh Linux handoff chỉ xảy ra khi cùng giao dịch VERIFY_IMAGE có RSP_READY=1, ERROR/ERR_CAT/WR_REJECT=0, RSP_LEN=4 và info=0.

ST-SEC-003: Chứng minh chữ ký/rollback lỗi bị từ chối trong RoT-FW production và U-Boot không handoff sau response lỗi.

ST-SEC-004: Chứng minh timeout hữu hạn của mailbox RoT dẫn tới ABORT và chặn Linux handoff.

ST-SEC-005: Kiểm response sai độ dài, ERR_CAT, WR_REJECT hoặc info khác 0 bị từ chối.

ST-SEC-006: Phân biệt tiền kiểm buffer của U-Boot với kiểm header/chữ ký/rollback của RoT.

ST-SEC-007: Chứng minh SR-SEC-007: sau khi xác thực thất bại, U-Boot không chạy `booti` raw hay image khác chưa xác thực dù boot_targets hay menu còn mục đó.

ST-SEC-008: Xác nhận U-Boot gửi REPORT_STAGE_COMPLETE(3) như giao dịch mailbox đầu tiên, trước GET_VERSION, GET_BOOT_STATE và VERIFY_IMAGE.

### 6.5. Error Handling Tests

ST-ERR-001: Chứng minh SR-ERR-001: khi nguồn QSPI không probe được, đọc lỗi hoặc trả dữ liệu không hợp lệ, U-Boot ghi mã lỗi gắn với source và bước thao tác, không handoff bằng dữ liệu đó.

ST-ERR-002: Chứng minh SR-ERR-002: Image magic sai, DTB thiếu thuộc tính initrd hoặc FDT header hỏng làm U-Boot dừng trước handoff với nguyên nhân phân tích được và không báo thành công.

ST-ERR-003: Chứng minh SR-ERR-003: mỗi lỗi boot in một dòng có tiền tố [VIETTEL SOVRA BOOT] ERROR và token gắn với stage, source, thao tác; cùng lỗi cho cùng token qua các lần chạy.

ST-ERR-004: Chứng minh SR-ERR-004: sau lỗi source, loader hoặc handoff, U-Boot chỉ dừng hoặc fallback theo policy; không tiếp tục `booti` và không tự chuyển sang nguồn ngoài allowlist.

ST-ERR-005: Chứng minh SR-ERR-005: mỗi giao tiếp có timeout trong profile (SPI NOR, boot mailbox RoT, network debug) kết thúc trong đúng khoảng đó, ghi trạng thái timeout và không chờ vô hạn.

ST-ERR-006: Kiểm hết nguồn được phép thì in đủ nguyên nhân theo nguồn và chuyển recovery, không có Linux handoff sai.

## 7. SW_Integration_Test

IT-001: Kiểm tra ranh giới AD-001 và AD-009: U-Boot nhận hart ID trong a0 và con trỏ FDT trong a1 từ OpenSBI, kiểm tra FDT trước khi dùng và chỉ chuyển sang boot policy khi handoff hợp lệ.

IT-002: Kiểm tra giao tiếp AD-003, AD-004 và AD-015: Boot Policy chỉ dùng `bootcmd`, `boot_targets` và menu lấy từ Environment đã kiểm tra, và chỉ chọn nguồn thuộc allowlist của baseline.

IT-003: Kiểm tra giao tiếp AD-005 và AD-013: console dùng đúng `uart0` tại 0x10020000 theo `stdout-path`, phát log nhận diện board và nhận lệnh trong profile phát triển.

IT-004: Kiểm tra giao tiếp AD-005 và AD-011: loader đọc DTB, Image và initramfs tại các offset trong aperture PS QSPI 0xc0000000 qua controller `spi@ff0f0000`, tách biệt với external SPI NOR.

IT-005: Kiểm tra giao tiếp AD-005 cho nhánh eMMC: Boot Policy gọi driver eMMC, chọn đúng partition và đọc artifact; lỗi controller hoặc partition dừng nhánh với mã lỗi.

IT-006: Kiểm tra giao tiếp AD-005 cho nhánh network debug: driver MAC và PHY nạp firmware khi được phép, còn `boot_targets` và `distro_bootcmd` không bao giờ chứa nguồn network.

IT-007: Kiểm tra giao tiếp AD-002, AD-003 và AD-006: lệnh `boot_qspi` gọi các bước kiểm tra, đọc kích thước và copy theo đúng thứ tự, mỗi bước chỉ chạy khi bước trước trả 0.

IT-008: Kiểm tra giao tiếp AD-006, AD-010 và AD-014: ba artifact được đặt tại 0x81000000, 0x82000000 và 0x84000000 với kích thước lấy từ header và DTB nguồn, không chồng lấn, rồi truyền cho `booti`.

IT-009: Kiểm adapter U-Boot và RoT qua register map 0x00..0x24 và một giao dịch đồng bộ.

IT-010: Kiểm Boot Service Client gửi VERIFY_IMAGE cho FIT Linux từ RoT header đặt ngay trước FIT, không gửi trực tiếp kích thước hay thuật toán trên wire.

IT-011: Kiểm completion của U-Boot S-mode bằng polling STATUS.RSP_READY, không dùng interrupt/WFI.

IT-012: Kiểm timeout/ABORT và response đến cùng lúc ABORT không thể mở đường handoff.

IT-013: Kiểm RoT DMA đọc đúng header và payload vừa nạp, gồm byte cuối của mỗi vùng.

IT-014: Kiểm REPORT_STAGE_COMPLETE là giao dịch đầu tiên của U-Boot, rồi GET_VERSION, GET_BOOT_STATE, trước VERIFY_IMAGE.

IT-015: Kiểm tra giao tiếp AD-006 và AD-007: Image Loader nạp file FIT đã ký RoT tới `fit_addr - region_len`, kiểm range, overlap và load_address bằng fit_addr rồi chuyển ADDR1, fit_addr, image_size cho Security Gate; FIT chỉ được parse cho `bootm` sau PASS.

IT-016: Kiểm tra giao tiếp AD-007 và AD-012: Boot Policy gọi handoff duy nhất khi Security Gate trả verdict hợp lệ; FAIL, timeout hoặc thiếu verdict đi qua Error Handler và không có fallback sang image chưa xác thực.

IT-017: Kiểm tra giao tiếp AD-004: `env_sf_load` chọn bản hợp lệ trong hai bản tại 0x00700000 và 0x00780000 trên bus 1 CS 0, `env_sf_save` ghi bản đối diện và đọc lại trước khi đổi cờ.

IT-018: Kiểm tra giao tiếp AD-003, AD-012 và AD-015: lỗi từ loader đi qua `boot_errmsg` và `boot_fail`, Boot Policy giữ console và không tự chuyển sang nguồn ngoài allowlist.

IT-019: Kiểm tra giao tiếp AD-014: `booti` nhận Kernel tại 0x81000000, initramfs tại 0x84000000 kèm kích thước và FDT tại 0x82000000, cập nhật thuộc tính initrd trong FDT cuối rồi nhảy với a0 là hart ID và a1 là FDT.

IT-020: Kiểm tra giao tiếp AD-001, AD-002 và AD-009 trên toàn chuỗi: Entry, Boot Policy, Environment, Loader và Linux Handoff được gọi đúng thứ tự, mọi nhánh lỗi đi về Error Handler và console.

IT-021: Kiểm Boot Policy cấp quyền updater, storage driver ghi vùng inactive và hash reader chỉ xác nhận bản mới sau readback; lỗi giữa chừng không đổi active slot.

IT-022: Kiểm Boot Policy truyền nguyên nhân từng nguồn cho Error Handler; hết allowlist phải gọi recovery target đã duyệt và không handoff image lỗi.

## 8. SW_Unit_Test

### 8.1. Boot Process Unit Tests

UT-BOOT-001: Kiểm tra hàm xử lý thông tin handoff của DD-BOOT-001: lưu hart ID từ a0, con trỏ FDT từ a1, từ chối FDT không hợp lệ trước khi dereference và trước khi khởi tạo console, Environment, driver.

UT-BOOT-002: Kiểm tra hàm lựa chọn boot source dựa trên boot policy và Environment.

UT-BOOT-003: Kiểm tra logic tính toán địa chỉ và kích thước dữ liệu cần đọc từ QSPI Flash.

UT-BOOT-004: Kiểm tra nhánh eMMC của DD-BOOT-004: khởi tạo controller, chọn đúng partition và đọc ba thành phần boot; lỗi init hoặc đọc phải dừng nhánh mà không handoff.

UT-BOOT-005: Kiểm tra nhánh network của DD-BOOT-005: chỉ khởi tạo MAC, PHY và nạp firmware khi profile debug được bật; trong profile sản phẩm, tham số network không được tạo thành boot source.

UT-BOOT-006: Đặc tả vector cho hàm kiểm khoảng [start, end), overflow, giới hạn DDR và chồng lấn của DD-BOOT-006; chỉ chạy trên implementation thật sau khi có symbol, không dùng phép tính riêng của harness làm bằng chứng U-Boot PASS.

UT-BOOT-007: Kiểm tra DD-BOOT-007: `boot_qspi` gọi `booti` với kernel_addr_r, cặp ramdisk_addr_r và rootfs_size, fdt_addr_r đúng baseline; a0 giữ hart ID từ OpenSBI, a1 trỏ FDT runtime; `booti` trả về thì đặt `boot_errmsg` bằng booti_returned.

UT-BOOT-008: Kiểm tra DD-BOOT-008: `check_kernel` đọc 4 byte tại qspi_kernel_addr cộng 0x38 và chỉ chấp nhận 0x05435352; đường raw gọi `booti`; FIT và `bootm` là profile riêng chưa có bằng chứng runtime.

### 8.2. Environment Unit Tests

UT-ENV-001: Kiểm tra DD-ENV-001: các biến địa chỉ runtime, địa chỉ QSPI và boot policy được đọc từ Environment và chỉ giá trị trong allowlist mới được áp dụng.

UT-ENV-002: Kiểm tra logic kiểm tra tính hợp lệ của các biến môi trường điều khiển boot.

UT-ENV-003: Kiểm tra DD-ENV-003: với hai bản Environment tại 0x00700000 và 0x00780000, backend chọn bản có CRC đúng và cờ trạng thái mới hơn; cả hai sai thì dùng default.

UT-ENV-004: Kiểm tra DD-ENV-004: lệnh cập nhật Environment chỉ chấp nhận biến trong danh sách được phép và chỉ khi chế độ vận hành cho phép; biến policy không được sửa từ console sản phẩm.

UT-ENV-005: Kiểm update_firmware chặn vùng ngoài allowlist, hash sai và lỗi ghi; chỉ bản đọc lại đúng hash được đánh dấu hợp lệ.

### 8.3. Driver Unit Tests

UT-DRV-001: Kiểm tra logic khởi tạo và cấu hình UART driver.

UT-DRV-002: Kiểm tra logic xử lý truyền nhận dữ liệu của UART driver.

UT-DRV-003: Kiểm tra DD-DRV-003: driver eMMC cung cấp init, đọc block và truy cập partition; lỗi phải trả mã lỗi cho lớp gọi.

UT-DRV-004: Kiểm tra DD-DRV-004: loader network trong chế độ debug khởi tạo MAC rồi PHY và trả trạng thái link chính xác; lỗi phải trả mã lỗi.

UT-DRV-005: Kiểm tra DD-DRV-005: driver I2C khởi tạo bus, truy cập đúng địa chỉ slave và offset, đọc đủ 6 byte MAC và từ chối MAC không hợp lệ.

UT-DRV-006: Kiểm tra mặt phủ định của DD-DRV-004: trong cấu hình baseline và trong logic loader, network không xuất hiện trong boot_targets, bootmenu hay `distro_bootcmd`.

### 8.4. Image and Memory Unit Tests

UT-MEM-001: Kiểm tra logic tính toán địa chỉ và kích thước các vùng nhớ chứa boot image.

UT-MEM-002: Kiểm tra hàm kiểm tra giới hạn địa chỉ và phát hiện chồng lấn vùng nhớ.

UT-MEM-003: Kiểm tra DD-MEM-003: hàm kiểm vùng nhớ từ chối alignment sai, size 0, tràn địa chỉ, ngoài DDR và giao với vùng đã chiếm; chấp nhận vùng hợp lệ.

UT-IMG-001: Kiểm tra DD-IMG-001: parser FIT mục tiêu kiểm FDT header, bounds của mỗi node images và configurations, property bắt buộc trước khi dùng dữ liệu.

UT-IMG-002: Kiểm tra DD-IMG-002: selector chọn đúng configuration theo tên profile, từ chối configuration không có trong allowlist hoặc không có chữ ký bắt buộc.

### 8.5. Security and RoT Interface Unit Tests

UT-SEC-001: Kiểm tra DD-SEC-001: Kiểm ADDR1 căn 8 byte, header+key+signature nằm trong DDR, payload tại signed load_address; U-Boot không tự kết luận CRC/chữ ký/rollback.

UT-SEC-002: Kiểm tra DD-SEC-002: Đọc/ghi 32-bit tại CMD=0x00, PARAM=0x04, ADDR1=0x08/0x0C, ADDR2=0x10/0x14, CTRL=0x18, STATUS=0x1C, RDATA=0x24; base tham số.

UT-SEC-003: Kiểm tra DD-SEC-003: BUSY=0; ghi PARAM và đủ bốn nửa ADDR, barrier, CMD cuối cùng; BUSY=1 không ghi request.

UT-SEC-004: Kiểm tra DD-SEC-004: Gửi opcode 0x0101, START=0, core_id=0xFF, ADDR1=header+signature căn 8 byte, ADDR2=0.

UT-SEC-005: Kiểm tra DD-SEC-005: RSP_READY=1; kiểm STATUS snapshot và RSP_LEN=4; đọc info rồi ACK ngay cả khi lỗi/length sai.

UT-SEC-006: Kiểm tra DD-SEC-006: RSP_LEN>0 nhưng RSP_READY=0 phải chờ; RSP_READY=1 mới đọc RDATA; BUSY giữ đến ACK.

UT-SEC-007: Kiểm tra DD-SEC-007: Timeout trước CMD không gửi; sau CMD gửi ABORT; response cùng lúc được bỏ, ACK, chờ IDLE.

UT-SEC-008: Kiểm tra DD-SEC-008: Clean cả header+signature và payload rồi barrier trước CMD; negative no-op flush không được nhận là pass.

UT-SEC-009: Kiểm tra DD-SEC-009: Chỉ nhận response trong chu kỳ IDLE, BUSY, RSP_READY, ACK, IDLE; status sạch và buffer chưa đổi.

UT-SEC-010: Kiểm tra DD-SEC-010: Lỗi chữ ký, rollback, length hoặc timeout đều không gọi booti/bootm và không fallback raw.

UT-SEC-011: Kiểm tra DD-SEC-011: REPORT_STAGE_COMPLETE là giao dịch đầu tiên; sau đó GET_VERSION và GET_BOOT_STATE kiểm protocol=1, VERIFY_IMAGE bit0, RSP_LEN=20, profile_id và next_step trước verify.

UT-SEC-012: Kiểm tra DD-SEC-011: Opcode 0x0105; PARAM[7:0]=step từ profile RoT-FW; ADDR1=ADDR2=0.

UT-SEC-013: Kiểm tra DD-SEC-011: RSP_READY=1, length=4, status sạch, info=0, ACK rồi mới cho phép giao dịch kế.

UT-SEC-014: Kiểm tra DD-SEC-011: Timeout trước/sau CMD, ABORT và response đến cùng lúc; không bỏ qua lỗi vì đang development.

UT-SEC-015: Kiểm tra DD-SEC-011: Stub booti/bootm đếm lời gọi khi report hoặc verify thất bại.

### 8.6. Error Handling Unit Tests

UT-ERR-001: Kiểm tra DD-ERR-001: lỗi probe hoặc đọc của boot source được chuẩn hoá thành bản ghi gồm source, operation và mã lỗi; dữ liệu đọc lỗi không được dùng tiếp.

UT-ERR-002: Kiểm tra DD-ERR-002: lỗi image được phân loại đúng nhóm và mỗi nhóm dừng trước handoff với nguyên nhân phân tích được.

UT-ERR-003: Kiểm tra hàm ánh xạ error code sang thông tin boot log.

UT-ERR-004: Kiểm tra logic xử lý retry và fallback theo boot policy.

UT-ERR-006: Kiểm recovery_dispatch giữ thứ tự nguồn, nguyên nhân từng nguồn và không handoff khi toàn bộ nguồn lỗi.

UT-ERR-005: Kiểm tra DD-ERR-004 ở khía cạnh bảo mật: bảng quyết định lỗi chọn dừng cho lỗi bảo mật và lỗi không phục hồi, không retry và không fallback dù bảng có mục fallback.

---

# III. REQUIREMENT AND TEST TRACEABILITY

## 1. User Requirement → System Requirement

| User Requirement | System Requirement phân rã trực tiếp |
|---|---|
| UR-001: Khởi động Linux | SR-BOOT-001 → SR-BOOT-008; SR-ENV-001, SR-ENV-005; SR-HW-002 → SR-HW-004 |
| UR-002: Trạng thái và lỗi | SR-HW-001; SR-ERR-001 → SR-ERR-005; SR-ENV-005 |
| UR-003: Phần mềm được phép | SR-HW-005; SR-SEC-001 → SR-SEC-008; SR-ERR-002, SR-ERR-004; SR-ENV-005 |
| UR-004: Cấu hình và chẩn đoán | SR-ENV-001 → SR-ENV-004; SR-HW-001; SR-ERR-003 |

QSPI, eMMC, Ethernet, định dạng image và giao tiếp RoT/CSU là các quyết định ở tầng SR/AD/DD; không phải các nhu cầu người dùng độc lập.

## 2. User Requirement → Acceptance Test

| User Requirement | Acceptance Test |
|---|---|
| UR-001 | AT-001 |
| UR-002 | AT-002 |
| UR-003 | AT-003 |
| UR-004 | AT-004 |

## 3. System Requirement → System Test

| System Requirement | System Test |
|---|---|
| SR-BOOT-001 → SR-BOOT-008 | ST-BOOT-001 → ST-BOOT-008 |
| SR-ENV-001 → SR-ENV-005 | ST-ENV-001 → ST-ENV-005 |
| SR-HW-001 → SR-HW-005 | ST-HW-001 → ST-HW-005 |
| SR-SEC-001 → SR-SEC-008 | ST-SEC-001 → ST-SEC-008 |
| SR-ERR-001 → SR-ERR-005 | ST-ERR-001 → ST-ERR-005 |

## 4. Software Design → Integration Test

| Software Design | Integration Test |
|---|---|
| AD-001, AD-009 | IT-001, IT-020 |
| AD-002 | IT-007, IT-020 |
| AD-003, AD-015 | IT-002, IT-007, IT-018 |
| AD-004 | IT-002, IT-017 |
| AD-005 | IT-003 → IT-006 |
| AD-006 | IT-007, IT-008, IT-015 |
| AD-007 | IT-010, IT-015, IT-016 |
| AD-008 | IT-009 → IT-013 |
| AD-010, AD-011 | IT-004, IT-008, IT-013 |
| AD-012 | IT-012, IT-016, IT-018 |
| AD-013 | IT-003 |
| AD-014 | IT-008, IT-019 |
| AD-016 | IT-009, IT-010, IT-014 |

## 5. Detail Design → Unit Test

| Detail Design | Unit Test |
|---|---|
| DD-BOOT-001 → DD-BOOT-008 | UT-BOOT-001 → UT-BOOT-008 |
| DD-ENV-001 → DD-ENV-004 | UT-ENV-001 → UT-ENV-004 |
| DD-DRV-001 → DD-DRV-005 | UT-DRV-001 → UT-DRV-006 |
| DD-MEM-001 → DD-MEM-003 | UT-MEM-001 → UT-MEM-003 |
| DD-IMG-001 → DD-IMG-002 | UT-IMG-001 → UT-IMG-002 |
| DD-SEC-001 → DD-SEC-011 | UT-SEC-001 → UT-SEC-015 |
| DD-ERR-001 → DD-ERR-004 | UT-ERR-001 → UT-ERR-005 |

---

# IV. NOTES

1. Đây là danh sách đề xuất cho phạm vi thiết kế và verification của U-Boot SOVRA, chưa phải danh sách requirement và test case đã phê duyệt.

2. Các chức năng eMMC boot, Ethernet boot và RoT/CSU verification cần được xác nhận theo trạng thái triển khai và cấu hình phần cứng thực tế.

3. Các thông số RoT mailbox, command format, timeout, interrupt và boot profile phải tuân theo phiên bản interface specification được phê duyệt. Những giá trị chưa thống nhất cần đánh dấu TBD.

4. Một số Unit Test có thể thực hiện trên host bằng mock/stub. Integration Test và System Test cần xác định rõ môi trường thực thi: simulation, FPGA, HIL hoặc target board.

5. Các test case đã có ID, mục tiêu, điều kiện trước, bước thử và kỳ vọng ở mức dự thảo; khi thực thi phải bổ sung kết quả thực tế, verdict và bằng chứng gắn với đúng cấu hình thử nghiệm.

6. Mỗi requirement phải được truy vết đến thiết kế và test case liên quan. Một requirement có thể tương ứng với nhiều test case và ngược lại.

7. UR-001 và AT-001 là kết quả end-to-end quan sát trên thiết bị. Trách nhiệm riêng của U-Boot kết thúc ở việc chọn profile/source, nạp và kiểm tra artifact, chuẩn bị FDT/bootargs/initramfs rồi bàn giao hợp lệ cho Linux. U-Boot không cấu hình các dịch vụ hoặc chức năng runtime của Linux; phần này không được gán cho U-Boot trong SR/AD/DD.
