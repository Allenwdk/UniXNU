# macOS 27.3 Uke 镜像状态

目标设备是 Xiaomi Pad 7（SM7675/Uke）。当前构建使用 macOS 27.3 26C5035r、16 KiB CPU 页和 94 GiB userdata APFS 数据卷布局。

## 当前产物

产物目录是 `UniXNU/out/uke/macos-27.3-uke/uke-macos/release/`，包含 `boot.img`、`vendor_boot.img`、`userdata.img` 和 `SHA256SUMS`。userdata 镜像是 17,603,493,888 字节的 SHNGROOT 根镜像，部署时可以清空整个 `sda32` 后写入。`winesp`、`winmsr`、`winstage` 和 `win11` 不在写入范围内。

## 构建输入

系统卷、SystemOS、App 和三份 VerifiedRoot 表来自 26C5035r IPSW。Data 种子卷 UUID 为 `BB2462E2-040E-4F82-9C69-CACB7A872551`。GPU addon 使用 NativeMetal A732 公开 CI 产物，并与 Uke 内核归档配套。boot 和 vendor_boot 当前均小于设备的 96 MiB 分区上限。

## 当前诊断包

当前日志版保留 `-v`、`-enable_kprintf_spam` 和 `-uketextconsole`，内核 kprintf 会直接占用屏幕文本控制台，便于观察三个色块之后的启动阶段。

持久日志同时开启 `sheng-log=1` 与 `log=1`：`CONFIG_XNU_SOURCE_STORAGE=y` 下实际生效的是 `drivers/ShengUfs/NativeUfs.cpp`（`log=1` 开启日志窗口，基于 `gStoreGeometry` 自动取 userdata 末尾 8192 个 4K 块），不链接 `package/UfsLog.cpp`，因此不再携带无效的 `uke-log-first`/`uke-log-last`（同时节省 45 字节命令行空间）。

已恢复此前被误删的 `use_contiguous_hint=0`（避免 `arm_vm_page_granular_helper()` 在 `kva_active` 时触发 `ARM_PTE_HINT` 断言 panic）和 `uke-stall-off=1`（避免早期等待触发 `uke-stall-probe` 误报 panic）；`edge-prime-cpu=7` 由 `patches/xnu-12377/macos/sheng-edge-prime-cpu.patch` 默认提供，省略以保持总命令行长度在 1000 字节上限内（当前 994 字节）。

本次重新生成的产物位于 `UniXNU/out/uke/macos-27.3-uke/uke-macos/release/`，SHA-256 记录在同目录的 `SHA256SUMS`。本机完成了 payload、boot.img 和 vendor_boot.img 的结构打包检查，尚未对这一版进行新的实机启动验证。
