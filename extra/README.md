# 回锋 EXTRA 1.2.0

**想保留自己的提按和笔顺，优先用 Krita 桌面版，先选「开始记录笔迹」，再写字。** 想给已有笔迹加一点渗墨，先试 010。想让湿墨反光又不改变轮廓，试 001。想对比一笔从落纸到干透，试 111。

每组都有 000 到 111 八支原生预设。Krita 桌面插件与 Photoshop 脚本另带三项独立开关，直接在现有文档生成新图层。原生预设中的编号表示预先做进笔尖的近似外观。导入笔刷文件不会启动求解器，笔刷名也不会自动改变脚本的选项。

## 先选笔尖转动方式

| 控制 | Krita 资源包 | Photoshop 画笔包 | 用法 |
| --- | --- | --- | --- |
| 行笔方向 | HuiFeng-EXTRA.bundle | HuiFeng-EXTRA-Path.abr | 沿笔画的切线转动，任何设备都可以先试这一组 |
| 倾斜朝向 | HuiFeng-EXTRA-Tilt.bundle | HuiFeng-EXTRA-Tilt.abr | 笔尖位置不动，把笔杆向不同方向倾斜，适合支持双轴倾斜的手写笔 |
| 笔杆滚转 | HuiFeng-EXTRA-Roll.bundle | HuiFeng-EXTRA-Roll.abr | 转动笔杆本身，需要手写笔和驱动提供独立的旋转信号 |

选择符合设备的组，也可以并存。比如在支持倾斜的平板上找 **HuiFeng EXTRA Tilt 100**，用相同力度画两条横线，第二条把笔杆从向右倾改成向前倾，比较笔腹宽度和飞白走向。Krita 图标左上角的 T 和 R 分别代表倾斜和滚转。直立持笔时倾斜朝向可能不稳定。没有滚转轴时选 Tilt 或普通组。

