"""HuiFeng EXTRA for Krita 5.2+ desktop. Runs inside the current document."""

import json
import math
import subprocess
from pathlib import Path

from PyQt5.QtCore import (
    QByteArray,
    QEvent,
    QObject,
    QPointF,
    QRect,
    Qt,
    QThread,
    pyqtSignal,
    pyqtSlot,
)
from PyQt5.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QLabel,
    QMessageBox,
    QProgressDialog,
    QVBoxLayout,
)

from krita import Extension, Krita

HERE = Path(__file__).resolve().parent
APP = Krita.instance()
NODE = next(
    (
        Path(f)
        for f in (
            "C:/Program Files/nodejs/node.exe",
            "/usr/bin/node",
            "/opt/homebrew/bin/node",
            "/usr/local/bin/node",
        )
        if Path(f).is_absolute() and Path(f).is_file()
    ),
    None,
)


class Recorder(QObject):
    """Pass-through event filter. No interception or synthetic clicks."""

    def __init__(self, doc, src):
        super().__init__()
        self.root_uid, self.uid = doc.rootNode().uniqueId(), src.uniqueId()
        self.rows, self.stroke, self.device = [], None, None
        self.error = ""

    def matches(self, doc, node):
        return (
            doc
            and node
            and node.uniqueId() == self.uid
            and doc.rootNode().uniqueId() == self.root_uid
        )

    def eventFilter(self, obj, event):
        try:
            kind = event.type()
            pen = (QEvent.TabletPress, QEvent.TabletMove, QEvent.TabletRelease)
            mouse = (
                QEvent.MouseButtonPress,
                QEvent.MouseMove,
                QEvent.MouseButtonRelease,
            )
            if kind not in pen + mouse or self.error:
                return False
            # Event coordinates must be local to Krita's canvas, never a toolbar.
            if not any(
                obj.inherits(name) for name in ("KisOpenGLCanvas2", "KisQPainterCanvas")
            ):
                return False
            tablet = kind in pen
            press, _move, release = pen if tablet else mouse
            if not tablet and event.source() != Qt.MouseEventNotSynthesized:
                return False
            if kind != press and (self.stroke is None or self.device != tablet):
                return False
            if kind == press and (
                event.button() != Qt.LeftButton or event.modifiers() != Qt.NoModifier
            ):
                return False
            win = APP.activeWindow()
            if not win or obj.window() != win.qwindow():
                return False
            view = win.activeView()
            doc = APP.activeDocument()
            if not view or not doc or not self.matches(doc, doc.activeNode()):
                return False
            if kind == press:
                self.device = tablet
                self.stroke = []
                self.rows.append(self.stroke)
            pos = event.posF() if tablet else event.localPos()
            matrix, ok = view.flakeToCanvasTransform().inverted()
            if not ok:
                return False
            transform = matrix * view.flakeToImageTransform()
            pt = transform.map(pos)
            # Transform tilt with the view (rotation/mirroring), not translation.
            tilt = QPointF(event.xTilt(), event.yTilt()) if tablet else QPointF()
            tilt = transform.map(tilt) - transform.map(QPointF())
            scale = max(0.0001, math.hypot(transform.m11(), transform.m12()))
            # Qt 5 returns 0 even for devices with no barrel-rotation axis.
            # Keep the raw reading separately to avoid mistaking a rotated
            # canvas for a pen that can report roll.
            raw_roll = float(event.rotation()) if tablet else None
            roll = None
            if raw_roll is not None and math.isfinite(raw_roll):
                rad = math.radians(raw_roll)
                axis = transform.map(
                    QPointF(math.cos(rad), math.sin(rad))
                ) - transform.map(QPointF())
                roll = math.degrees(math.atan2(axis.y(), axis.x()))
            else:
                raw_roll = None
            pressure = event.pressure() if tablet else 0.80
            self.stroke.append(
                [
                    pt.x(),
                    pt.y(),
                    pressure,
                    tilt.x() / scale,
                    tilt.y() / scale,
                    int(event.timestamp()),
                    min(1024, max(1, view.brushSize())),
                    roll,
                    raw_roll,
                ]
            )
            if kind == release:
                self.stroke = None
        except Exception as exc:  # noqa: BLE001  Keep failures inside the Qt event filter.
            self.error = str(exc)
        return False


class Bytes(QObject):
    def __init__(self, raw):
        super().__init__()
        self.raw = raw

    @pyqtSlot(result=QByteArray)
    def read(self):
        return self.raw


