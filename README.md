# Ink Check

为 Krita 立绘局部重绘提供边缘审稿工具。当前版本提供一项只读检查。它从 PNG 或 KRA 合成图中的指定区域寻找描边外侧的浅色窄条。无需启动 Krita 或连接 MCP。

## 使用

安装 Python 3 和 Pillow，在仓库根目录运行以下命令。根据图片替换区域和扫描方向。

    python scripts/check_edge.py drawing.png --roi 734 1485 32 180 --side left
    python -m unittest discover -s tests -v

[审稿方法和适用范围](references/edge-review.md) 包含参数、误报和修复方式。hook.md 是现有绘画 Skill 的入口片段，复制 scripts/check_edge.py、references/edge-review.md 到技能的同名相对路径，在 SKILL.md 中引入该片段即可。更新前检查本地差异。

## 本地验证

用 2496 × 2250 的握手机立绘测试，上述坐标在修前应提示复查，修后 PNG 和 KRA 应无匹配。仓库仅收录合成测试，不包含作品或第三方工具。绘画仍由独立的 Krita 环境完成。
