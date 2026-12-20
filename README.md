# 回锋 · HuiFeng Brushes

本仓库采用 [MITNC-1.0（MIT + NO CLAUDE）](LICENSE) 协议。

## [EXTRA 1.2.0](https://github.com/SweetDumplingPorridge/HuiFeng-Brushes/releases/tag/v1.2.0)

**先选笔尖怎么转。** Krita 和 Photoshop 提供三组原生画笔，每组八支。按设备选一组即可，也可以并存。

| 方式 | Krita | Photoshop | 适用情形 |
| --- | --- | --- | --- |
| 行笔方向 | HuiFeng-EXTRA.bundle | HuiFeng-EXTRA-Path.abr | 顺着笔画走，鼠标和普通压感笔都能用 |
| 倾斜朝向 | HuiFeng-EXTRA-Tilt.bundle | HuiFeng-EXTRA-Tilt.abr | 调整笔杆倾向来控制侧锋 |
| 笔杆滚转 | HuiFeng-EXTRA-Roll.bundle | HuiFeng-EXTRA-Roll.abr | 捻动支持轴向旋转的笔杆，改变毫束的朝向 |

**升级提示**　Krita 原有的常规组和 Sketchbook 原生笔刷内容未变，已导入 v1.1.0 的用户无需重复导入这两份。Krita 桌面插件新增倾斜朝向和笔杆滚转开关。Photoshop 旧版 ABR 的行笔角度控制在 2026 版中显示为关闭，新版已修正，请选名称带 Path 的画笔。

**逐毫、宣纸扩散、干湿反光**可分别开关，共八种组合。Sketchbook 提供一组八支原生笔刷。桌面版 Krita 和 Photoshop 还可以把同一笔的初落、半干和干透结果写入现有文档，原笔迹保留。[安装与试笔指南](extra/README.md)