def process(raw, options, stages, progress, accelerate=False):
    """Run the same kernel either in Qt or in an explicitly selected Node runtime."""
    ticks = (
        [5, 23, 65]
        if stages and options["mode"] & 3
        else [10 if options["mode"] & 3 else 0]
    )
    w, h = options["width"], options["height"]
    if accelerate and NODE:
        header = json.dumps([options, ticks], separators=(",", ":")).encode("ascii")
        result = subprocess.run(
            [str(NODE), str(HERE / "worker.cjs")],
            input=header + b"\n" + bytes(raw),
            capture_output=True,
            check=False,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        if result.returncode:
            raise RuntimeError(result.stderr.decode("utf8", "replace")[:800])
        size = w * h * 4
        if len(result.stdout) != len(ticks) * size:
            raise RuntimeError("Unexpected frame size")
        return [
            QByteArray(result.stdout[i * size : (i + 1) * size])
            for i in range(len(ticks))
        ]
    from PyQt5.QtQml import QJSEngine

    src = Bytes(raw)
    engine = QJSEngine()
    engine.globalObject().setProperty("inputBytes", engine.newQObject(src))

    def evaluate(code):
        v = engine.evaluate(code)
        if v.isError():
            raise RuntimeError(v.toString())
        return v

    evaluate((HERE / "engine.js").read_text(encoding="utf8"))
    evaluate(
        "var opts="
        + json.dumps(options, separators=(",", ":"))
        + ";var sheet=HuiFeng.raster(new Uint8Array(inputBytes.read()),opts.width,opts.height,4,"
        "opts.width,opts.height,0,0,opts.mode,opts)"
    )
    frames = []
    for t in ticks:
        while evaluate("sheet.steps").toInt() < t:
            if QThread.currentThread().isInterruptionRequested():
                return []
            running = evaluate("sheet.tick()").toBool()
            progress(evaluate("sheet.steps").toInt())
            if not running:
                break
        frame = evaluate("sheet.render().buffer").toVariant()
        if not isinstance(frame, QByteArray) or frame.size() != w * h * 4:
            raise RuntimeError("Qt did not return RGBA8 pixels")
        frames.append(frame)
    return frames


class Worker(QThread):
    step = pyqtSignal(int)

    def run(self):
        self.error = ""
        self.frames = []
        try:
            self.frames = process(
                self.raw, self.opts, self.stages, self.step.emit, self.fast
            )
        except Exception as exc:  # noqa: BLE001  Keep failures inside the worker thread.
            self.error = str(exc)


def insert(doc, src, area, frames, mode):
    """Only hide the original after all new pixel layers have been written."""
    parent = src.parentNode()
    labels = ["Wet", "Damp", "Dry"] if len(frames) == 3 else ["Ink"]
    nodes = []
    for i, frame in enumerate(frames):
        layer = doc.createNode(f"HF {mode:03b} - {labels[i]}", "paintlayer")
        if not parent.addChildNode(layer, src):
            raise RuntimeError("无法在当前图层上方添加墨层。")
        nodes.append(layer)
        layer.setVisible(i == 0)
        if (
            layer.setPixelData(frame, area.x(), area.y(), area.width(), area.height())
            is False
        ):
            raise RuntimeError("无法写入结果。原图层已保留。")
    src.setVisible(False)
    doc.setActiveNode(nodes[0])
    doc.refreshProjection()
    return nodes


def signals(strokes):
    tilted = any(math.hypot(p[3], p[4]) > 0.01 for s in strokes for p in s)
    rolled = any(
        len(p) > 8 and p[8] is not None and abs(p[8]) > 0.001
        for s in strokes
        for p in s
    )
    return tilted, rolled


def local_strokes(strokes, area, use_tilt, use_roll):
    """Strip diagnostic fields and choose axes before crossing the JS boundary."""
    return [
        [
            [
                p[0] - area.x(),
                p[1] - area.y(),
                p[2],
                p[3] if use_tilt else 0,
                p[4] if use_tilt else 0,
                p[5],
                p[6],
                p[7] if use_roll and len(p) > 7 else None,
            ]
            for p in s
        ]
        for s in strokes
    ]


def settings(parent, strokes):
    dlg = QDialog(parent)
    dlg.setWindowTitle("回锋  ·  EXTRA")
    layout = QVBoxLayout(dlg)
    layout.setContentsMargins(24, 20, 24, 20)
    layout.setSpacing(10)
    layout.addWidget(
        QLabel(
            f"已采集 {len(strokes)} 笔，使用原始轨迹"
            if strokes
            else "当前图层 · 从深色墨迹估算路径"
        )
    )
    boxes = []
    for title in [
        "逐毫模拟",
        "宣纸水墨扩散",
        "干湿反光",
        "保留初落、半干、干透三个阶段",
    ]:
        box = QCheckBox(title)
        box.setChecked(True)
        layout.addWidget(box)
        boxes.append(box)
    sensor_boxes = []
    for label, available in zip(("倾斜朝向", "笔杆滚转"), signals(strokes)):
        box = QCheckBox(label if available else label + " · 未收到非零读数")
        box.setChecked(available)
        box.setEnabled(available)
        if strokes:
            layout.addWidget(box)
            if available:
                boxes[0].toggled.connect(box.setEnabled)
        sensor_boxes.append(box)
    detail = QComboBox()
    detail.addItems(["192 毫 · 标准", "384 毫 · 精细"])
    layout.addWidget(detail)
    fast = QCheckBox("使用本机 Node.js 加速（仅本地处理）")
    if NODE:
        fast.setToolTip(str(NODE))
        layout.addWidget(fast)
    layout.addWidget(QLabel("原图层保留并隐藏。一次仅打开一个结果层。"))
    buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
    buttons.accepted.connect(dlg.accept)
    buttons.rejected.connect(dlg.reject)
    layout.addWidget(buttons)
    if not dlg.exec_():
        return None
    mode = sum(flag for box, flag in zip(boxes, (4, 2, 1)) if box.isChecked())
    return (
        mode,
        boxes[3].isChecked(),
        192 * (1 + detail.currentIndex()),
        fast.isChecked(),
        *(box.isChecked() for box in sensor_boxes),
    )


class HuiFengExtension(Extension):
    def __init__(self, parent):
        super().__init__(parent)
        self.rec = None

    def setup(self):
        pass

    def createActions(self, window):
        for name, label, op in [
            ("record", "1  开始记录笔迹", self.record),
            ("paper", "2  生成墨层", self.render),
            ("stop", "取消记录", self.stop),
        ]:
            act = window.createAction(
                "hf_extra_" + name, "回锋 EXTRA  ·  " + label, "tools/scripts"
            )
            act.triggered.connect(lambda checked=False, fn=op: self.invoke(fn))

    def stop(self):
        if self.rec:
            QApplication.instance().removeEventFilter(self.rec)
        self.rec = None

    def invoke(self, op):
        window = APP.activeWindow().qwindow()
        try:
            op()
        except Exception as exc:  # noqa: BLE001  Keep failures inside the menu action.
            QMessageBox.warning(window, "回锋 EXTRA", str(exc))

    def source(self):
        doc = APP.activeDocument()
        src = doc.activeNode() if doc else None
        if (
            not src
            or src.type() != "paintlayer"
            or not src.visible()
            or src.colorModel() != "RGBA"
            or src.colorDepth() != "U8"
            or doc.colorModel() != "RGBA"
            or doc.colorDepth() != "U8"
        ):
            raise ValueError("请在 RGB/Alpha 8 位文档中选择一个可见的普通绘画图层。")
        return doc, src

    def record(self):
        doc, src = self.source()
        if not src.bounds().isEmpty():
            raise ValueError("请先新建空白透明绘画图层，然后开始记录。")
        self.stop()
        QMessageBox.information(
            APP.activeWindow().qwindow(),
            "回锋 EXTRA",
            "请在当前空白图层用自由手绘工具正常书写。完成后选择「生成墨层」。\n"
            "记录期间请勿擦除或撤销。若已编辑，请取消记录后按图层生成。",
        )
        self.rec = Recorder(doc, src)
        QApplication.instance().installEventFilter(self.rec)

    def render(self):
        doc, src = self.source()
        parent = APP.activeWindow().qwindow()
        doc.waitForDone()
        if src.bounds().isEmpty():
            raise ValueError("请先写下深色笔迹。")
        strokes = []
        if self.rec:
            if not self.rec.matches(doc, src):
                raise ValueError("请回到被记录的图层，或选择「取消记录」。")
            strokes = [s for s in self.rec.rows if s and any(row[2] > 0 for row in s)]
            if self.rec.error or not strokes:
                QMessageBox.information(
                    parent, "回锋 EXTRA", "未收到有效画布事件，改用图层估算。"
                )
                strokes = []
        config = settings(parent, strokes)
        if config is None:
            return
        mode, stages, hairs, fast, use_tilt, use_roll = config
        pad = 24
        if strokes and mode & 4:
            pad += int(max(row[6] for s in strokes for row in s) * 0.55)
        area = (
            src.bounds()
            .adjusted(-pad, -pad, pad, pad)
            .intersected(QRect(0, 0, doc.width(), doc.height()))
        )
        w, h = area.width(), area.height()
        if w * h > 16777216 or area.isEmpty():
            raise ValueError("有效墨迹区域为空或超过 1600 万像素。请分层处理。")
        opts = {"mode": mode, "hairs": hairs, "width": w, "height": h}
        if mode & 4 and strokes:
            opts["strokes"] = local_strokes(strokes, area, use_tilt, use_roll)
        job = Worker()
        job.opts, job.raw, job.stages, job.fast = (
            opts,
            src.pixelData(area.x(), area.y(), w, h),
            stages,
            fast,
        )
        dialog = QProgressDialog("正在计算笔毫与纸面…", "取消", 0, 0, parent)
        dialog.setWindowTitle("回锋 EXTRA")
        dialog.setWindowModality(Qt.ApplicationModal)
        dialog.setMinimumDuration(0)
        job.step.connect(lambda v: dialog.setLabelText(f"纸面演算 · 第 {v} 步"))
        dialog.canceled.connect(job.requestInterruption)
        job.finished.connect(dialog.accept)
        job.start()
        reply = dialog.exec_()
        if not reply:
            job.requestInterruption()
        job.wait()
        if not reply:
            return
        if job.error:
            raise RuntimeError(job.error)
        if not job.frames:
            return
        if (
            not APP.activeDocument()
            or APP.activeDocument().rootNode().uniqueId() != doc.rootNode().uniqueId()
            or src.uniqueId() != doc.activeNode().uniqueId()
        ):
            raise ValueError("当前文档或图层已变化，未写入结果。")
        self.stop()
        insert(doc, src, area, job.frames, mode)
