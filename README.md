# Anime Brush Studio

**让一个能自主创作的绘画 Agent，从一句角色构想出发，交付有辨识度、可编辑、可持续扩展的原创角色立绘。**

这是项目暂名。用户通过一个 Skill 描述角色和用途，Agent 负责角色设计、构图、绘制、审稿、返工和交付。可以用 GPT Image 快速定型，再按原型用笔刷画准同一角色，继续创作场景插绘。也支持纯笔刷原创和已有工程续作。用户可以随时介入，或让 Agent 一次完成。

[项目愿景](VISION.md) · [分阶段路线图与验收标准](ROADMAP.md)

## 目标体验

> 画一位给海岛送信的夜班邮差。她怕水，今天却决定亲自渡海。我要一张能放进视觉小说的全身立绘，再给我一版她终于松了口气的表情。

Agent 自主决定怎样用姿态、服装、表情和道具讲清这个角色，完成构图到精修，交付透明底成图、可编辑分层工程、表情差分和绘制回放。之后用户说“把信包换到另一侧，脸别动”，Agent 能从工程接着改。

## 进展

[总控 Skill](skills/anime-brush-studio/SKILL.md) 已整合离屏笔刷、阶段存档、分区审稿、边缘检查、回放校验和本地对比页。Agent 负责设计笔触和审稿。完整原创流程尚未验收。

复制整个 [anime-brush-studio](skills/anime-brush-studio) 目录到用户的 ~/.codex/skills/ 下，新会话中用 $anime-brush-studio 指定委托。当前验证环境为 Windows、Krita MCP 0.6.0 与 FFmpeg。[执行与导出](skills/anime-brush-studio/references/runner.md) 包含运行示例。

[首次全身临摹盲测](BLIND-01.md) 记录了 11 个阶段和仍需验证的能力。使用通用 Python 运行 python -m unittest discover -s tests -v，另在 Krita MCP 虚拟环境运行 python tests/krita_replay.py。

## Ink Check · 局部审稿工具

为 Krita 立绘局部重绘提供边缘审稿工具。当前版本提供一项只读检查。它从 PNG 或 KRA 合成图中的指定区域寻找描边外侧的浅色窄条。无需启动 Krita 或连接 MCP。

### 使用

安装 Python 3 和 Pillow，在仓库根目录运行以下命令。根据图片替换区域和扫描方向。

    python scripts/check_edge.py drawing.png --roi 734 1485 32 180 --side left
    python -m unittest discover -s tests -v

[审稿方法和适用范围](references/edge-review.md) 包含参数、误报和修复方式。hook.md 是现有绘画 Skill 的入口片段，复制 scripts/check_edge.py、references/edge-review.md 到技能的同名相对路径，在 SKILL.md 中引入该片段即可。更新前检查本地差异。

### 本地验证

用 2496 × 2250 的手持手机立绘测试，上述坐标在修前应提示复查，修后 PNG 和 KRA 应无匹配。这项检查仅收录合成测试，不包含作品或第三方工具。绘画仍由独立的 Krita 环境完成。
