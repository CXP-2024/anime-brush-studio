# 本地执行

Windows PowerShell。令 $abs 指向本 Skill 目录，进入独立作画目录。仅在本次新建的唯一实例上运行，拒绝已有文档和可见预览。需要已安装的 Krita MCP 0.6.0 及 FFmpeg。启动可能需一分钟。

    $k="$env:LOCALAPPDATA/Programs/KritaAgent06/krita-mcp-0.6.0"
    $py="$k/.venv/Scripts/python.exe"
    $cli="$k/.venv/Scripts/krita-agent.exe"
    $env:PYTHONPATH="$abs/scripts"
    $env:ABS_INSTANCE="abs"+[guid]::NewGuid().ToString("N").Substring(0,10)
    & $cli launch --instance-id $env:ABS_INSTANCE --qpa-platform offscreen --no-show-preview

各次 PowerShell 调用需恢复同一个 ABS_INSTANCE 和 PYTHONPATH，记住自己的 pid。用 & $py stage.py 运行新写的代码。每轮新 Python 进程。脚本示例仅示范接口。

    from studio import *
    setup(2)
    layer('01 pencil')
    ink('804650',3,'12 35 42 12 65 68',.75,True,11)
    render('draft',size=(200,200))

    # 在下一份脚本同样先导入和 setup
    edit('01 pencil',visible=False)
    layer('02 color')
    fill('a47381','10 10 50 20 61 55 13 50',2)
    lock('02 color')
    air('302132',27,'18 15 45 55',.55)
    lock('02 color',False)
    render('color',base='draft')

setup 倍数作用于坐标和笔宽，原点在左上，size 是最终像素。路径是空格分隔 x y，竖线隔开多笔。颜色不含井号。每个新画层用全新名称，连续绘制，默认置顶。ink(色,宽,路径,透明度,压感列表或True或False,笔刷索引)，默认 Gpen 两端尖，0 为 Basic，11 为铅笔。air 用喷枪，wash 用鬃毛。fill(色,路径,行距像素,curve=True) 用实心笔刷排线，直边用 False，尖角和细节缩小行距，过大易漏色。dot(色,x,y,半径)。lockstrip('x y 直径 x y 直径 ...',base,shade,shine,edge,sun=1,fine=4) 画变宽发束，trace(返回值,颜色,法线偏移比例,宽度,透明度,起点比例,结束比例) 画辅线。细节见 brushes.py。脚本只接受手工设计的几何。

用 FFmpeg 裁切与缩放后 view_image 检查。出错使用全新目录从最近可用基底继续。结束仅关闭自己创建的空闲实例，先 ping 复核 pid、预览和 document_name，再用 & $cli --instance-id $env:ABS_INSTANCE --session-id default shutdown。

## 回放和对照

从作画工作目录执行。成品目录和对比文件需用新名称，保留旧稿。

    & $py "$abs/scripts/finish.py" final delivery --seconds 60 --fps 60 --ffmpeg ./ffmpeg.exe
    & $py "$abs/scripts/compare.py" proof.json delivery/compare.html

final 换成实际选中的末轮目录。工具按 plan.json 的 parent 回溯，仅导出选中分支。每轮检查 KRA 合成图、PNG 和录制哈希，复放后核对末帧，完整解码视频，结果见 verification.json。若从外部工程开始，将其副本放在工作目录内独立子目录，命名 art.kra，传该目录为 base。回放从打开工程后开始，标明缺失的前期过程。工具依赖 Krita MCP 0.6.0 的内部合并接口，升级时重测。

proof.json 示例。使用等比例同构图的 PNG 或 JPEG，路径相对配置文件。局部区域依次为末图像素中的左、上、宽、高。对照页仅供目视审稿，随页内嵌参考图，默认仅本地交付。

    {"title":"立绘审稿","images":{"首稿":"first/art.png","修订":"final/art.png"},"regions":{"眼睛":[100,80,200,80]}}
默认重开工程前后逐像素一致。遇到轻微差异，先检查具体像素和通道。仅确认是重开时的舍入量级偏差后可传 --reopen-budget N，限制单次重开的差异像素数。RGB 各通道最多相差一级，透明度必须相同。差异写入报告，不修改任何帧，末帧仍需完全一致。
render 接受可选 above 参数，字典从新图层名称映射到现有参考层名称。新层会插入参考层的正上方，未指定的层照常置顶。每个新层的笔触连续提交。映射随 plan.json 保存。
lock(name) 用于本段已落笔的当前绘画层。替换图层时同步更新 lock 的名称。若明确要更改非当前层的属性，使用 edit(name, alpha_locked=True)，不要指望它约束其他层的喷枪。
