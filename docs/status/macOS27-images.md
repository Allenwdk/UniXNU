# macOS 27.3 Uke 镜像状态

目标设备是 Xiaomi Pad 7（SM7675/Uke）。当前构建使用 macOS 27.3 26C5035r、16 KiB CPU 页和 94 GiB userdata APFS 数据卷布局。

## 当前产物

产物目录是 `UniXNU/out/uke/macos-27.3-uke/uke-macos/release/`，包含 `boot.img`、`vendor_boot.img`、`userdata.img` 和 `SHA256SUMS`。userdata 镜像是 17,603,493,888 字节的 SHNGROOT 根镜像，部署时可以清空整个 `sda32` 后写入。`winesp`、`winmsr`、`winstage` 和 `win11` 不在写入范围内。

## 构建输入

系统卷、SystemOS、App 和三份 VerifiedRoot 表来自 26C5035r IPSW。Data 种子卷 UUID 为 `BB2462E2-040E-4F82-9C69-CACB7A872551`。GPU addon 使用 NativeMetal A732 公开 CI 产物，并与 Uke 内核归档配套。boot 和 vendor_boot 当前均小于设备的 96 MiB 分区上限。

## 限制

当前只完成主机侧打包和结构检查，尚未在实机启动。因此不能把本包描述为已验证可启动。设备保持只读。