| 软件 | 发布包 | 源码 | 输入及计算方式 |
| --- | --- | --- | --- |
| Krita | [下载](https://github.com/SweetDumplingPorridge/HuiFeng-Brushes/releases/download/v1.2.0/HuiFeng-EXTRA-Krita-1.2.0.zip) | [源码](https://github.com/SweetDumplingPorridge/HuiFeng-Brushes/releases/download/v1.2.0/HuiFeng-EXTRA-Krita-Source-1.2.0.zip) | 桌面插件可记录轨迹、压感、倾斜和滚转。Android 使用原生预设 |
| Photoshop | [下载](https://github.com/SweetDumplingPorridge/HuiFeng-Brushes/releases/download/v1.2.0/HuiFeng-EXTRA-Photoshop-1.2.0.zip) | [源码](https://github.com/SweetDumplingPorridge/HuiFeng-Brushes/releases/download/v1.2.0/HuiFeng-EXTRA-Photoshop-Source-1.2.0.zip) | 原生画笔实时响应所选角度来源。UXP 按已绘墨迹估算笔形 |
| Sketchbook | [下载](https://github.com/SweetDumplingPorridge/HuiFeng-Brushes/releases/download/v1.2.0/HuiFeng-EXTRA-Sketchbook-1.2.0.zip) | [源码](https://github.com/SweetDumplingPorridge/HuiFeng-Brushes/releases/download/v1.2.0/HuiFeng-EXTRA-Sketchbook-Source-1.2.0.zip) | 原生预设，固定毛丝、洇边和亮纹 |

![回锋 EXTRA 八种组合和湿墨干燥对比](extra/preview.png)

上图由同一条合成压感轨迹生成，展示脚本计算效果。原生预设的纹理预先做入笔尖，单独导入时没有动态水分场。

[下载上一版 EXTRA 1.1.0](https://github.com/SweetDumplingPorridge/HuiFeng-Brushes/releases/tag/v1.1.0)

## [经典版 1.0.0](https://github.com/SweetDumplingPorridge/HuiFeng-Brushes/releases/tag/v1.0.0)

一对毛笔预设，适用于 Krita、Photoshop 和 Sketchbook。**润**把墨留在笔心，适合重按后提锋出钩。**枯**保留细小的纵向空隙，适合一笔拉出飞白。

![Photoshop 实测，左润右枯，同一路径模拟压感](preview.png)

两笔均由 Photoshop 2026 在 128 px 下用同一路径描边并模拟压力。左边是 HuiFeng 01 Run，右边是 HuiFeng 02 Ku。

### 经典版下载与安装

选择对应软件的发布包，解压外层 ZIP，导入其中的笔刷文件。每份源码包也可单独构建。

| 软件 | 发布包 | 源码 |
| --- | --- | --- |
| Krita | [HuiFeng.bundle](https://github.com/SweetDumplingPorridge/HuiFeng-Brushes/releases/download/v1.0.0/HuiFeng-Krita-1.0.0.zip) | [Krita 源码](https://github.com/SweetDumplingPorridge/HuiFeng-Brushes/releases/download/v1.0.0/HuiFeng-Krita-Source-1.0.0.zip) |
| Photoshop | [HuiFeng.abr](https://github.com/SweetDumplingPorridge/HuiFeng-Brushes/releases/download/v1.0.0/HuiFeng-Photoshop-1.0.0.zip) | [Photoshop 源码](https://github.com/SweetDumplingPorridge/HuiFeng-Brushes/releases/download/v1.0.0/HuiFeng-Photoshop-Source-1.0.0.zip) |
| Sketchbook | [HuiFeng.skbrushes](https://github.com/SweetDumplingPorridge/HuiFeng-Brushes/releases/download/v1.0.0/HuiFeng-Sketchbook-1.0.0.zip) | [Sketchbook 源码](https://github.com/SweetDumplingPorridge/HuiFeng-Brushes/releases/download/v1.0.0/HuiFeng-Sketchbook-Source-1.0.0.zip) |

- [Krita](https://docs.krita.org/en/reference_manual/resource_management.html) 打开设置 → 管理资源库 → 导入，随后在笔刷预设搜索 HuiFeng。Android 若从“下载”快捷入口导入失败，请改从“内部存储 → Download”打开相同文件。
- [Photoshop](https://helpx.adobe.com/photoshop/desktop/apply-painting-techniques/fill-objects-selections-layers/brush-dynamics-settings.html) 打开窗口 → 画笔 → 面板菜单 → 导入画笔。
- [Sketchbook](https://help.sketchbook.com/docs/importing-brushes) 打开画笔库 → 画笔集菜单 → 导入，找到 MoJing HuiFeng。

### 经典版试笔

用深灰黑起笔，在 100–140 px 左右试写。轻触、按下、转弯时稍顿，出钩时边走边松。Sketchbook 可以先保留默认大小。Photoshop 如果沿用上一支笔的直径，手动改到 128 px。

枯笔外缘放大后偶有重复点纹。想让边缘更连续，在 Photoshop 或 Krita 把笔尖间距降至 2% 或 0.02，会牺牲一部分飞白。

实测覆盖 Photoshop 2026 的导入及模拟压感描边、Android Krita 5.3.5.1 的导入及润笔暂存区试画、Android Sketchbook 6.1.1 的导入及笔刷预览。真实手写压感取决于设备与驱动，未做真人压感曲线校准。

### 经典版从源码构建

建议用 Python 3.13 和独立虚拟环境。进入仓库根目录或解压后的独立源码目录。完整仓库与 Photoshop 源码包使用以下命令。

```sh
python -m pip install -r photoshop/requirements.txt
python build.py
```

Krita 或 Sketchbook 独立源码包使用以下命令。

```sh
python -m pip install -r requirements.txt
python build.py
```

完整仓库中也可以用 `python build.py krita`、`python build.py photoshop` 或 `python build.py sketchbook` 单独生成文件。默认写入 dist 目录，也可用 --out 指定输出目录。

- data 下的 CSV 是沿笔画和垂直笔画方向对齐的落纸样本，后两列为接触半径和墨量。两张 PNG 是嵌入预设的图标。
- huifeng.py 将样本绘制成 512 × 512 灰度笔尖。PRESETS 控制笔径和间距，footprint 控制笔心密度、边缘和飞白。
- 各软件目录里的 export.py 负责压感、旋转设置和原生文件编码。不同平台的图像库或压缩器可能产生不同的文件散列。

## 设计来源

参考[杞鋂的毛笔仿真评测](https://www.zhihu.com/question/2117634269875008001/answer/2118094623172190299)对重压转弯时笔锋分叉的分析。笔尖采样自调整后的墨境 High 毛笔模型，加入湿毫聚拢、重压限幅和方向跟随。经典版由各软件处理压感和方向。EXTRA 的桌面插件和脚本另外提供笔毫及纸面计算。
