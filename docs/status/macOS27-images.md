# macOS 27.3 Uke 镜像状态

目标设备是 Xiaomi Pad 7（SM7675/Uke）。当前构建使用 macOS 27.3 26C5035r、16 KiB CPU 页和 94 GiB userdata APFS 数据卷布局。

## 当前产物

产物目录是 `UniXNU/out/uke/macos-27.3-uke/uke-macos/release/`，包含 `boot.img`、`vendor_boot.img`、`userdata.img` 和 `SHA256SUMS`。userdata 镜像是 17,603,493,888 字节的 SHNGROOT 根镜像，部署时可以清空整个 `sda32` 后写入。`winesp`、`winmsr`、`winstage` 和 `win11` 不在写入范围内。

## 构建输入

系统卷、SystemOS、App 和三份 VerifiedRoot 表来自 26C5035r IPSW。Data 种子卷 UUID 为 `BB2462E2-040E-4F82-9C69-CACB7A872551`。GPU addon 使用 NativeMetal A732 公开 CI 产物，并与 Uke 内核归档配套。boot 和 vendor_boot 当前均小于设备的 96 MiB 分区上限。

## 当前诊断包

当前日志版恢复了 `-v`、`-enable_kprintf_spam` 和 `-uketextconsole`，内核 kprintf 会直接占用屏幕文本控制台，便于观察卡在三个色块之后的最后一个启动阶段。

同时启用了 `sheng-log=1` 的 userdata 持久日志。设备 fastboot 返回的 userdata 大小为 `0x1C20B00000`，按现有分区起点 `2961408` 计算，当前分区尾部为 `32455423`。日志环使用最后 8192 个 4K 块，也就是 LBA `32447232..32455423`。旧的 256G 尾地址没有继续使用。此窗口位于 userdata 尾部，写入前应确认该尾部没有另一个需要保留的文件系统数据结构。

本次重新生成的产物位于 `UniXNU/out/uke/macos-27.3-uke/uke-macos/release/`，SHA-256 记录在同目录的 `SHA256SUMS`。本机完成了 payload、boot.img 和 vendor_boot.img 的结构打包检查，尚未对这一版日志包进行新的实机启动验证。
