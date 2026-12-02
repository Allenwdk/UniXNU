# Xiaomi Pad 7 / POCO Pad X1 \(uke\)

[Allenwdk/UniXNU-uke](https://github.com/Allenwdk/UniXNU-uke)

<div v-pre>

Xiaomi Pad 7 runs iPadOS 27.0.1 with accelerated internal graphics, Wi-Fi, touch and USB host storage. Native XR10 HiDPI extended desktop and both panel outputs were device-observed. The current image has DP diagnostics off by default, and its restored Wi-Fi service passed the owner test.

Source record: [porting.toml](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/porting.toml), `e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4`.

This page is generated from the device record.

| Area | Status |
| --- | --- |
| [Configuration](#configuration) | `host-verified` |
| [application-compatibility](#application-compatibility) | `device-verified` |
| [Firmware and boot](#firmware) | `implemented` |
| [CPU and interrupts](#cpu) | `device-verified` |
| [Memory and DMA](#memory) | `implemented` |
| [Storage and root](#storage) | `device-verified` |
| [Display](#display) | `device-verified` |
| [Input](#input) | `device-verified` |
| [keyboard-cover](#keyboard-cover) | `host-verified` |
| [focus-pen-pro](#focus-pen-pro) | `device-verified` |
| [GPU](#gpu) | `device-verified` |
| [Network](#network) | `device-verified` |
| [bluetooth](#bluetooth) | `device-verified` |
| [cellular](#cellular) | `not-applicable` |
| [Audio](#audio) | `implemented` |
| [Power](#power) | `device-verified` |
| [usb](#usb) | `host-verified` |
| [Image assembly](#packaging) | `host-verified` |
| [Diagnostics](#diagnostics) | `host-verified` |
| [video](#video) | `device-verified` |

## Configuration {#configuration}

`host-verified`

Components: `ArmDTPlatform`, `ArmCpu`, `SoftwareAES`, `XnuPrelink`, `QcomDwc3`.

### Hardware and dependencies

- Xiaomi Pad 7 \(uke\), SM7675 Cliffs, and the arm64e iPad17,3 / J820AP 24A446 profile.
- UniXNU-sm7675-common, the patched XNU 12377.121.6 sources, and the matching Apple RELEASE reference.

### Configuration

- board.toml uses schema version 2 and uke\_ipados27\_defconfig.
- The board selects the component set and replaces kernel.archives for the 24A446 ABI. Patch order is arch, SoC, OS, then device. feeds.toml pins the shipped GPU, display, CPU, Wi-Fi, USB, storage and prelink sources.

### Procedure

- Run ./unixnu fetch and ./unixnu status from the UniXNU checkout with the Uke device selected.
- Build the kernel and payload from the recorded source pins and matching local firmware and signed root inputs.

### Development findings

- The display source pins include the OEM split-panel handoff and gate DP diagnostics behind uke-dp-debug=1.
- Uke uses sheng-derived host and peripheral services against the 24A446 ABI. The stock DTB and ABL handoff stay in the boot pair.
- The default payload uses panel-only desktop mode with exact scanout and frame diagnostics. The DisplayPort desktop can be selected with uke-dp-desktop=1.
- The pinned ArmCpu checkout provides the sampled platform wake callback used by the keyboard cover.

### Completion criteria

- Boot artifacts contain the expected board ADT, runtime archives and prelink bindings.

### Current limits

- The formal build depends on the matching IPSW, OEM boot assets and owner-signed root inputs.

### Next action

- Check the next clean checkout against these feed pins and record the resolved build inputs.

### Evidence

- `host`: [Formal XR10 candidate built with pinned inputs and no new unresolved prelink bindings.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/docs/USB-DP-20261119.md)
  Command: <code>./unixnu build kernel &amp;&amp; ./unixnu build payload; release verify.py</code>. Revision: `d61336190c478c9884334f85433eea44e5fee6d0`.
- `host`: [The seven-repository integration builds the default 24A446 kernel, firmware and payload. Compressed FAT, matched GPU/trust inputs, two kernel parts and 44 text fixups passed readback. Hardware qualification is pending.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/docs/UPSTREAM-SEVEN-20261129.md)
  Command: <code>./unixnu build kernel; ./unixnu build payload; ./unixnu build firmware; ./unixnu bootimg --ramdisk none; release verify.py</code>. Revision: `f89e120454cfe2f01c7c46eb25a244956c015436`.

## application-compatibility {#application-compatibility}

`device-verified`

### Hardware and dependencies

- WeChat 8.0.80.34, Mach-O UUID 7e4a8171-5acc-3a72-a76a-3ace52d3d895; same-boot crash reports from 2026-11-29.

### Configuration

- board.toml guards the trampoline prefix at WeChat +0x160b0000 and the header calculation at +0x160b0010. The slot subtracts 4096 and ADR uses -0x1010, matching vm\_page\_size on Uke.

### Procedure

- Run python3 scripts/check-wechat-trampoline.py, optionally with --ipa pointing to the private matching IPA, then the standard kernel and payload builds.

### Development findings

- The trampoline hardcodes both a 16 KiB slot distance and a 16 KiB header mask. The real allocator imports vm\_page\_size, allocates 8192 bytes, and remaps 4096 bytes next to the data page. It exposes 507 slots. The first repair corrected only the mask and still crashed; its synthetic 16 KiB layout was wrong.
- The second repair eafc53f87172 reached login. The next failure is Flutter Metal Impeller context creation: three embedded MTLB 2.2 libraries have no extended-header tag list. The parser fix bounds the optional list by section offsets; all 60 functions load through Library::from\_metallib, with metadata and bitcode hashes validated.

### Completion criteria

- All 507 slots execute correctly at four alignment phases with arguments, frame pointer, stack pointer and return address preserved. Private-IPA validation must execute the real allocator and reject both the original and first repair. The packaged ADT must carry both guarded fixups.

### Current limits

- The owner confirmed the same repaired runtime loaded successfully and judged the initial loading delay to be the issue. The diagnostic run passed three app restarts; the final no-diagnostics image was restored at the owner's request without further device testing.

### Next action

- Normal use with both WeChat compatibility repairs retained and GPU diagnostics disabled; investigation closed at the owner's request.

### Evidence

- `host`: [Historical first-repair test: 8172 executions passed an incorrect synthetic 16 KiB data/code layout. Device retest failed. Superseded by the 4 KiB layout and real-allocator integration check.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/scripts/check-wechat-trampoline.py)
  Command: <code>python3 scripts/check-wechat-trampoline.py --ipa /path/to/com.tencent.xin-8.0.80-Decrypted.ipa</code>. Revision: `b93ecb5f88823c0339a903acfd511b77ee808b82`.
- `device`: [The owner reported another crash. Report WeChat-2026-11-29-015711.ips, boot 958EE544-17C1-4F9D-946E-960B2979C1A1, records pushViewController:animated: jumping to 0x2a2b33332b2a34f7 with x11=14, confirming the first header patch executed but the hardcoded data distance remained.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/board.toml)
  Command: <code>Flash the first candidate da17b7c06e63, launch WeChat and collect its preserved crash report.</code>. Revision: `b93ecb5f88823c0339a903acfd511b77ee808b82`.
- `host`: [Unicorn 2.1.4 executes the IPA allocator with mocked Mach VM services: vm\_allocate\(8192\), vm\_deallocate\(4096\), vm\_remap\(4096\), and 507 callback records. Both old candidates fail this layout. The repaired table passes 2028 real-allocator callback cases plus 2028 independent layout cases, with arguments and return state preserved.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/scripts/check-wechat-trampoline.py)
  Command: <code>python3 scripts/check-wechat-trampoline.py --ipa /path/to/com.tencent.xin-8.0.80-Decrypted.ipa</code>. Revision: `b18f2e026cb4fbf12b07313d664da574d07488e1`.
- `device`: [The owner completed login and then observed a crash. Reports at 02:11:20 and 02:11:38 on boot AEE7C557-4EA1-4A72-89A0-8106148BB9B2 show SIGABRT from FlutterDarwinContextMetalImpeller.mm:41, Could not create Metal Impeller Context. The previous trampoline fault is absent from these stacks.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/board.toml)
  Command: <code>Flash eafc53f87172, complete WeChat login and collect the next crash reports by boot UUID.</code>. Revision: `b18f2e026cb4fbf12b07313d664da574d07488e1`.
- `device`: [The owner reported whole-tablet UI freeze and unresponsive buttons. Boot F08587EF-A846-4F13-8170-3E067B1816D1 records BackBoard swap\_wait 1992 = 0xe00002d5 with pages\_available 0 from 02:35:41 through 02:36:34. Matrix snapshots show synchronous Vulkan pipeline creation then a media-service XPC wait. Device services later timed out. Current-boot persistent records are seq 0..266, ending before the freeze window; higher sequence records belong to the previous boot. Stock boot partitions were temporarily restored for TWRP and userdata was read only.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/board.toml)
  Command: <code>Flash parser candidate 01461f1c6455, open WeChat, collect live USB logs and Matrix reports, then read the final 32 MiB userdata log ring from TWRP.</code>. Revision: `79c7accf2f5a8fc8d3475bc866a6bbb646621573`.
- `device`: [On boot 821C3200-EA4A-4972-927A-BF68F4338B01, the owner confirmed the tablet no longer froze. WeChat launch PID 335 and restarts 491, 526 and 544 succeeded, with display retirement advancing and no GPU recovery observed. The owner attributed the first delay to loading and requested closure. Image 01461f1c6455 was then written to all four boot/vendor\_boot partitions, slot A selected and reboot command succeeded. Default addon/trust inputs retain the parser fix; diag=0, gpu-trace=0, with no log-gpu or uke-flight argument.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/board.toml)
  Command: <code>Run the repaired runtime with bounded flight diagnostics, launch WeChat and reopen it three times; restore the no-diagnostics image on owner instruction.</code>. Revision: `59eafda80cf40f7b24d0890b913a87040a57b60c`.

## Firmware and boot {#firmware}

`implemented`

Components: `DarwinBoot`.

### Hardware and dependencies

- OEM ABL and boot image assets, Mu-Silicium ukePkg, and the UKEESP FAT payload.

### Configuration

- Use Platforms/Xiaomi/ukePkg/uke.dsc, FD base 0xa7100000, a 3 MiB FD, and the OEM memory and framebuffer handoff. PSCI uses SMC.

### Procedure

- Build the UEFI firmware with ./unixnu build firmware using the uke platform. Package it with the matched Android boot pair.

### Development findings

- The UEFI loader exposes memory status and the previous panic line. ABL initrd placement constrains the loader and payload reservations.

### Completion criteria

- UEFI hands the ADT, initrd and panel to XNU without overlapping the firmware or reserved ranges.

### Current limits

- The later split-panel and Wi-Fi service recovery images were used on the device. Broad repeated-boot, sleep and resume qualification remains open.

### Next action

- Trace UEFI and the framebuffer handoff if a future cold boot or suspend test fails.

### Evidence

- `source`: [Board firmware build settings, DTB handling and payload reservations.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/board.toml)
- `host`: [The seven-repository integration builds the default 24A446 kernel, firmware and payload. Compressed FAT, matched GPU/trust inputs, two kernel parts and 44 text fixups passed readback. Hardware qualification is pending.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/docs/UPSTREAM-SEVEN-20261129.md)
  Command: <code>./unixnu build kernel; ./unixnu build payload; ./unixnu build firmware; ./unixnu bootimg --ramdisk none; release verify.py</code>. Revision: `f89e120454cfe2f01c7c46eb25a244956c015436`.

## CPU and interrupts {#cpu}

`device-verified`

Components: `ArmCpu`, `ArmDTPlatform`, `ArmVirtPlatform`.

### Hardware and dependencies

- Eight Kryo CPU affinities 0x000 through 0x700, GIC, PSCI and the 19.2 MHz architectural counter.

### Configuration

- dts/uke.dts describes both clusters. sheng-smp=1 and armcpu-spi-ipi=1 select the SMP and SPI IPI path.

### Procedure

- Check the eight CPU nodes in the ADT. Compare per-core IRQ, timer and IPI counters in UUID-matched persistent traces.

### Development findings

- The battery-refresh trace showed IRQ, timer and IPI progress on all eight CPUs from 184 to 2408 seconds. Later normal use had no reported repeat of the earlier CPU freeze.

### Completion criteria

- All eight CPUs online with progressing timers and cross-core IPIs.

### Current limits

- Crystal-rate timing and prolonged load or suspend qualification remain separate from the observed normal-use trace.

### Next action

- Collect per-CPU timer and IPI progress if a new stall occurs.

### Evidence

- `device`: [All eight CPUs advanced IRQ, timer and IPI counters across the recorded interval.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/docs/CPU-TRACE-READBACK-20261115.md)
  Command: <code>Read back the UUID 77C55B96 battery-refresh trace and compare adjacent valid per-CPU samples.</code>. Revision: `c97bca260a1b831fce889889204dcacc4878c69d`.
- `host`: [The seven-repository integration builds the default 24A446 kernel, firmware and payload. Compressed FAT, matched GPU/trust inputs, two kernel parts and 44 text fixups passed readback. Hardware qualification is pending.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/docs/UPSTREAM-SEVEN-20261129.md)
  Command: <code>./unixnu build kernel; ./unixnu build payload; ./unixnu build firmware; ./unixnu bootimg --ramdisk none; release verify.py</code>. Revision: `f89e120454cfe2f01c7c46eb25a244956c015436`.

## Memory and DMA {#memory}

`implemented`

Components: `RamBlock`.

### Hardware and dependencies

- OEM memory map, loader-owned RAM, a 32 MiB GMU reservation at 0xc8000000, and the apps SMMU at 0x15000000.

### Configuration

- The ADT describes the owned DRAM and outside-memory ranges separately. USB has a coherent stage-1 SID 0x40; display uses SID 0x1c00 with mask 0x02.
- The iPadOS 27 default kernel enables CONFIG\_XNU\_OWNER\_DATA\_MOUNT and uses the native UFS boot policy for demand swap-in priority.

### Procedure

- Compare generated ADT memory ranges against UEFI reservations. Confirm stream mappings and DMA request bounds before I/O.

### Development findings

- XNU VM sizing follows owned\_memory\_size. USB, Wi-Fi and touch serialize apps-SMMU allocation; display mappings remain held until retirement is confirmed.
- The sleep and wake trace reported 128 MiB of allocated swap with zero used. Demand swap-in and swap-out still need a memory-pressure run.

### Completion criteria

- VM uses only handed-off RAM and DMA stays within the owning stream and mapped aperture.

### Current limits

- Historical memory counters predate the current USB and external-display allocation changes.

### Next action

- Compare the current UKE MEM counters and SMMU fault reports during concurrent external display and USB traffic.

### Evidence

- `source`: [ADT, GPU memory and DMA configuration.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/board.toml)
- `host`: [Host regressions passed for display IOMMU bounds and fail-safe buffer retirement.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/docs/USB-DP-20261119.md)
  Command: <code>./unixnu build kernel &amp;&amp; ./unixnu build payload; release verify.py</code>. Revision: `d61336190c478c9884334f85433eea44e5fee6d0`.
- `device`: [Six samples reported a 128 MiB allocation. Swap usage and disk I/O counters stayed at zero.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/docs/IPADOS27-SLEEP-SWAP-20261122.md)
  Command: <code>Read the UkeLastLog system samples spanning display off, platform sleep and display wake.</code>. Revision: `485499268aba3362469e7baa5e5ee8bd15796bb0`.
- `host`: [The seven-repository integration builds the default 24A446 kernel, firmware and payload. Compressed FAT, matched GPU/trust inputs, two kernel parts and 44 text fixups passed readback. Hardware qualification is pending.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/docs/UPSTREAM-SEVEN-20261129.md)
  Command: <code>./unixnu build kernel; ./unixnu build payload; ./unixnu build firmware; ./unixnu bootimg --ramdisk none; release verify.py</code>. Revision: `f89e120454cfe2f01c7c46eb25a244956c015436`.

## Storage and root {#storage}

`device-verified`

Components: `ShengUfs`, `RamBlock`, `VirtioMmioBlock`, `VirtioMmioConsole`, `VerifiedRoot`.

### Hardware and dependencies

- UFS at 0x1d84000, UFS PHY and GCC clocks, the OEM LUN0 GPT, and separate APFS OS and SystemOS windows.
- Persistent Data uses RamBlock writeback. USB disks arrive through xHCI, USB Mass Storage and SCSI block commands.

### Configuration

- native-source-storage=1 and native-ufs-root=1 select ShengUfs and VerifiedRoot. The signed policy header travels with the kernel, and the hash tables are in the existing userdata layout.
- 24A446 MobileGestalt reports total capacity from the mounted Data volume.

### Procedure

- Check both root-window bounds and manifests before building. Boot the matched pair, open Files, and read and write a detachable USB disk.

### Development findings

- About formerly used the SystemOS-sized disk0 and reported 6 GB. A later device run reported 215 GB after the capacity fix.
- Files opened and the portable drive transferred data at the expected speed in earlier device testing. The disk took about a minute to appear.

### Completion criteria

- Verified roots mount, Data retains writes, Settings shows sensible capacity, and USB storage appears and transfers data in Files.

### Current limits

- Prior images supply the Files acceptance evidence. The roughly one-minute discovery delay still needs a timing breakdown.

### Next action

- Correlate SCSI enumeration, Files volume publication and the UI appearance time on one boot.

### Evidence

- `device`: [The historical LUN0 and partition O\_DIRECT readbacks agreed after the authorized header recovery, and the production reader matched the restored root header.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/docs/CPU-STALL-ROOT-PANIC-20261114.md)
  Command: <code>Read the restored userdata header on both the LUN and its partition with O_DIRECT; run the production RootLayout parser.</code>. Revision: `02757b828aeec889db09ad8f99daa5465c29ccd5`.
- `source`: [Historical Uke user test confirmed Files, USB drive I/O and the later 215 GB About value.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/docs/USB-DP-20261119.md)

## Display {#display}

`device-verified`

Components: `GopFramebuffer`, `NativeUfs`.

### Hardware and dependencies

- O82 3200×2136 dual-DSI panel, 120 Hz internal timing, two KTZ8866 backlight ICs, and the SM7675 DPU and DPTX0.
- Native iPadOS secondary framebuffer, IOAV and IOSurface bindings; USB-C DisplayPort Alt Mode and the sink EDID.

### Configuration

- In the opt-in uke-dp-xr10=1 route, CTL0 moves the internal left half to DMA1 and leaves the right half on VIG1. VIG0 feeds LM2/PP2/CTL2/INTF0 for DP.
- The measured external mode is HBR2 2560×1440 at 60 Hz. The iPadOS workspace is 1920×1080 points at 2×.

### Procedure

- Build the 24A446 legacy display archive and validate its native display ABI.
- Connect a sink, select Extend, check full-frame damage and counters, and repeat disconnect and reconnect.

### Development findings

- During a dual-output run, the panel scanned at 120 Hz and DP at 60 Hz while the measured external presentation rate fell from 35.5 to 22.0 frames/s.
- The owner confirmed both displays work after the VIG1 right-source and opaque mixer stage fix. The panel DMA1 handoff preserved all four measured pixel signatures.
- The prior full-damage image removed flicker and black blocks. Its log showed the 3840×2160 b3a8 compositor output at 12.15–12.99 new frames/s, with 73.8 ms median CPU frame preparation.
- The XR10 candidate maps the original color plane, uses QSEED for 3:2 scaling and CSC for XR10-to-SDR, and preserves producer fences and CTL latch retirement.

### Completion criteria

- Native extended desktop, correct levels and stable frames at the sink timing, with both internal panel halves intact and reliable reconnect.

### Current limits

- Dual-display output is device-observed on the split-stage image. Sustained cadence and a matched quiet-build performance comparison remain open.

### Next action

- Correlate each display presentation with its own IOSurface producer fence and CTL latch on a matched workload.

### Evidence

- `host`: [Host checks passed for HBR2 modes, full-frame geometry, XR10 scaling and display DMA ownership.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/docs/USB-DP-20261119.md)
  Command: <code>Run host-test.py, xr10-direct-host.cpp and verify.py from the XR10 candidate.</code>. Revision: `d61336190c478c9884334f85433eea44e5fee6d0`.
- `source`: [Matched pre-XR10 readback identifies 1440p wire timing, HiDPI geometry and CPU-copy throughput on vendor\_boot 9a0fc473220661d6c6a350ad3563da520ef7e060af11dab8801b36784017c7d9.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/docs/USB-DP-20261119.md)
- `device`: [The owner confirmed dual-screen output on vendor\_boot 93c30b07eb1b. Same-boot readback found four matching panel signatures before and after handoff.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/docs/USB-DP-20261119.md)
  Command: <code>Connect HDMI in Extend mode and compare DMA1, mixer and interface registers across the same-boot capture.</code>. Revision: `dd0e3ec0e882d2aa2d0acf976e14c88f3db643fd`.
- `host`: [The seven-repository integration builds the default 24A446 kernel, firmware and payload. Compressed FAT, matched GPU/trust inputs, two kernel parts and 44 text fixups passed readback. Hardware qualification is pending.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/docs/UPSTREAM-SEVEN-20261129.md)
  Command: <code>./unixnu build kernel; ./unixnu build payload; ./unixnu build firmware; ./unixnu bootimg --ramdisk none; release verify.py</code>. Revision: `f89e120454cfe2f01c7c46eb25a244956c015436`.

## Input {#input}

`device-verified`

Components: `ShengHidInput`, `ShengNovatekTouch`, `QcomGeniSpi`.

### Hardware and dependencies

- Novatek NT36532 on GENI SPI QUP0 SE4, GPIOs 16–19, GPIO54 IRQ, O82 firmware, and sheng HID transport.
- USB input uses IOUSBHostHIDDevice with the hub and composite-device classes.

### Configuration

- The split internal digitizer reports touch axes and contact IDs independently of keyboard/button reports. Native touch axes are 30480×20320.

### Procedure

- Check touchscreen reports, swipe through the iPadOS UI, then attach a keyboard and a mouse through the dock and test both.

### Development findings

- The upward swipe was accepted after the 24A446 transient-surface fix. The user later confirmed external keyboard and mouse input through the dock.

### Completion criteria

- Touch contacts reach BackBoard with the correct classification, and USB keyboards and mice work in the UI.

### Current limits

- Extended mixed HID tests and resume or rapid replug are separate device checks.

### Next action

- Exercise touch, mouse and keyboard together during repeat external-display reconnect.

### Evidence

- `device`: [The owner confirmed upward swipes no longer froze the UI on CRC 0485290E96ACC9B3.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/docs/PROGRESS.md)
  Command: <code>Record hardware swipe feedback for the archived CA surface-tracking release.</code>. Revision: `5ed46420025be331b51d98207ea6aa679faac9c7`.

## keyboard-cover {#keyboard-cover}

`host-verified`

### Hardware and dependencies

- Uke WN8030 at 0x4c on QUP0 SE3, GPIOs 12/13 for I2C, GPIOs 116/127/128/98 for IRQ/reset/status/sleep, and GPIOs 99/100 for the lid and tablet-mode Hall sensors.
- The stock Uke touchpad descriptor defines a 21-byte report and a 94 × 42 mm surface. The optional Uke RAM image comes from ODM firmware and is pinned in proprietary-files.txt.

### Configuration

- The 24A446 board ADT enables keyboard=1. The late input archive binds the keyboard-cover IOHIDDevice to the original IOHIDFamily ABI.
- One native HID device advertises the Keyboard, Touch Pad and Physical Finger collections used by SmartCoverServiceFilter.
- The HID Product string is Magic Keyboard. The compatibility identity uses 05ac:0450 from the 24A446 iPad Magic Keyboard keyboard personality. CoreBrightness uses the Keyboard Backlight usage and the level and fade-duration Feature elements.
- A separate built-in HID service publishes Apple Vendor Smart Cover ff00/29. The 24A446 BackBoard HES matcher accepts its ff09/02 keyboard-form sensor state. The internal Consumer Power source forwards PMIC button levels and a confirmed latched press from suspend.
- The ADT provides the Hall capability marker MobileGestalt checks at /buttons/function-button\_halleffect and the J820AP top-button geometry expected under /product/side-button-location.
- A narrowly matched IOKit personality attaches the stock IOHIDEventDriver to the built-in Smart Cover sensor. The probe publishes the sensor before powering the keyboard controller so BackBoard can query its initial state.
- The WN8030 decoder recognizes the stock keyboard sleep notification \(0x28\), backlight level feedback \(0x23\), and backlight command errors \(0xf0\). The driver records the feedback alongside the current CoreBrightness request.

### Procedure

- Run the WN8030 FIFO, keyboard, digitizer and RAM image host checks. Build the default kernel and payload, then check the archived symbols, generated ADT and matched boot image pair.
- Boot with the cover attached. Check typing, Fn, Caps Lock, pointer, clicks and multitouch gestures. Close, fold, detach and reattach the cover, then test suspend and wake.

### Development findings

- The Uke FIFO packs reports: consumer controls use a five-byte record and a three-byte HID report, while the touchpad uses three six-byte contacts. The iPadOS path reports palms as lifted and exposes the Uke surface dimensions.
- The controller uses 100 kHz I2C and runtime commands at 0x4c. ROM recovery requires the boot ID 0xc8 and uses only the pinned Uke RAM image.
- The owner confirmed typing, backlight, trackpad and reattachment on the first image. IORegistry showed the Magic Keyboard product string and the expected usage pairs. System recognition and lid behavior remained open.
- The OEM Hall configuration gives ADSP ownership of the two Hall GPIOs. The AP samples their raw levels and reports lid transitions to the power root domain. The owner confirmed that closing the cover blanks the panel. Logs captured one resume on the shared ADSP doorbell and a second cycle in which that line was masked after 1000 spurious interrupts and the power button resumed the device. The candidate samples the lid GPIO on the boot-core timer every 200 ms while the cover is closed. On opening it reports the clamshell state and requests user activity through the iPadOS power client.
- The owner repeated the test after short and long closures. Both lid-open samples resumed the CPU with lid=1 and no spurious interrupt, but the display lit only after the manual power key. The board now sends the existing display-dark guarded HID wake pulse for lid resumes as well as power-key resumes.
- A later boot confirmed that the simulated Consumer Power pulse reached the SpringBoard double-click path while the panel stayed off. The native cover candidate forwards the Hall state to BackBoard and keeps the boot-core GPIO wake handoff. The board applies no display or button-click policy to the cover.
- The native-input hardware run logged all six edges of a triple power press, but the first release triggered LockButton and Guided Access did not start. BackBoard failed to create the Smart Cover processor despite successful Hall HID reports. Its capability check led to the missing function-button\_halleffect marker. The keyboard trace also captured GENI command overrun and a 5.37-second controller reload. The candidate uses one sequencer command for buffered reads and attempts bus-only recovery first.
- On the next matched boot, MobileGestalt accepted the Hall capability marker and BackBoard reported no Smart Cover sensors. IORegistry showed an IOHIDInterface with no event driver on the Hall device. Two three-press sequences reached the kernel in full, with LockButton sleep starting about four milliseconds after each first release. The owner reported that keyboard stalls did not recur in this test window.
- On the second image the owner confirmed Magic Keyboard recognition and the native brightness slider. In the same boot, CoreBrightness identified PID 1104 and logged nonzero levels before the MCU reloaded RAM firmware. The worker now retries outputs independently, treats background FIFO polls as nonfatal, and follows the Uke one-shot attach power vote.
- With revision 667c67d the owner confirmed closing and opening the cover now control the display. Boot 7C25149F-DD77-490C-9EEB-9DD4D0E3413F showed a native IOHIDEventDriver on the Hall interface, one flap in BackBoard, and four successful close/open cycles handled by SpringBoard.
- On the same build the owner reported the keyboard backlight going dark after about five seconds with the display still on, then relighting about half a second after pressing a key. CoreBrightness read a 30-second keyboard idle dim setting. The matched reproduction window recorded no system keyboard brightness change or WN8030 reload.
- The stock HyperOS I2C keyboard service retries an unconfirmed backlight command after 50 ms and processes keyboard sleep and wake notifications. The stock kernel module uses a separate MCU power-management timer of 20 seconds with the display on.
- On revision 1ae6b05 the owner still saw a 4–5-second blackout. Boot AD9D433A-F16A-41D6-9BDB-2C6E719963A4 recorded the keyboard's awake message, an I2C level-100 write about 20 ms later, and matching level feedback about 17 ms after the write. The following capture contained no zero write, zero feedback, sleep transition or controller recovery. The stock WN8012 binary has a separate local-counter-dependent PWM update path.
- On image fb54fb7, boot 3A1A5C77-CE6C-4E0B-84B7-586676C38C3C, the owner reported a keyboard freeze that cleared after removing and reattaching the cover. The old HID event service stopped at removal and BackBoard matched the replacement within a second. The preceding log window showed no Hall transition, MCU reload or bus recovery. The I2C NACK occurred on the follow-up power request 12 seconds after reattachment.

### Completion criteria

- The owner sees Magic Keyboard, can use the native keyboard and trackpad, and observes correct input gating and service removal when closing, folding or detaching the cover.

### Current limits

- Keyboard input loss before physical reattachment, backlight duration while the display stays on, and the Guided Access triple-click are still open.

### Next action

- Compare the same cover under HyperOS or identify the cover firmware build before attributing the 4–5-second interval to a specific firmware branch. Continue tracing the native SpringBoard lock-button recognizer.

### Evidence

- `source`: [Host coverage for packed reports, detach flags, the Fn latch, last-contact palm rejection, runtime commands and RAM image encoding.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/package/tests/wn8030_host.c)
- `host`: [The composite HID descriptor, concurrent report submission, report sizes, feature access and output requests passed 2335 sanitizer-backed host checks. The default 24A446 kernel and payload passed a vendor\_boot round-trip with keyboard=1, the expected HID symbols and the pinned Uke RAM image.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/package/tests/keyboard_cover_host.cpp)
  Command: <code>CXX=clang++ python3 scripts/check-keyboard-cover-host.py; ./unixnu build kernel; ./unixnu build payload; inspect the packaged UEFI FAT, ADT and kernel</code>. Revision: `c4b7dc9d14269acc690602e376675c82e238d77c`.

## focus-pen-pro {#focus-pen-pro}

`device-verified`

Components: `NativeFocusPenPro`.

### Hardware and dependencies

- P81c system BLE bond, NT36532 pen frames, panel calibration and PMIC attachment status.

### Configuration

- The NativeFocusPenPro submodule is embedded by the Uke kernel recipe. The default iPadOS 27.0.1 board selects the qualified Pencil ADT options, prelink roots and pairing-card fixups. The build uses a matching signed Pencil runtime addon and owner trust bundle.

### Procedure

- Run the radio and stroke host tests from the driver checkout, then build the Uke kernel and signed runtime.

### Development findings

- The radio protocol and stroke tests run directly from the extracted component checkout. The owner reported no issues on the flashed split image.

### Completion criteria

- The extracted component resolves to its pinned checkout and supplies the native kernel and userspace sources. The rebuilt split image passed the owner's retest.

### Current limits

- The retest establishes the split-image baseline. First-time pairing, long-run reconnect, continuous roll and Find My are separate acceptance items.

### Next action

- Record individual pairing, reconnect and Pro feature results when they are tested.

### Evidence

- `host`: [The extracted FE11/FE12 radio regression and the C++ stroke regression both passed.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/docs/FOCUS-PEN-PRO-20261122.md)
  Command: <code>Compile and run Test/uke_pen_radio_host.c and Test/uke_pen_stroke_host.cpp from NativeFocusPenPro.</code>. Revision: `b946ec01745f4888020339f2137a634339b9443f`.
- `device`: [The owner reported no issues after retesting vendor\_boot 4f0527af845acad88 from the split component build.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/docs/FOCUS-PEN-PRO-20261122.md)
  Command: <code>Flash the matching boot and vendor_boot pair on Uke, set slot A, reboot and record the owner's retest.</code>. Revision: `b946ec01745f4888020339f2137a634339b9443f`.

## GPU {#gpu}

`device-verified`

Components: `Adreno740`, `AdrenoMetal`, `AdrenoFirmware`, `AdrenoPM4`, `ArmSmmu4K`, `Sm7675Platform`, `Sm8550Platform`, `AirNir`.

### Hardware and dependencies

- Adreno 732 gen7\_11\_0 \(0x43030b00\), gen71100 GMU firmware, SM7675 power and SMMU, the 24A446 ABI and pinned Metal-to-Vulkan/Turnip inputs.

### Configuration

- NativeAdreno per-process VM, mode-2 preemption, RPMh/GMU votes, AdrenoMetal runtime and owner trust cache. Use source pins in feeds.toml.

### Procedure

- Build the accelerator and matching GPU addon. Match the runtime lead-in ABI, submit frames, and verify fence progression before display latch.

### Development findings

- The previously accepted internal GPU release reached the desktop and rendered apps, icons and widgets. The dual-output dirty-region run on vendor\_boot 99861d4cc6b8 recorded 1450 exact producer fence latches on the panel and 1532 on DP. All 1395 independently matched writers used the fence that released the corresponding swap.
- The panel-only readback on vendor\_boot 17d170cbf39b recorded 110115 skipped GMEM tiles out of 361665 and a 17.04 ms median touch presentation interval. All 1802 independently matched writers used the corresponding fence.
- The follow-up encoding cleanup on vendor\_boot 4cbfb64b3d25 passed image assembly. A default build reproduced its kernel, boot arguments, GPU addon and trust inputs. Runtime performance of the follow-up image awaits verification.

### Completion criteria

- Accelerated apps and system UI present correctly with ordered fences and consistent full-frame output.

### Current limits

- Earlier internal renderer acceptance predates XR10 direct scanout. Sustained frame-time targets and multi-client recovery remain open.

### Next action

- Reduce panel encode backlog and large GMEM passes, then compare single-panel animation cadence with a matched workload.

### Evidence

- `device`: [Owner accepted the desktop, Settings, widgets and upward gestures on CRC 90B6BC701210D9DB.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/docs/GPU-IOS27.md)
  Command: <code>Inspect user-observation-success.json for that flashed image.</code>. Revision: `10a077a8b4de9b8333069089e808ab8ad2cba8bd`.
- `host`: [The seven-repository integration builds the default 24A446 kernel, firmware and payload. Compressed FAT, matched GPU/trust inputs, two kernel parts and 44 text fixups passed readback. Hardware qualification is pending.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/docs/UPSTREAM-SEVEN-20261129.md)
  Command: <code>./unixnu build kernel; ./unixnu build payload; ./unixnu build firmware; ./unixnu bootimg --ramdisk none; release verify.py</code>. Revision: `f89e120454cfe2f01c7c46eb25a244956c015436`.

## Network {#network}

`device-verified`

Components: `Sm7675Platform`, `Ath12kWifi`.

### Hardware and dependencies

- WCN6750 WPSS on AHB, PAS6, GLINK/QRTR/QMI and WLFW, with MSI/SMMU-backed DMA.

### Configuration

- WPSS at 0x9bb00000 and MSA at 0xa6400000. apps\_smmu SID 0x1400 mask 1, IOVA aperture 0xb0000000 plus 256 MiB. sheng WifiNet publishes en0 and Apple80211.

### Procedure

- Validate the firmware and board data, then check WLFW, scan, association, DHCP and TCP on an open and a protected AP.

### Development findings

- The current image restores the signed V4.9.7 supplicant matched by the existing signed launch cache and authorization record. The device owner confirmed Wi-Fi works again.
- The V4.9.7 baseline passed Settings Wi-Fi, open and password-protected association, DHCP and app/Safari access. Scan-result expiry uses the continuous clock.

### Completion criteria

- Settings lists Wi-Fi and en0 carries bidirectional traffic after association.

### Current limits

- Repeated cold boot, toggle, roaming, sleep/wake and long-run power remain separate checks.

### Next action

- Measure reconnect and network I/O while USB host and the external display are active.

### Evidence

- `device`: [A matched 879437D238BB23B0 capture showed six successful WMI scans, association, DHCP ACK and bidirectional TCP.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/docs/BACKLIGHT-PASS-WIFI-CONTROL-20261111.md)
  Command: <code>Read the same-boot log and read-only Data capture.</code>. Revision: `bdc9a9def4f21c8a4a438b46860882ab2933eb49`.
- `device`: [The owner confirmed Wi-Fi recovery on vendor\_boot b92e39d1aead. Host checks verified the exact accepted supplicant signature and the control protocol.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/docs/WIFI-WCN6750.md)
  Command: <code>Boot b92e39d1aead and test Wi-Fi while keeping the packaged launch cache and configuration.</code>. Revision: `dd0e3ec0e882d2aa2d0acf976e14c88f3db643fd`.

## bluetooth {#bluetooth}

`device-verified`

Components: `QcaBluetooth`.

### Hardware and dependencies

- Uke WCN6750, QUP1 SE2, the original BTFM firmware image and the 24A446 native Bluetooth daemon.

### Configuration

- The paired runtime uses GENI DMA at 3 Mbaud and publishes the controller through UART.SK. The paired image enables the driver with bluetooth=1. The ADT defaults detailed diagnostics off.

### Procedure

- Run the QcaBluetooth host checks and check-bluetooth-platform.py. Build the matched kernel, runtime and payload before device validation.

### Development findings

- The WCN6750 MBN and TLV fixtures passed, the native capability checks passed, and Apple libxpc and codesign accepted the merged cache.
- The owner confirmed enable, discovery, pairing and audio output on 9c012ce8e068. The same boot showed successful native service launches and connected data and audio pipes.

### Completion criteria

- Classic and LE pairing, reconnect after reboot, power toggle, A2DP, supported AirPods controls and Wi-Fi coexistence pass on the tablet.

### Current limits

- The accepted baseline covers the owner's accessory and the captured session. Reconnect after reboot, repeated toggles, separate LE and Classic tests, microphone, sleep and sustained Wi-Fi coexistence remain open. The quiet image has host evidence.

### Next action

- Confirm the quiet image on the tablet and test reconnection after reboot.

### Evidence

- `host`: [The Mac runner merged BlueTool policy into the accepted Wi-Fi cache and verified the resulting cache with Apple libxpc and codesign.](https://github.com/Allenwdk/UniXNU-uke/actions/runs/44644572925)
  Command: <code>Build Uke Bluetooth launchd cache</code>. Revision: `85953d31543238cf239238ffa9f2573acaa2dffa`.
- `host`: [ASan/UBSan fixtures exercise WCN6750 MBN, TLV fallback, a failed startup followed by retry, and the existing WCN7850 path.](https://github.com/Allenwdk/QcaBluetooth/tree/9243c3c8f50a667135fa857464eeebf0d62d7254)
  Command: <code>python3 tools/test-runtime.py</code>. Revision: `9243c3c8f50a667135fa857464eeebf0d62d7254`.
- `device`: [Image 9c012ce8e068 passed enable, discovery, pairing and audio output in the owner test. The matched log shows ready controller firmware, one observed launch per native job, UART.SK and AudioPipe. Revision identifies the controller component used.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/docs/BLUETOOTH-WCN6750.md)
  Command: <code>Boot 9c012ce8e068, enable Bluetooth in Settings, discover and pair an accessory, play audio and read the same-boot kernel log.</code>. Revision: `a84d7d3117af0e8d723ce7350d247fbec3939a25`.

## cellular {#cellular}

`not-applicable`

### Hardware and dependencies

- Xiaomi Pad 7 Wi-Fi board configuration.

### Configuration

- The Uke component set contains the WCN6750 Wi-Fi path and omits QcomBaseband.

### Procedure

- Confirm the product variant and component inventory before enabling any modem profile.

### Development findings

- The current Uke board configuration has no cellular modem target.

### Completion criteria

- Wi-Fi supplies the network interface for this board.

### Current limits

- The Wi-Fi-only SKU has no cellular SIM, RF or data-session support to validate.

### Next action

- Reassess only if a distinct cellular SKU is added.

### Evidence

Collect evidence using the next action.

## Audio {#audio}

`implemented`

### Hardware and dependencies

- Cliffs ADSP PAS1 and DTB PAS36, stock ADSP firmware, GLINK, QRTR, GPR, APM and the audio route source data.

### Configuration

- The staged adsp=2 battery=1 audio=1 profile queries APM readiness and shares firmware resources with battery service.

### Procedure

- Run python3 scripts/check-uke-dsp-host.py. Boot the staged candidate and record UKE ADSP and UKE AUDIO lines.

### Development findings

- The shared display and battery archive links the quiet DP diagnostic policy for Alt Mode notifications.
- Device captures reached ADSP, GLINK and APM readiness. Audio mode 1 is a control-path readiness check.

### Completion criteria

- The DSP boots, APM replies, and separate playback and capture tests pass on actual endpoints.

### Current limits

- Codec endpoints, playback and capture routes remain open.

### Next action

- Map codec, clocks and route endpoints to reachable audio firmware services.

### Evidence

- `source`: [ADSP, GLINK and APM bring-up history and route scope.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/docs/DSP-AUDIO-POWER.md)

## Power {#power}

`device-verified`

Components: `Adreno740`, `AppleKeyStoreState`.

### Hardware and dependencies

- RPMh and AOSS clocks and regulators, PMIC GLINK battery service, UCSI connector state, and the dual KTZ8866 backlight.

### Configuration

- Use sheng-pmgr=2 and the shared battery event path. Software key-state reports no passcode with sheng-aks-sls=3 for pairing. USB and backlight serialize their shared GENI SE0 access.
- The iPadOS 27 ADT enables platform sleep with a 60-second maintenance wake. XNU sleep stays gated until the platform wake source is ready.

### Procedure

- With the power profile selected, capture battery percentage, charge status and cable transitions together with regulator, timeout and display reports.

### Development findings

- The shared PMIC GLINK Alt Mode notifications use the quiet DP diagnostic policy while retaining the same role and power handling.
- The user verified battery percent and charge UI on D4EFA944BD2B2081. The subsequent battery service handles field timeouts independently.
- Both power-key wakes in the captured sleep trace brought the display up. The maintenance wake kept the display off, then the device went back to sleep. The user confirmed lock-screen auto-blanking after about five seconds with noncellular CommCenter enabled.
- A lid-induced suspend uses the boot-core timer to read the Hall GPIO, while the power key retains its existing interrupt wake route.
- The native Smart Cover candidate replaces the trial lid-to-power pulse with the BackBoard HES input service. Physical power presses are forwarded independently of display state and system click timing.

### Completion criteria

- Battery status and charger state follow the hardware while repeated attach events and backlight control remain responsive.

### Current limits

- Reported battery acceptance concerns basic UI. Charge accuracy, long-duration dock behavior and prolonged suspend beyond the 60-second maintenance policy remain open.

### Next action

- Measure charge units and power-role transitions through detach and reattach.

### Evidence

- `device`: [User confirmed battery percentage and charging indication on D4EFA944BD2B2081.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/docs/DSP-AUDIO-POWER.md)
  Command: <code>Observe the battery percentage and charging icon with the staged image booted.</code>. Revision: `4eb1665f9295f00d815c31ac847fb265c45b7766`.
- `device`: [Two power-key wakes and an automatic maintenance wake were captured in one boot. Auto-blanking was confirmed on the subsequent CommCenter image.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/docs/IPADOS27-SLEEP-SWAP-20261122.md)
  Command: <code>Correlate the UkeLastLog platform-sleep, button and display events, then observe the lock screen on the CommCenter image.</code>. Revision: `2656b1355bce153c9b28de7aa0c4b98adccd5e7d`.

## usb {#usb}

`host-verified`

Components: `QcomDwc3`, `Sm7675Platform`, `ArmCpu`.

### Hardware and dependencies

- SM7675 DWC3/xHCI, QMP USB3/DP PHY, WCD939x USB2 switch/eUSB2 repeater, PMIC GLINK UCSI and shared GENI SE0.

### Configuration

- Use QcomDwc3 from feeds.toml and the 24A446 xDCI/xHCI ABI anchors. The device patch stack brings up native USB host, hub, HID and mass-storage classes.

### Procedure

- Build the 24A446 ABI shim and run the controller UCSI and board role/link host tests. Test keyboard, mouse and USB storage through the dock, then exercise USB-C orientation and Alt Mode.

### Development findings

- Routine DP Alt Mode and training diagnostics default to off. Link failures still report their errors.
- UCSI negotiates connector data role, retrieves alternate modes and handles DisplayPort HPD. Hubs, keyboard, mouse and drive transfer were accepted on earlier device builds.

### Completion criteria

- USB peripherals enumerate under their correct class, drive I/O succeeds, and Alt Mode retains USB support when the negotiated lane assignment allows it.

### Current limits

- Current matrix coverage does not include every dock, cable, orientation, drive filesystem or peripheral pairing behavior.

### Next action

- Measure mount latency and repeated dock reconnect with host and DP active.

### Evidence

- `host`: [Controller UCSI, board Alt Mode and HBR2 link-policy tests passed.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/docs/USB-DP-20261119.md)
  Command: <code>clang++ -std=c++17 -I. tests/ucsi_host.cpp -o ucsi-host &amp;&amp; ./ucsi-host; run the Uke XR10 candidate host-test.py</code>. Revision: `d61336190c478c9884334f85433eea44e5fee6d0`.

## Image assembly {#packaging}

`host-verified`

Components: `DarwinBoot`, `XnuPrelink`, `VerifiedRoot`.

### Hardware and dependencies

- 24A446 IPSW, XNU 12377.121.6, the matched Apple RELEASE/LTO reference, generated 24A446 ADT, owner trust cache and OEM boot assets.

### Configuration

- 160 MiB raw FAT with UEFI compression and Android v4 vendor\_boot. Preserve the OEM DTB, vendor table and bootconfig. Keep boot arguments within the 1000-byte Android limit.

### Procedure

- Run ./unixnu build kernel and ./unixnu build payload from the core checkout. Package boot and vendor\_boot together and round-trip unpack the vendor payload.

### Development findings

- The latest image replaced only the add-on supplicant with the verified V4.9.7 file. Boot image, kernel, ADT, arguments, trust cache and GPU contents match the quiet DP base.
- The XR10 package used 984 bytes of boot arguments and added zero unresolved prelink bindings. The two-slot boot pair was written successfully.
- CI resolves the XNU revision and four-layer patch order through UniXNU. All 149 patches applied on a clean XNU 12377.121.6 checkout.

### Completion criteria

- Validated boot and vendor images fit the destination partitions and the boot chain hands off a matching payload.

### Current limits

- The owner confirmed Wi-Fi operation on the repack. Host artifact verification and the device observation cover different parts of the release.

### Next action

- Keep the signed Wi-Fi service paired with its launch cache in future addon builds.

### Evidence

- `host`: [Formal kernel and payload builds and the vendor\_boot payload round trip passed for c0a6f7ec9315.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/docs/USB-DP-20261119.md)
  Command: <code>./unixnu build kernel &amp;&amp; ./unixnu build payload; release verify.py</code>. Revision: `d61336190c478c9884334f85433eea44e5fee6d0`.
- `host`: [All 149 resolved patches applied to clean XNU 12377.121.6 at ac9718fb1af618d5ce8678d0dc6e8a58f252216f.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/docs/USB-DP-20261119.md)
  Command: <code>bash scripts/check-xnu-patch-set.sh</code>. Revision: `380cfbf686f41ae2a2ebf44835ce541a10241bcd`.
- `host`: [The seven-repository integration builds the default 24A446 kernel, firmware and payload. Compressed FAT, matched GPU/trust inputs, two kernel parts and 44 text fixups passed readback. Hardware qualification is pending.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/docs/UPSTREAM-SEVEN-20261129.md)
  Command: <code>./unixnu build kernel; ./unixnu build payload; ./unixnu build firmware; ./unixnu bootimg --ramdisk none; release verify.py</code>. Revision: `f89e120454cfe2f01c7c46eb25a244956c015436`.

## Diagnostics {#diagnostics}

`host-verified`

Components: `AppleKeyStoreState`, `XnuPrelink`.

### Hardware and dependencies

- Persistent UKELLOG1 ring, panic screen, boot progress, and DXE previous-panic readout.

### Configuration

- Select sheng-log=1 for persistent logs. Correlate display HPD, EDID, fence, latch, IOSurface and display sink status within the same boot.

### Procedure

- Capture the persistent ring through read-only Recovery, select the fresh boot UUID, and symbolize against the exact linked kernel.

### Development findings

- Same-boot records from the split-panel image isolated GPU fence waits from link timing. Normal DP operation avoids periodic receiver and pixel-signature sampling.
- The ring includes older boots. Image-matched backtraces and CRC-valid sequence filtering are needed before associating a panic or performance sample with a trial.

### Completion criteria

- A single boot has a usable event sequence and exact kernel and boot-image identity.

### Current limits

- The split-panel image has a same-boot trace. The quiet image defaults to bounded operational logging and retains the opt-in capture mode.

### Next action

- Collect the next same-boot trace if XR10 cadence, levels or reconnect behavior fail.

### Evidence

- `host`: [XR10 image verification confirmed that DP sink status, CRC, display latch and frame counters are linked.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/docs/USB-DP-20261119.md)
  Command: <code>./unixnu build kernel &amp;&amp; ./unixnu build payload; release verify.py</code>. Revision: `d61336190c478c9884334f85433eea44e5fee6d0`.
- `host`: [The seven-repository integration builds the default 24A446 kernel, firmware and payload. Compressed FAT, matched GPU/trust inputs, two kernel parts and 44 text fixups passed readback. Hardware qualification is pending.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/docs/UPSTREAM-SEVEN-20261129.md)
  Command: <code>./unixnu build kernel; ./unixnu build payload; ./unixnu build firmware; ./unixnu bootimg --ramdisk none; release verify.py</code>. Revision: `f89e120454cfe2f01c7c46eb25a244956c015436`.

## video {#video}

`device-verified`

Components: `QcomIris`, `Sm7675Platform`, `ArmSmmu4K`, `XnuPrelink`.

### Hardware and dependencies

- Sheng b9223ad, the Cliffs live device tree, Uke Linux Iris33 source and the original 24A446 system cache.
- The 2331336-byte signed vpu30\_2v.mbn from OS4.0.4.0.XOZCNXM in the private cache. board.toml pins its SHA-256.

### Configuration

- The default archive includes the Iris driver and firmware. uke-video=0 selects the system codecs. Modes 1, 2 and 3 select HFI diagnostics, decode, and encode plus decode during bring-up.

### Procedure

- Run the QcomIris and Cliffs board host checks, then build the standard kernel and payload.
- On Uke, check the PAS and HFI startup and shutdown log before enabling the VideoToolbox service.

### Development findings

- The standard kernel prelinks with separate RX, R and RW board driver mappings. The retained kext closure and existing unresolved references match the 24A446 wallpaper-preview baseline.
- The host tests exercised the Cliffs reset sequence, device IOVA mapping, HFI state and buffers, H.264 and HEVC encoder queues, EOS and the VideoToolbox property-list bounds.

### Completion criteria

- The Uke PAS/HFI self-test passed. Probe 1.4 passed all eight VideoToolbox cases. Same-boot Iris counters matched 3150 decoded and 300 encoded frames.

### Current limits

- The six decoder cases all used rebuilt format descriptions after the original sample descriptions returned -12902. Per-frame pixel and colour comparison, seek, resolution changes, concurrency, sleep/wake, fallback and automatic selection in playback, export and wallpaper remain pending. The stable default remains uke-video=0.

### Next action

- Replay the 1440x2300 H.264 recording in Photos with live GPU ownership of video IOSurface imports. Pair the Iris counters, ImageQueue presentation, and BackBoard import statistics.
- Measure Bilibili playback stutter on the sample-buffer renderer and verify fullscreen and picture in picture.

### Evidence

- `host`: [Host checks, arm64e compilation, fileset prelink and standard payload build passed.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/drivers/QcomIris/tools/check.sh)
  Command: <code>ARM_SMMU_4K_DIR=&lt;core&gt;/kits/ArmSmmu4K sh drivers/QcomIris/tools/check.sh and ./unixnu build kernel and ./unixnu build payload</code>. Revision: `8ba03b0142ed9b29de965f03bf694db23b2a2496`.
- `device`: [The user reached the desktop on 24A446. Boot 774571E1-704C-4C51-9232-1A9E41F3D811 recorded UKE Iris stage -2 error -22 at the apps SMMU domain. The old aperture was 0xd0000 bytes. The live Uke device tree supplies 0x100000 bytes.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/package/UkeVideoProbe.cpp)
  Command: <code>Read /chosen and idevicesyslog archive over USB after the mode-1 image boots.</code>. Revision: `8ba03b0142ed9b29de965f03bf694db23b2a2496`.
- `device`: [The user reported a panic in the 1 MiB aperture candidate. CRC-checked boot log records show PAS 9 INIT\_IMAGE and MEM\_SETUP returning zero before firmware authentication. The source now stages the segments with the same aligned volatile stores as ADSP and WPSS.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/package/UkeVideoProbe.cpp)
  Command: <code>Read the last 8192 4 KiB blocks of userdata in TWRP and decode UKELLOG1.</code>. Revision: `acfb0fba331694e4f6d5a2d3262650d741a756f1`.
- `device`: [The aligned-store image reached the desktop. Boot ECC501D7-E842-4781-AF69-A568FBADE908 on kernel AA34E65E-1728-3654-8C94-C017776080FD staged all 15 segments and passed PAS authentication, HFI initialization and shutdown.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/package/UkeVideoProbe.cpp)
  Command: <code>Read /chosen and the current unified log archive over USB after booting mode 1.</code>. Revision: `b0e1b454b1c45b6de1427e6411c03cdfa4b15267`.
- `device`: [The owner reported eight failures. Boot D4F5401A-D78E-4999-8F75-9A2BAD1BDC5E passed the Iris self-test, then the H.264 encoder received an HFI\_CMD\_START error on bitstream port 1 before submitting any frames. The retained logs contained no Iris decoder start or per-clip application statuses.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/package/tests/uke_iris_vt_probe.m)
  Command: <code>Run the full test app and read UKELLOG1 and persisted unified logs over TWRP without writing userdata.</code>. Revision: `cefe96d9922aab8574d433b5ca2cf68cda78c102`.
- `device`: [Boot 9F8D2222-1FCD-4BA2-A1D6-A94779EE94D6 passed firmware bring-up. Both encoder sessions reported hardware use. The guest received -12902 setting ExpectedFrameRate to 30 after stream startup. Six decoder cases returned -12902 before submitting frames and the kernel did not record decoder enumeration.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/drivers/QcomIris/kernel/VtHost.cpp)
  Command: <code>Run all eight cases in probe 1.1 and read its Documents result file and the USB unified log archive.</code>. Revision: `4a9608486e4acaa40e57f582128ae3f9e0a07041`.
- `device`: [Boot A653C6DA-8DA6-47E3-9395-0E10A85B8ED0 completed 16 of 150 H.264 frames in hardware and the app read back all 16 in software. Drain and resume requeued an output buffer still attached in firmware and triggered vbuffer.c:690. The bridge then refused HEVC encoder creation. All 24 decoder creation attempts returned -12902 before input. The kernel continued logging after the Iris assertion and recovery pstore was empty.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/drivers/QcomIris/kernel/IrisMedia.cpp)
  Command: <code>Read the UKELLOG1 tail and probe 1.2 Documents report through TWRP with read-only userdata access.</code>. Revision: `3e2dbcac529989acfa4deefc26fc9f5a26c4c41a`.
- `host`: [Drain/resume regression checks prove that capture buffers still owned by firmware are never resubmitted, and that the encoder resumes through one acknowledged RAW command. The standard build keeps both codec paths and the pinned Iris firmware. Hardware qualification of this revision is pending.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/drivers/QcomIris/tools/check.sh)
  Command: <code>ARM_SMMU_4K_DIR=&lt;core&gt;/kits/ArmSmmu4K sh drivers/QcomIris/tools/check.sh and ./unixnu build kernel and ./unixnu build payload</code>. Revision: `0d21d79b4d1ec1610473a84c3ef7f155d38c3c5e`.
- `device`: [Boot FE6F2AD0-C924-45F6-99F0-0A81E6A1E027 confirmed both encoders submitted and completed 150 frames with no Iris failure. The app read back all frames in software but did not get a keyframe at the requested timestamp. All four HEVC decoder starts failed with -12909 because their hvcC payloads carried over 2 KiB of SEI. Both H.264 sessions opened on Iris with the rebuilt description, but videocodecd rejected the samples with -12916 before hardware submission.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/package/tests/uke_iris_vt_probe.m)
  Command: <code>Run the complete probe 1.3 test after flashing the buffer-ownership image.</code>. Revision: `0d21d79b4d1ec1610473a84c3ef7f155d38c3c5e`.
- `host`: [The wire test accepts the 24A446 EncoderForceKeyframe dictionary and a Main10 configuration carrying a 2317-byte SEI. Probe 1.4 cross-compiles and the packed image reads back with kernel UUID BB3ECC68-8060-39A1-A88E-FC4842EC497C.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/drivers/QcomIris/tests/wire_host.cpp)
  Command: <code>Run drivers/QcomIris/tools/check.sh, then ./unixnu build kernel and ./unixnu build payload and verify the packed mode-3 image.</code>. Revision: `80050672cad9550818bdbf70fee5ba613f5bb327`.
- `device`: [Boot A675B389-8A26-4052-B1A0-B070CA6EECF2 on kernel BB3ECC68-8060-39A1-A88E-FC4842EC497C passed H.264 High/B-frame and HEVC Main and Main10 decode at 1080p30 and 4K30. Each 4K clip completed all 900 frames. The NV12 and P010 outputs matched the requested formats. Both 1080p30 hardware encoders completed and software-readback verified 150 frames each and hit the forced keyframe. All eight Iris sessions showed submitted equal to completed and zero session failures.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/package/tests/uke_iris_vt_probe.m)
  Command: <code>Run probe 1.4 on the mode-3 frame-compatibility image, then read Documents/iris-results.txt and the same-boot unified log over USB.</code>. Revision: `80050672cad9550818bdbf70fee5ba613f5bb327`.
- `device`: [Boot A675B389-8A26-4052-B1A0-B070CA6EECF2 decoded 845 and 553 H.264 frames for the Bilibili client. The owner saw black video. Decoder surface requests timed out or failed to import during the playback trials. For screen recording, backboardd logged failed main-layer copies. The uncompressed 3200x2136 capture delivered zero source frames after 95 and 200 writeback requests, and ReplayKit returned -5833 before Iris encoder creation.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/drivers/QcomIris/kernel/VtHost.cpp)
  Command: <code>Read the unified log from the user's Bilibili playback and two Control Center screen-recording attempts.</code>. Revision: `80050672cad9550818bdbf70fee5ba613f5bb327`.
- `device`: [On boot 7557AA40-42FB-4B5F-A7F9-A2DED461A918 with kernel 7F9D381A-2F77-3242-AD14-F58740090585, the player remained black. The reproduced 720p H.264 session used six direct IOSurfaces, and Iris and VideoToolbox both recorded 872 completed frames, zero dropped frames and zero session failures.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/drivers/QcomIris/kernel/VtHost.cpp)
  Command: <code>Reproduce Bilibili playback on the surface-lifecycle image while collecting a USB syslog and a matching unified log archive.</code>. Revision: `21fbcde8df3f3ce73f6d1aaafbdaa4e806e2de70`.
- `host`: [The original fileset confirms selectors 2 and 3 use a 12-byte input and 0xc68-byte and 4-byte outputs, respectively. Direct Iris capture now acquires write access before queueing the surface and releases it after cache maintenance before Demt. Host tests and image readback passed on kernel 52F8A970-B6AC-3D26-9CFC-9ED9B25FA3D2. On-device playback verification is pending.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/drivers/QcomIris/kernel/VtHost.cpp)
  Command: <code>Check 24A446 IOSurface structure method dispatch and write unlock, run the Iris host tests and standard builds, and read back the mode-3 image.</code>. Revision: `4ffc65b1b569bc4c00f9e98fff3553a2e0fffca6`.
- `device`: [Boot 801D1AB2-74F2-4BEC-B909-9F8FA309966C on kernel 52F8A970-B6AC-3D26-9CFC-9ED9B25FA3D2 still showed black video. The captured session selected Iris hardware for 1280x720 H.264 and acquired six direct IOSurfaces without logged write-lock or unlock errors. The archive did not contain a session-end counter.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/drivers/QcomIris/kernel/VtHost.cpp)
  Command: <code>Play the same Bilibili clip on the IOSurface write-completion image and collect a USB unified log archive.</code>. Revision: `4ffc65b1b569bc4c00f9e98fff3553a2e0fffca6`.
- `host`: [The image with synchronous AVC copied output through 1920x1080 passed the host checks and packed image readback. The owner rejected the extra per-frame copy. The change was reverted before flashing kernel D7C48890-F046-3B96-9C8F-E81A45BF107E.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/drivers/QcomIris/kernel/VtHost.cpp)
  Command: <code>Run the Iris host checks and the standard kernel and payload builds, then verify the packed mode-3 image.</code>. Revision: `4ffa20695974cd16e5101f787794f3f5531691b4`.
- `host`: [The decoder advertises MetalCompatibility when creating the IOSurface pool and retains direct DMA. Video diagnostics sample luma before delivering two AVC frames. Host checks and image readback passed on kernel 7893984F-DD97-391D-AC73-C8E7DBFDDF1C.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/drivers/QcomIris/kernel/VtHost.cpp)
  Command: <code>Check the 24A446 CoreVideo key and reproduced NV12 firmware configuration, run host and standard build checks, and read back the mode-3 image.</code>. Revision: `5ee90bf9d98d26871712ce8e2e2ed7559292db32`.
- `device`: [The owner still saw black video on boot E1120CC6-E429-480C-8013-F321F4327E00, kernel 7893984F-DD97-391D-AC73-C8E7DBFDDF1C. The 720p H.264 playback session used six direct NV12 surfaces with 1280-byte rows. The 16 luma samples each from output frames 0 and 30 ranged from 53 to 129 and 49 to 129 respectively before delivery.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/drivers/QcomIris/kernel/VtHost.cpp)
  Command: <code>Play Bilibili on the Metal-compatible IOSurface image and collect the same-boot USB unified log archive.</code>. Revision: `5ee90bf9d98d26871712ce8e2e2ed7559292db32`.
- `device`: [Both R8 and RG8 passed CoreVideo texture creation and direct Metal texture creation on synthetic NV12 IOSurfaces at plane row pitches of 1280 and 1536 bytes. The read-only IOSurface device query was 512 bytes. The separate 720p H.264 diagnostic returned -12902 after session creation and yielded zero frames for texture inspection.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/drivers/QcomIris/kernel/VtHost.cpp)
  Command: <code>Run Iris Plane Probe 1.0 on the same boot and read the displayed results.</code>. Revision: `5ee90bf9d98d26871712ce8e2e2ed7559292db32`.
- `device`: [The 720p synchronous, 720p asynchronous and 1080p asynchronous hardware H.264 cases each delivered all 23 submitted frames. CoreVideo and direct Metal imported both NV12 planes from a decoded frame in each case. GPU readback matched the CPU samples byte for byte. The two sampled 720p plane hashes matched software decoding. The owner still saw black video with danmaku disabled, and videocodecd recorded a hardware avc1 session for the Bilibili process during that trial.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/drivers/QcomIris/kernel/VtHost.cpp)
  Command: <code>Run Iris Plane Probe 1.1 and replay the Bilibili clip with danmaku disabled on boot E1120CC6-E429-480C-8013-F321F4327E00.</code>. Revision: `5ee90bf9d98d26871712ce8e2e2ed7559292db32`.
- `device`: [Boot E1120CC6-E429-480C-8013-F321F4327E00 reported -12910 when starting Iris for the 1440x2300 AVC recording. The fallback session reported 191 decoded and 732 dropped frames, accounting for all 923 frames of the 62.82 FPS source. The owner reported low frame rate and intermittent black flashes.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/drivers/QcomIris/kernel/IrisMedia.cpp)
  Command: <code>Play the 1440x2300 AVC recording in Photos and pair the VideoToolbox rejection and decoder totals to the source frame count.</code>. Revision: `5ee90bf9d98d26871712ce8e2e2ed7559292db32`.
- `host`: [Cliffs now applies its 4096-pixel per-axis limit and 34560-macroblock frame budget in either orientation. The AVC output path delivers all decoded frames at source cadence. Size and NV12 buffer checks, the standard builds, and the paired image readback passed on kernel 513625ED-ECCB-3684-9452-1C21088CD8C8. Live Photos playback is pending.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/drivers/QcomIris/tests/media_host.cpp)
  Command: <code>Run the QcomIris host checks, ./unixnu build kernel and ./unixnu build payload, and read back the mode-3 image.</code>. Revision: `b76ad2684e59d65e927178c6e45e75ac3ce04b45`.
- `device`: [The owner saw playback with stutter and a decode error. On boot B529FB08-3A36-4F96-9EBE-6CEBF261831E, IOSurface creation returned kIOReturnNoMemory and CoreVideo returned -6662. VideoToolbox reported 152 decoded and 771 dropped frames, then timed out waiting for the replacement +dec reply. Two further runs showed 135/788 and 157/766 decoded/dropped.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/drivers/QcomIris/kernel/VtHost.cpp)
  Command: <code>Replay the original portrait recording in Photos on the portrait image and collect videocodecd and kernel logs.</code>. Revision: `b76ad2684e59d65e927178c6e45e75ac3ce04b45`.
- `host`: [The decoder caps the IOSurface lookup cache at eight references and retires a completed CAPTURE DMA mapping before the surface becomes evictable. The host test rejects releasing a firmware-owned slot and covers reuse after completion. Mode-3 kernel 4A3FEF9B-B77B-3A5F-886E-BB8E6A6282CF passed image readback. Live Photos playback is pending.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/drivers/QcomIris/tests/media_host.cpp)
  Command: <code>Verify 24A446 IOSurface selector 1, run Iris host checks and the standard kernel and payload builds, and read back the mode-3 image.</code>. Revision: `e9366e4a738df9241baea7ce56200f01d5e0f6de`.
- `device`: [On boot E5ED8BD5-4E7E-4247-A7BE-7E222182922F, Iris used five direct surfaces for 1440x2300 AVC. Once the decoder needed a cache eviction, the created-surface release method returned kIOReturnBadArgument and prevented replacement buffers from queueing. One Iris session submitted 15 and completed 9 with no HFI session failure. Subsequent dfrm calls timed out. Logs also show the preview session closed before the first dfrm, and an attempted drain before CAPTURE setup.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/drivers/QcomIris/kernel/VtHost.cpp)
  Command: <code>Inspect the same-boot Photos decoder and IOSurface output logs after the owner reproduced the first-frame stall.</code>. Revision: `e9366e4a738df9241baea7ce56200f01d5e0f6de`.
- `host`: [IOSurface.framework calls trap index 4 to release looked-up surfaces. Both 24A446 kernel trap tables route index 4 to the handler that clears the ID-indexed lookup. Photos preroll finishing now preserves the session, and drain waits for CAPTURE setup. Mode-3 kernel 628E5C73-794A-3E7B-A82A-7F5EA6BCE70E passed image readback. Live playback is pending.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/drivers/QcomIris/kernel/VtHost.cpp)
  Command: <code>Verify the 24A446 IOSurface framework and kernel trap tables, run the Iris host checks and standard builds, and read back the mode-3 image.</code>. Revision: `041af5c4a1d8313ea2ecd21741b736b4b9882afb`.
- `device`: [On boot 7170E8EA-8536-481E-A466-A6CAE5A39B3C, four full passes completed 922, 923, 922 and 923 frames from 923 submissions apiece, with five direct surfaces and zero HFI session failures. In one six-second window, the ImageQueue recorded 396 enqueued and 52 displayed frames. BackBoard reported 265 strongly cached imports occupying 1479 MiB and had logged host remap status 3 \(KERN\_NO\_SPACE\).](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/drivers/QcomIris/kernel/VtHost.cpp)
  Command: <code>Pair the Photos Iris, VideoToolbox, ImageQueue and BackBoard counters after the owner reported a delayed stall.</code>. Revision: `041af5c4a1d8313ea2ecd21741b736b4b9882afb`.
- `host`: [AdrenoMetal 61ec746 changes iPadOS render-server NV12 and P010 imports to weak reuse and associates IOSurface use counts with the GPU import lifetime. The signed plugin UUID is 365D43F3-60BD-3EC3-8420-2B06258C93DF. The rebuilt image carries the same kernel, firmware, Turnip and Rust bridge as the previous playback image. Photo playback and GPU import residency are pending on hardware.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/drivers/QcomIris/kernel/VtHost.cpp)
  Command: <code>Build the iPadOS AdrenoMetal frontend, verify the signed plugin and matched owner trust bundle, and read back the mode-3 image.</code>. Revision: `041af5c4a1d8313ea2ecd21741b736b4b9882afb`.
- `device`: [On boot BDB6C031-E31C-442B-8511-01C80A28708E, the owner saw black video with audio for both AVC runs and confirmed earlier software playback also showed black video. Iris and VideoToolbox completed 7946 and 381 frames with zero drops. IJK selected bgrOffscreen, which uses OpenGL ES 2 and a CoreVideo GL texture cache. AVKit reported NaN content dimensions during picture-in-picture startup.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/drivers/QcomIris/kernel/VtHost.cpp)
  Command: <code>Pair Bilibili's USB unified log and the app's BLog during a replay and picture-in-picture attempt.</code>. Revision: `041af5c4a1d8313ea2ecd21741b736b4b9882afb`.
- `device`: [On the same boot, AppSync re-signed and upgraded Bilibili 9.21.0. PID 2511 opened an AVC hardware decoding session and AVSampleBufferVideoRenderer reported its first frame enqueued. The owner reported visible video with stutter. The USB log connection stopped before the final decode and display queue counters were collected.](https://github.com/Allenwdk/UniXNU-uke/blob/e9a44d499e5ae43f64bc96fd6bc62a042ea3e7d4/scripts/patch-bilibili-sample-buffer.py)
  Command: <code>Upgrade Bilibili through AppSync, replay the clip, and pair the user observation with videocodecd and AVSampleBufferVideoRenderer logs.</code>. Revision: `89d20f34431450ec36db7b0df2d7ce22062502e4`.

</div>
