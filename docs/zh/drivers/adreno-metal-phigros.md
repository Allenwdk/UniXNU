# Phigros 进入谱面卡死：命令缓冲调度锁环

状态：**等待环已修复，主机回归及实机打歌验收通过**。2026-11-28 用户确认 `c476d443952e` 镜像“打歌完全没问题了”。设备为 Xiaomi Pad 7（Uke / SM7675），iPadOS 27.0.1（24A446），Phigros 4.0.4（build 3）。


## 当前修复与上游提交

2026-11-29 上游整合后再次卡死：`m2v-complete` 堵在 `disown` 的 `@synchronized(self)`，Unity 渲染线程等待 `nmb_command_buffer_wait`。匹配插件 UUID 的 dSYM 将 `disown + 324` 定位到表面列表交换行；上游 `397283c` 为该列表新增了公开对象锁，空列表也会触发。

| 项目 | 结果 |
| --- | --- |
| 修复 | AdrenoMetal `732ee4e` 为表面列表使用私有互斥锁，引用与使用计数在锁外释放 |
| 主机对照 | 实际 `disown` 旧源空／非空列表均阻塞；修复后完成，表面引用配平，重复清理通过 |
| 构建 | iOS27 插件 PAC／4 KiB 签名、默认 kernel／payload、镜像回读通过 |
| 实机 | `8b6bf1f1a26f` 已部署，用户确认“没问题了” |
| 上游 | [PR #79](https://github.com/UniXNU/AdrenoMetal/pull/79) 基于 main `a4f768f` 同时移植回调私锁与表面列表私锁，保留上游失败回调语义 |

工作区证据为 `uke-artifacts/evidence/2026-11-29-phigros-upstream-regression/`，产物及验收为 `uke-artifacts/releases/2026-11-29-uke-phigros-retirement-lock/`。下文保留首次调度回调锁环的分析。

## 等待链

```mermaid
flowchart TD
    Main[Unity 主线程：等待信号量] --> Gfx[UnityGfxDeviceWorker：waitUntilCompleted]
    Gfx --> Done[等待 runtime 命令缓冲完成]
    Done --> Schedule[m2v-submit：didSchedule 回调须返回]
    Schedule --> Lock[objc_sync_enter：等待命令缓冲对象锁]
    Lock --> Gfx
    Main --> Watchdog[切到后台后 scene-update 超过 10 秒]
    Watchdog --> Kill[FrontBoard 以 0x8BADF00D 结束应用]
```

故障点在 AdrenoMetal 命令缓冲前端与应用持锁等待的交互。调度回调获取公开命令缓冲对象的 `@synchronized(self)` 锁；Unity 渲染线程持有该锁并同步等待命令完成。回调无法返回，命令缓冲无法完成，渲染线程持续持锁等待。看门狗记录的是随后后台场景更新超时。

## 实机证据

证据目录：2026-11-28-phigros-hang（工作区 `uke-artifacts/evidence/2026-11-28-phigros-hang/`）。报告中的时间保留设备原值；设备时钟存在回退，按启动 UUID 区分各次启动。

| 报告时间（设备 UTC+8） | PID | 启动 UUID | 关键事实 |
| --- | --- | --- | --- |
| 2026-11-15 06:09:30 | 472 | `A15DBE84-DABA-4AB8-BC04-E1D74759492F` | 栈快照：`m2v-submit` 6211 被 `UnityGfxDeviceWorker` 6217 持有的 unfair lock 阻塞；渲染线程等待条件变量，末次运行距采样约 23.84 秒。 |
| 2026-11-15 06:10:23 | 584 | `6956A226-F723-40ED-88B3-0A0854FA4284` | 栈快照：提交线程 8438 被渲染线程 8451 阻塞，末次运行距采样约 111.85 秒。 |
| 2026-11-15 06:22:04 | 499 | `0E426A15-F2B6-4337-9629-0FFF51F66AD8` | 完整崩溃报告：主线程等待 Unity 信号量，渲染线程停在 `nmb_command_buffer_wait`，提交线程停在 `objc_sync_enter`。 |
| 2026-11-15 07:59:07 | 5056 | `0E9B8C09-0916-43FA-BFD8-422092D9CAD3` | 栈快照：提交线程 50033 被渲染线程 50039 阻塞，渲染线程末次运行距采样约 646.08 秒。 |
| 2026-11-27 23:13:37 | 1309 | `7E9F269E-8A01-4688-80A8-D4BA206DAD09` | 完整崩溃报告：同一组 Unity / runtime 等待栈；应用启动时间 22:52:25。 |

五份报告均为后台 `scene-update` 的 10 秒 watchdog，应用在该窗口的 CPU 时间分别仅 0.167、0.211、0.131、0.145、0.277 秒。三份系统栈快照均给出提交线程被渲染线程阻塞的直接持锁关系。结构化摘录与报告 SHA-256（工作区 `uke-artifacts/evidence/2026-11-28-phigros-hang/watchdog-summary.json`）

## 匹配二进制与源码

从 surface-ownership 发布包（工作区 `uke-artifacts/releases/2026-11-27-uke-iris-video-surface-ownership/runtime/gpuaddon.bin`） 解出 `NativeAdrenoMetal`，`LC_UUID = 365D43F3-60BD-3EC3-8420-2B06258C93DF`，与 23:13 报告一致。解析 Mach-O 的 Objective-C 相对方法表后得到：

| 线程 | 镜像内返回地址 | 方法入口 | 定位 |
| --- | --- | --- | --- |
| `m2v-submit` 40297 | `0x58100` | `0x5802c` | `-[NBCommandBuffer didSchedule] + 212`，停在 `objc_sync_enter` 返回处。 |
| `UnityGfxDeviceWorker` 40303 | `0x5ccbc` | `0x5cc40` | `-[NBCommandBuffer waitUntilCompleted] + 124`，等待 `nmb_command_buffer_wait(handle, 0)`。 |

私有 Rust 符号已剥离，未用相邻导出符号替代真实名称。方法表（工作区 `uke-artifacts/evidence/2026-11-28-phigros-hang/objc-methods.tsv`） · 关键栈（工作区 `uke-artifacts/evidence/2026-11-28-phigros-hang/symbolized-threads.txt`）

故障版本 AdrenoMetal `61ec746` 的 `NativeBridgeMetalFrontend.mm` 中，`didSchedule`、`finish`、`fireEarly`、`addScheduledHandler:` 和 `addCompletedHandler:` 使用 `@synchronized(self)` 保护回调状态；`waitUntilCompleted` 同步等待 runtime 完成。

metal2vulkan `87a869f7fc4b73265d4812c40d8cccb6a83c7b17` 的 `command.rs::run_scheduled` 在提交线程同步执行调度回调，回调返回后才设置 `scheduled_ran`。该函数的调用约定是：调度回调先于移交完成线程；普通命令的回调还可先于驱动提交。`wait_until_completed` 则等待 `state.finished`。这些顺序将对象锁等待闭合成环。

## 修复方向与验收

| 项目 | 操作 |
| --- | --- |
| 已实施修改 | AdrenoMetal `47d0243` 为 `NBCommandBuffer` 的回调状态使用私有互斥锁，统一替换相关 `@synchronized(self)`；`userDictionary` 使用同一私有锁。`_schedulingDelivered` 改为原子字段，状态查询可与回调投递并发。锁内转移回调和更新状态；执行回调、等待和唤醒均放在锁外。 |
| 保留语义 | 调度、完成回调的顺序、单次投递、失败唤醒与资源生命周期保持一致；`waitUntilCompleted` 继续等待实际完成。 |
| Linux 回归（通过） | `tools/test-command-buffer-monitor.py` 提取并执行真实 `didSchedule` 方法，使用 libobjc 的真实对象锁及最小数组/通知替身。旧版在调用方持锁时超时失败；修复版在有、无调度回调时均完成，回调可重入私有锁。 |
| Metal 主机回归（已扩展，iOS 交叉编译通过） | `bridge/scheduled_host.mm` 新增调用方持锁提交及等待：有、无调度回调，各覆盖成功和前端拒绝。完整 Metal/Vulkan 运行需在 macOS 主机执行。 |
| 设备验收 | 同一首曲目进入谱面、连续切换曲目、退出重进和切后台；同时采集 Phigros/runtime 日志，确认谱面持续出帧、同步等待返回及无同型 watchdog。 |

用户已确认谱面打歌正常。同次报告中英文和数字均呈实心矩形，见 2026-11-28 22:04:03 截图（工作区 `uke-artifacts/evidence/2026-11-28-phigros-fonts/latest-IMG_0032.PNG`）；字形采样与透明度路径另行排查。

修复产物与构建记录见 候选镜像（工作区 `uke-artifacts/releases/2026-11-28-uke-phigros-callback-lock/README.md`）。前端独立重链接复用已配对的 Rust bridge 和 Turnip，默认构建输入指向新 addon 与匹配的 owner trust。

## 取证范围

本次只读复制了 5 份报告（`idevicecrashreport --keep --filter Phigros`），并采集短时 USB 日志与进程表。现场仍有 Phigros PID 636，但现场日志不含原始入谱触发过程；上述结论来自历史报告与匹配二进制。

统一日志归档复制遇到 `ENOSPC`，所得归档不完整，解析又遇到 DSC 失败；保留失败记录与文件清单，移除本次不完整归档。此归档未用于结论。
