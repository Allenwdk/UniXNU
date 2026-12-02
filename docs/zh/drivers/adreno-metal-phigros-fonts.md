# Phigros 字体实心方块

状态：**2026-11-29 用户确认“文字都正常了”，字体修复实机验收通过；本次临时诊断已清理**。2026-11-28 用户确认打歌锁修复镜像 `c476d443952e` 的谱面正常，中英文及数字仍为实心矩形。截图（工作区 `uke-artifacts/evidence/2026-11-28-phigros-fonts/README.md`） · 配对快照与 IPA 调用链（工作区 `uke-artifacts/evidence/2026-11-28-phigros-font-capture/README.md`）

| 层次 | 当前事实 |
| --- | --- |
| GPU 对照 | 四种纹理 × 内联/运行时采样器 × 直接/混合，共 16/16 组实机通过。 |
| 实际字体图集 | 启动 `4AF263C0-9A8B-4229-977F-374513336C15`、PID 366 的六份 256×256/256×512 A8 图集均为 0xCD；包括间隔 3 秒的后续回读。 |
| 绘制参数 | UV 变化正常，主绘制 `_TextureSampleAdd` 为 half4 `(1,1,1,0)`，UI 管线开启混合。 |
| IPA 身份 | 文件名为 4.1.0，内部为 4.0.4（build 3）；UnityFramework UUID `FBCD9B6E-A028-3EE6-BCE2-CA4834927296` 与设备报告一致。 |
| 缺口 | 字形上传调用 `copyFromBuffer:…destinationOrigin:options:None`；旧前端只实现不带 options 的版本，void 转发未执行复制，图集保持初始化值。 |

```mermaid
flowchart LR
    A[Unity 字形位图] --> B[带 options:None 的 blit]
    B --> C[旧版接口缺失，复制未记录]
    C --> D[图集保持 0xCD]
    D --> E[字符矩形被固定 alpha 填满]
```

AdrenoMetal `cb9a46d` 补齐缓冲区→纹理、纹理→缓冲区两个 `options:MTLBlitOptionNone` 方法，转入已有校验路径，保留全部布局参数。不支持的非零 aspect/layout 选项明确使命令失败。

| 验证 | 结果 |
| --- | --- |
| Linux 执行真实接口方法 | 两个方向、全部布局字段及不支持选项拒绝通过；旧版因 selector 缺失而预期失败。 |
| Metal 回归 | 增加带偏移、填充行及局部 A8 图集往返，检查区域外字节；iOS 27 arm64e 编译通过。 |
| 打歌锁回归 | 通过。 |
| 标准构建与封包 | kernel/payload、压缩往返、FAT 运行时与 vendor_boot 回读通过。 |
| 字体实机验收 | 用户确认全部文字正常；PID 394 复制往返 `status 4 wrong 0`，图集 min/max 恢复为 0/255。 |

已验收镜像 `a1125da0e1eb`（工作区 `uke-artifacts/releases/2026-11-28-uke-phigros-font-blit/README.md`） 的原始结果见 acceptance.json（工作区 `uke-artifacts/evidence/2026-11-28-phigros-font-blit/acceptance.json`）。

按用户要求，AdrenoMetal `90fd2c7` 已删除本次新增的 FontAlphaProbe.h、GPU 对照任务、字形快照、缓冲区跟踪和 `font-alpha` 日志。清理后的前端相对锁修复 `47d0243` 只增加两个 blit options 方法。两项修复及回归保留，成品已核验不含探针标识，addon 的诊断开关已移除。默认构建输入固定到 干净构建（工作区 `uke-artifacts/releases/2026-11-29-uke-phigros-clean/README.md`），本清理包待部署。
