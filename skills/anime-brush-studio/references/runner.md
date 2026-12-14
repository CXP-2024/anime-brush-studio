# 离屏执行与交付

## 独立会话

在新工作目录使用已安装的 Krita MCP。项目验证的是 0.6.0；把 PowerShell 的 `$abs` 设为当前 Skill 目录，`$k` 设为 MCP 安装根目录，然后：

```powershell
$py = Join-Path $k '.venv/Scripts/python.exe'
$cli = Join-Path $k '.venv/Scripts/krita-agent.exe'
$env:PYTHONPATH = Join-Path $abs 'scripts'
$env:ABS_INSTANCE = "abs-" + [guid]::NewGuid().ToString('N')
& $cli launch --instance-id $env:ABS_INSTANCE --qpa-platform offscreen --no-show-preview
```

后续调用保持同一个实例 ID 和脚本路径；开画前核对实例标识、PID、离屏、无可见预览且无已打开文档。每个阶段用该虚拟环境单独运行手写笔触计划。出错另起阶段目录，从最近可用基底恢复。完成后只关闭自己创建且已复核为空闲的实例：`& $cli --instance-id $env:ABS_INSTANCE --session-id default shutdown`。

## 方案、图层和比例

`studio.setup(scale)` 只换算一次点位与笔径；`size` 始终是最终像素。长程完整彩图目前推荐以 **GPT `persistent` 思考档位** 单线程运行，并优先采用**常驻画布微层模式**：

- **常驻画布微层（推荐）：** 用 `studio.execute(stage, tag, group, label, clip=False, new=False, base=None, size=None, seal=False, anchor=None, under=None)` 保持离屏 Krita 文档常驻内存（由 `live-stage.txt` 追踪已封存阶段），在同一阶段内持续录制原生回放，把每个极窄语义微层（约 5～15 笔）建为图层组内的独立剪贴蒙版层（`layer_type="group"` + `inherit_alpha=clip`）。每次提交仅保存轻量 `passes/<tag>/art.png` 快照，随即用 `scripts/inspect_crop.py <png> <out_dir> --ref-width <宽> --crop <名=x,y,w,h,zoom>` 切出 2×/4× 局部目检，确认无误再落下一微层；该阶段最后一微层传 `seal=True`（或 `seal="close"`）即可停录并封存 `<stage>/art.kra`、`art.png` 与 `replay/`。支持 `--check` 干跑校验笔触计划。
- **整段批处理（兼容）：** `studio.render(name, base=None, size=None, paper=..., above=None)` 适合铅笔构图稿或短小独立阶段。各段用新目录，保留 `plan.json`、`art.kra`、`art.png` 和 `replay/`。外部工程用副本，回放只能覆盖打开该副本后的实际过程。

用 `layer` 选新层，新层笔触连续提交；需要插入现有遮挡时用 `anchor` / `under`（微层组）或 `above`（批处理层），不要把后景补丁统统置顶。`lock(name)` 只锁已落笔的当前层，结束解除；跨层显隐或属性用 `edit(name, ...)`。保留铅笔和可恢复的原层。手写路径用空格分隔 x y，竖线分笔；`brushes.curves` 支持在点位后加 `!` 标记锐角转折，`brushes.tip` / `veil` / `bloom` 支持 `(x, y, width)` 变宽实笔、鬃毛薄叠与柔雾，`brushes.mass` 支持带锐角的闭合填色。`Study` 可做坐标变换；颜色由当前项目传入，填色扫描步距是技术量而非造型线宽。旧接口（`Study.hair`、`Study.plane` 等）保持兼容，不把自动辅线当默认画法。

## 无视频也要验证

用 `finish.lineage` 找选中分支、`finish.verify` 核对 KRA 合成图、PNG 与记录摘要；解出原生回放最后一帧再比对 RGBA。外部基底须匹配记录起始状态。若重开量化仅有极少 RGB 通道差一级且 alpha 不变，量出并记录允许的像素数；默认零容差，末帧仍须完全一致。不把轻微量化差说成绘画修改。

需给审稿页时，用 `scripts/compare.py <配置> <新HTML路径>`。配置包含 `title`、`images`（显示名到相对路径的映射），以及需要时的 `regions`（局部名到末图像素中左、上、宽、高的映射）。图片按同构图和比例对齐。页面可能内嵌参考图，默认只作本地审稿。

**只有获准导出视频才运行** `scripts/finish.py <末阶段> <新交付目录> --ffmpeg <路径>`（用 MCP 虚拟环境；`--seconds`、`--fps` 按委托，`--reopen-budget` 仅用于上述重开误差）。另行完整解码与抽看导出检查时长，H.264 不按无损像素一致验收。回放合并依赖 MCP 内部接口，升级先重验。仅静帧验收时不调用视频导出，交付可编辑工程、成图与已验证的录制。