Krita 的[传感器说明](https://docs.krita.org/en/reference_manual/brushes/brush_settings/tablet_sensors.html)分别列出倾斜方向、行笔方向和旋转。Photoshop 的[形状动态](https://helpx.adobe.com/photoshop/desktop/apply-painting-techniques/fill-objects-selections-layers/brush-dynamics-settings.html)同样允许选择角度来源。滚转与喷枪笔上的光笔轮是不同输入。

## 三位编号

从左到右为逐毫、扩散、反光。1 开，0 关。

| 编号 | 逐毫 | 扩散 | 反光 | 脚本效果 |
| --- | --- | --- | --- | --- |
| 000 | 关 | 关 | 关 | 基础墨层，作为对照 |
| 001 | 关 | 关 | 开 | 轮廓不变，湿光渐退 |
| 010 | 关 | 开 | 关 | 墨沿纸纤维洇开 |
| 011 | 关 | 开 | 开 | 保持原笔形的水墨效果 |
| 100 | 开 | 关 | 关 | 看笔毫接触、转弯聚拢和收锋 |
| 101 | 开 | 关 | 开 | 看湿笔毫留下的反光 |
| 110 | 开 | 开 | 关 | 看飞白和渗墨的平衡 |
| 111 | 开 | 开 | 开 | 全部计算 |

## Krita

- **笔刷**　在「设置 → 管理资源库 → 导入」中按上表选择 .bundle，在笔刷预设里搜 HuiFeng EXTRA。Android 建议从「内部存储 → Download」选择文件。Android 版只用这一部分。
- **桌面插件**　面向带 PyQt5 和 QtQml 的 Krita 5.2 桌面版。解压外层 ZIP，在「工具 → 脚本 → 从文件导入 Python 插件」选择里面的 HuiFeng-EXTRA-Krita-Plugin.zip。按提示启用并重启，也可在「设置 → 配置 Krita → Python 插件管理器」启用。手动安装时把内层 ZIP 中的 .desktop 和同名文件夹放入资源目录的 pykrita 目录。
- **记录输入**　新建 RGB/Alpha 8 位文档或在现有文档新建透明绘画层。选自由手绘工具，先试黑色、128 px、000 笔刷。依次选「工具 → 脚本 → 回锋 EXTRA · 1 开始记录笔迹」，在同一层正常书写，再选「回锋 EXTRA · 2 生成墨层」。窗口应显示采集笔数。勾选逐毫时用记录的坐标、压感、时间、笔径和已启用的姿态重算，关闭逐毫时直接用原图层墨迹。
- **笔毫姿态**　记录后可分别勾选「倾斜朝向」「笔杆滚转」。前者改变笔杆偏移及落纸形状，后者绕笔轴转动毫束、飞白和各毫剩余墨量的分布。旋转和镜像视图会换算到图像坐标。Qt 5 无法区分设备一直上报零度和设备不提供滚转，整次记录没有非零读数时对应选项为灰色。手写时请留意是否实际转过笔。关闭任一选项都不影响压感。
- **记录范围**　只在显式开始后读取当前文档指定图层上的画布笔事件，鼠标按固定 0.8 压力处理。记录留在内存里，生成成功或点「取消记录」即清空。书写时仍由 Krita 显示原生预览。重算按原始轨迹运行，稳定器、橡皮、撤销、选区和镜像绘制不会同步到记录。出现这些情况请取消记录，改用图层方式。
- **已有墨迹**　直接在可见普通绘画层上选「生成墨层」。若驱动没有提供有效输入，插件会提示改用图层估算。若只收到部分笔迹，请检查采集笔数，必要时取消记录。
- **性能**　默认使用 Krita 自带的 Qt JS 引擎。检测到本机常见安装位置有 Node.js 时可选择加速。加速器通过本机管道收发像素与参数，不联网。大图取消时可能需要等当前计算结束。

## Photoshop

1. 「窗口 → 画笔 → 面板菜单 → 导入画笔」按上表选择 .abr。新建 RGB 文档，在独立透明像素层用黑色书写。建议先用 000，避免把笔尖纹理叠加两次。
2. 仅选中这一层，在「文件 → 脚本 → 浏览」运行 HuiFeng-EXTRA.psjs，勾选开关后点「生成墨层」。也可以直接运行 Quick 下的 HF-000.psjs 至 HF-111.psjs。快捷脚本采用 192 毫并保留可用的干湿阶段。
3. Photoshop 原生画笔响应压感。角度在绘制时由「画笔设置 → 形状动态 → 角度抖动 → 控制」实时处理，每支预设选择一种角度来源。Path 为方向、Tilt 为钢笔斜度、Roll 为旋转。若控制旁出现警告，请检查手写笔和驱动是否支持相应轴。v1.1.0 的角度值在 Photoshop 2026 会显示为关，建议换用本版 Path 组。当前 UXP 方案读取写完的图层像素，未找到可从主画布逐点取得笔压的公开 UXP 接口。逐毫模式从墨迹骨架和局部宽度估算路径，尽量保留原轮廓。交叉笔画、点和提按方向无法可靠还原。建议在不同图层分别处理复杂笔画。

## Sketchbook

在画笔库的画笔集菜单选择「导入」，打开 HuiFeng-EXTRA.skbrushes。若版本要求高级功能，需使用已支持导入的版本。推荐 000 写实心笔画，100 写飞白，110 写稍有洇边的枯笔。

截至本版，在公开的画笔类型、混色和导入说明中没有找到能运行自定义逐笔脚本或维护水分场的接口。八支预设使用宿主的压感和随笔转向，笔尖中包含固定毛丝、羽化或浅色细缝。反光不会随时间变化。没有额外画布或后台输入服务。

## 纸面、笔毫和输出

- **共用条件**　单独一层深色笔迹，透明底，正常混合，100% 不透明度，无蒙版或特效。另放白底便于观察。脚本把深色转换为灰黑墨，000 也会归一化墨色。每次处理整层可见画布范围内的笔迹，含边距的包围框上限为 16,777,216 像素。建议先试 1024 × 1024。
- **逐毫**　192 或 384 根虚拟笔毫，各有四段三维弹性结构、阻尼、纸面接触和余墨。相邻湿毫受成对内聚力，重按拐弯时限制侧向撑开。每一笔重置蘸墨量。手写输入时笔径上限为 1024 px。
- **纸面**　水、游离墨、已吸附墨分开存储，沿两个方向按纸纹做局部守恒交换，并计算吸附与蒸发。关扩散时不跨像素搬运水墨。反光按水膜坡度、纸纹与剩余水量计算，完全干透后消失。它是近似模型，没有针对某一张真实宣纸标定。
- **查看结果**　原层像素保留，生成成功后隐藏。默认只显示 Wet，关闭它后单独打开 Damp 或 Dry 进行比较。三层分别取第 5、23、65 步。关闭「保留三个阶段」生成一层 Ink。000、100 没有时间变化，只生成一层。每次运算从当前输入重新开始，同一批笔迹一起入纸。没有常驻的跨笔水分场或实时干燥动画。重新生成前重新显示并选中原层，隐藏各旧结果层。

## 验证和构建

- Photoshop 2026 桌面版测试了 UXP 八种模式和分层输出。Krita 5.2.13 用脚本运行器测试了八种模式、像素读写和原层保留。输入测试使用 Qt 合成笔事件、模拟视图和真实 Krita 文档。新版本另测了两项姿态输入的四种组合、角度跨界和原地捻笔。Photoshop 2026 逐支检查了三组共 24 支画笔的角度和大小控制。Android 已实际导入 Krita 普通与 Tilt 组及 Sketchbook 的 EXTRA 组。没有用真人手写验证压感、笔锋或滚转。
- 源码包在根目录运行。推荐 Python 3.13 和 Node.js 22 或 24。先运行 `python -m pip install -r requirements.txt`，包含 Photoshop 时改用 `python -m pip install -r photoshop/requirements.txt`。运行 `node extra/samples.cjs` 做数值测试，再运行 `python build_extra.py --gallery`。输出在 dist/extra，原生文件在 native 子目录，合成笔迹示例在 extra/preview.png。也可用 `python build_extra.py krita` 单独构建。
- extra/engine.js 是共用求解器。build_extra.py 中的 presets 生成静态笔尖。各软件目录下的 export.py 处理原生格式。源码包仅附本软件所需的文件。独立源码包请使用 build_extra.py，旧版 build.py 在此仅用来发现导出器。

## 参考

[Krita 插件安装](https://docs.krita.org/en/user_manual/python_scripting/install_custom_python_plugin.html) · [Krita 5.2.13 视图变换](https://github.com/KDE/krita/blob/v5.2.13/libs/libkis/View.cpp) · [Photoshop UXP 脚本](https://developer.adobe.com/photoshop/uxp/ps_reference/media/uxpscripting/) · [Imaging API](https://developer.adobe.com/photoshop/uxp/2022/ps-reference/media/imaging) · [Sketchbook 画笔类型](https://help.sketchbook.com/docs/what-are-brush-types) · [混色](https://help.sketchbook.com/docs/blending-brushes) · [导入](https://help.sketchbook.com/docs/importing-brushes)
