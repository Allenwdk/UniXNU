# Uke macOS 27.3 UEFI 启动研究

## 结论

历史可启动 UEFI 的 FD 为 `94ec3a9c531748c4297e73350d50f0d203877d575689d39f6221594887aa8efe`。当前 macOS 27.3 payload 使用的旧构建 FD 为 `0fc419e90e8f8bcce5d23c61a9936930ef730eecd9fd8043dedf01dd8ec4e70`，刷入后设备被 ABL 标记为不可启动。历史 UEFI 配合当前 vendor_boot 可以进入 UEFI，但显示 `no boot entry found`。

两个 vendor_boot 的关键差异是 vendor ramdisk 中的 UEFI FAT。历史 payload 解压后为 160 MiB，macOS 27.3 payload 解压后为 192 MiB。macOS payload 主机侧 FAT、`EFI/UniXNU/unixnu.toml` 和 `xnu` 默认入口均存在。原 UkeBootMemoryDxe 只接受 `ExpandedSize == 0x0A000000`，因此 192 MiB payload 在 UEFI 侧被直接拒绝，菜单自然没有可扫描的 BlockIo 入口。

## 本次修复

- 将 UkeBootMemoryDxe 的解压容量改为 `0x0C000000`，目标范围为 `0xA8000000..0xB4000000`。
- 以已在 Uke 实机启动过的固定 12 GiB MemoryMapLib 为基线，回退后续动态高端内存映射改动。这样避免新 FD 在 ABL 早期阶段失败，同时保留 192 MiB handoff 区间所在的 256 MiB 保留窗。
- 新 FD 已编译，SHA-256 为 `f0fd156c0f65f2b42f626dc9296a553c63bf82935f26feeee4bb0c1250095aa5`。
- 新 boot shim 已重新打包，`flash/boot.img` 解压后包含 192 字节 BootShim、上述 FD 和 475,556 字节 DTB。当前 vendor_boot 保持 192 MiB payload，SHA-256 为 `2d898e61b795e5d55c40fcc10f5901b367cb1c49847e6b161ead3dbae711e6a2`。

## 后续修正

第一次 192 MiB 修复后仍无入口，继续检查发现两处 UkeBootMemoryDxe 拒绝条件。ABL 源 ramdisk 可能以 `SystemMemory` GCD 描述交接，已允许完整覆盖源区的 `SystemMemory`。原先的源区与目标区判断把所有低于 `0xB4000000` 的源地址误判为重叠，已改为标准区间相交判断。最终 FD 为 `6e063efd2780d899735466736af8fa92999c002057f36129c3fc94a14baf0340`，boot shim 为 `627221fb2aa0e7ae6f575427593bf9b4d2f96934b475c3673d1fcff419f06e5c`。

## 实机状态

第一版修复已向 `boot_a`、`vendor_boot_a`、`boot_b`、`vendor_boot_b` 写入并返回 `OKAY`，随后设置 A 槽重启。同步 192 MiB 保留范围后的第二版 boot shim 已生成，等待设备重新进入 fastboot 后刷入。
