# macOS 27.3 Uke 镜像状态

目标设备是 Xiaomi Pad 7（SM7675/Uke）。当前构建使用 macOS 27.3 `26C5035r`、16 KiB CPU 页（`CONFIG_XNU_ARM64_16K_PAGES=y`）、4 KiB GPU SMMU 与持久化 APFS Data 卷布局（`data-persist=2`，卷 UUID `BB2462E2-040E-4F82-9C69-CACB7A872551`）。

## 当前产物（实机已验证）

产物目录：`UniXNU/out/uke/macos-27.3-uke/uke-macos/release/`（校验见同目录 `SHA256SUMS`）：

- `boot.img`: `6e66dad7248ef7d866862ba389c5bc196fb6c8d473300a1f640a93983eb3f7c6`（1,540,096 B）
- `vendor_boot.img`: `7871c00e5d35ac84eacb455803555b78bb0f18ddcece3be0754cac0f5883b79f`（71,667,712 B）
- `kernel.macho`: `c32cfbe06c09a2ff44a1deb3ffb58294bdc44fb1f3e315e1464813685641a3fc`
- `uke-gpu-addon.bin`: `175d0dfc4cb8591ce11c70dbd47e124ad2422c43d42444213e961b1ba5f82118`（394 个文件，含 Uke WCN6750 蓝牙固件 `msbtfw12.{mbn,tlv}`、`msnv12.bin`）

## 实机验证功能矩阵

| 模块 | 状态 | 实机证据 |
|---|---|---|
| 显示 / GPU | ✅ 通过 | 3200×2136 Retina 2x，Adreno 732 Metal（`NativeAdrenoMetal` 哈希匹配 `d207a008...`） |
| 键盘保护壳 | ✅ 通过 | `ShengKeyboardCover`（`VID 0x15d9 / PID 0x00a3`），无键盘设置助手弹窗 |
| 触控板（多指） | ✅ 通过 | `UkeMagicTrackpad`（MT2 桥接 `VID 0x05ac / PID 0x0002`）+ `Wn8030.c` 实体按压防误触 |
| 原生触屏 | ✅ 通过 | `touch-split=1` + `touch-hid=1`，独立 `SPI` `NativeHidInput`（`13/4`，`Built-In=1`，`displayUUID=6F2B1205-AD0A-5445-8E76-7C6047DE2A27`） |
| 实体按键 | ✅ 通过 | 独立 `SPMI` `NativeHidInput`（`12/1`，`Built-In=1`） |
| Wi-Fi / SSH | ✅ 通过 | `en0` DHCP（`192.168.1.96`，`86:61:f0:1d:51:e4` 经 `ShengEthernet` 桥接），免密 SSH 可用 |
| 蓝牙 | ✅ 通过 | `[bluetooth] power=1 state=2 error=0 baud=3000000 soc=40140120 rom=102 firmware=BTFW.MOSELLE.1.2.0-00268.2-PATCHZ-1.76686.25` |
| `MinimalAppleACM` | ✅ 通过 | `acm=3`，`MinimalACMMode=3`，`MinimalACMVersion=0.9.1-hardened`，`coreauthd` 正常打开 |
| `MinimalAppleSEP` | ✅ 通过 | `sep=3`，`MinimalSEPBackend=qtee-rpmb`，`MinimalSEPQteeDiag="ok dev=64B unit=35B serial=26B rel_wr=64 rpmb_wc=31844"`，`MinimalSEPAcmLink=linked` |
| 存储读取一致性 | ✅ 通过 | 修复 `NativeDisplayOptionalStubs.c` `native_ufs_store_readv` 桩返回 `-1` 的 bug 后，6 个大文件哈希全匹配，2 MiB 标记文件 `purge` 后 `0/512` 坏块，Dock 文件夹点击不再触发 `WindowServer` `CODESIGNING: Invalid Page` 崩溃 |

## 本轮关键修复

1. **`native_ufs_store_readv` 数据损坏修复（`UniXNU-uke/package/NativeDisplayOptionalStubs.c`）**：原弱桩空实现返回 `-1`，而 `NativeRamBlock.cpp` 按 `!= 0` 判定成功，导致所有大于 256 KiB 的连续读取（`DirectDisk.h` `readv` 分支）直接返回 `stage`/`extra` 缓冲区的残留旧数据（表现为 `NativeAdrenoMetal` / `bluetoothd` 等文件自 `0x84000` 起错位/损坏并引发 `WindowServer`、`iconservicesagent`、`bluetoothd` `CODESIGNING: Invalid Page`）。改为按顺序调用 `native_ufs_store_read` 并返回 `1`/`0`，同时修正 `sheng_display_standby_wait_awake` 签名。
2. **`MinimalAppleACM` / `MinimalAppleSEP` 接线**：
   - `UniXNU/drivers/AppleKeyStoreState/NativeKeyStoreEvents.cpp`：弱引用接入 `native_aks_query_sep_state`（回传 `sfa`/`sb`）与 `native_aks_verify_password`（`sel=42`），保留上游 `UniXNU-sheng` 全部 AKS 诊断与开关。
   - `UniXNU-uke/package/KeyStoreProbe.cpp`：接入 `MinimalAppleACM` ↔ `MinimalAppleSEP` 桥接与错误审计。
   - `UniXNU-uke/package/LegacyDisplayProbe.cpp`：调用 `minimal_appleacm_probe()` 与 `minimal_applesep_probe()`。
   - `UniXNU-uke/board.toml`（`kernel_args` 共 980 B ≤ 1000 B）开启 `acm=3 sep=3`，并移除 `BootWatchdogPolicy.c` 内置 `acm_fastsim=1`。

## 已知限制与用户态配置

- **改密 / 新建管理员账户（`0xe00002c7`）**：管理员账户默认被 `opendirectoryd` 判定为 `eligible for SecureToken`，在系统无 SecureToken 用户时会强制调用 AKS 创建 verifier（返回 `0xe00002c7`）。上游 `UniXNU-sheng`、`macOS-ForUke`（`54fe9c7`）及 `TongHuaQWQ/MinimalAppleSEP`（`2662e83`）均未实现该 verifier 创建。实机已验证在账户上执行以下命令后即可消除报错并正常改密（`Record ... is not eligible for SecureToken: SecureToken is blocked in AuthenticationAuthority`）：
  ```sh
  sudo dscl . -append /Users/<username> AuthenticationAuthority ";DisabledTags;SecureToken"
  ```
  注：`macOS-ForUke` 提到的 `uke-sep-tool` / `com.uke.sep-sync`（改密后自动将 OpenDirectory 哈希热同步到 `MinimalAppleSEP` keybag 3）尚未同步到其公开仓库。
- **可选后续优化**：参考 `reference/ShengUfs/NativeUfs.cpp` 将 `native_ufs_store_readv` 升级为并发 `hostReadRuns`，并评估合并 `macOS-ForUke` 的 `sel=31 (aks_get_configuration)`（`aksstate-pr4-code.patch`）以支持“锁定屏幕”设置页。
