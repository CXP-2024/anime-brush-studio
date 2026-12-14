# Anime Brush Studio

**Off-screen native Krita brush painting skill for AI coding agents — NOT diffusion, NOT img2img, NOT auto-tracing.**

让 AI Agent 像真正职业插画师一样，在独立离屏的 Krita 中通过代码控制原生笔刷（`Pencil-2`、`Basic-5 Size`、`Ink-3 Gpen`、`Bristles-4 Glaze`、`Airbrush Soft`），从一张纯白画布完成**铅笔比例锚定 → 分组剪贴蒙版微层叠画 → 2×/4× 实时局部自检 → 全局二修精磨 → 0 像素误差逐笔回放验证**，交付完整可编辑分层 `.kra` 工程与高清成图。

---

## 核心特性 / Highlights

- **真画师闭环：常驻画布微层引擎（`studio.execute`）**
  保持离屏 Krita 画布常驻内存，每次只落一个极窄语义微层（约 5～15 笔），5 秒导出轻量快照并用 `inspect_crop.py` 切出 2×/4× 局部放大目检，满意再画下一微层——从底座上根治 AI 闭眼写数百行大脚本跳步糊画的顽疾。
- **非破坏性分组叠层（`Group + inherit_alpha` 剪贴蒙版）**
  每个大模块建独立图层组，明暗、透光、亮切面、局部融边各自落在独立剪贴蒙版层中，支持轻松叠到 **20+ 图层组 / 400+ 可编辑彩绘层** 依然清透干净、随时可回退。
- **手写锐角变宽笔触基元（`brushes.py`）**
  内置支持 `!` 锐角转折标记的 Catmull-Rom 样条（`curves` / `mass`）与 `(x, y, width)` 手控压感变宽笔带（`tip` 实笔、`veil` 鬃毛薄叠、`bloom` 柔雾），彻底拒绝等距数学 `for` 循环与机械镜像偷懒。
- **日系柔雾半厚涂工艺（Soft Melt · 融而不糊）**
  兼顾清透冷瓷底色、聚焦瞳孔与高光切面、以及局部软融过渡；强制先出铅笔构图锚定稿、反对跳步合层。
- **完整可验原生回放与离线审稿页**
  自动合并多阶段 Krita 原生录制包（`finish.py`），逐像素核验末帧与 `art.png` / `art.kra` **0 像素 RGBA 误差**，支持导出带实时笔刷光标的 60fps 逐笔回放视频与离线滑块对照页（`compare.py`）。

---

## 推荐运行模式 / Recommended Model & Mode

> **重要提示：** 完整复杂彩色立绘/半身像需要极强的长程耐心与多轮自主精修（例如从白板到 36 阶段、402 图层、7,735 次原生笔刷调用的完整流程）。**目前启动 GPT 执行本 Skill 强烈推荐使用 `persistent` 思考模式（如 `GPT-6.3 Astra` / `persistent`，严格单线程串行执行）**，避免低/中档位在粗铺大色后过早停笔交半成品。

---

## 快速安装 / Installation

### 前置依赖
- **Krita MCP `0.6.0`**（独立离屏模式运行，不抢占用户前台键鼠）
- **Python 3.10+** 与 **Pillow**（用于审图裁切、回放校验与离线对照页）
- **FFmpeg**（仅在需要导出 60fps 逐笔延时视频时使用）

### 安装到 Codex / Agent 全局技能目录

```bash
# macOS / Linux
cp -r skills/anime-brush-studio ~/.codex/skills/anime-brush-studio

# Windows PowerShell
Copy-Item -Recurse -Force .\skills\anime-brush-studio "$env:USERPROFILE\.codex\skills\anime-brush-studio"
```

安装完成后，在对话中引用 `$anime-brush-studio`（或直接加载 `skills/anime-brush-studio/SKILL.md`）并指定 **GPT `persistent` 模式** 即可开始委托作画。

---

## 目录结构 / Repository Layout

```text
skills/anime-brush-studio/
├── SKILL.md                  # 核心入口与工作流红线
├── agents/openai.yaml        # Agent 元数据声明
├── references/
│   ├── craft.md              # 日系柔雾半厚涂工艺（实/转/融、反跳步、反参数化）
│   ├── review.md             # 缩图/2× 局部审稿、回退与边缘诊断
│   └── runner.md             # 离屏 Krita 会话、微层引擎 execute 与回放交付规范
└── scripts/
    ├── studio.py             # 离屏执行器：常驻画布微层 execute() + 批处理 render()
    ├── brushes.py            # 原生笔刷库：curves(!) / tip / veil / bloom / mass / hair_plane
    ├── atelier.py            # 局部坐标系 Study 封装
    ├── tlib.py               # 底层压感与扫描填充原语
    ├── inspect_crop.py       # 零硬编码 2×/4× 局部放大审图脚本
    ├── compare.py & .html    # 离线同尺度并排/滑块对照页生成器
    ├── finish.py             # 多阶段回放合并、末帧零差核验与视频导出
    └── check_edge.py         # 深背景亮边候选辅助排查脚本
```

其他文档：[项目愿景](VISION.md) · [分阶段路线图](ROADMAP.md) · [首次盲测记录](BLIND-01.md) · [局部排错接入说明](hook.md)

---

## 运行测试 / Verification

```bash
# 1. 单元测试（镜像一致性、笔触/锐角样条/变宽笔带、微层校验、局部裁切、离线对照页、边缘排查）
python -B -m unittest discover -s tests -v

# 2. Krita MCP 虚拟环境内的回放与重开量化校验测试
<krita-mcp-venv-python> -B tests/krita_replay.py -v
```

---

## License & Disclaimer

本仓库仅包含通用绘画工艺文档、离屏原生笔刷驱动脚本与测试代码，不含任何第三方角色设定图或受版权保护的参考素材。使用本 Skill 临摹练习时请尊重原画师版权。
